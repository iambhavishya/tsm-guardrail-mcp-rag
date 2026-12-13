import asyncio
import json
import os
import re
import sys
from pathlib import Path

import chromadb
from chromadb.utils import embedding_functions
from dotenv import load_dotenv
from google import genai
from google.genai import types
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()

PROJECT_DIR = Path(__file__).resolve().parent
SERVER_SCRIPT = str(PROJECT_DIR / "itsm_mcp_server.py")
CHROMA_PATH = str(PROJECT_DIR / "chroma_kb_db")
COLLECTION_NAME = "itsm_kb_multi_source"

# Free-tier friendly Flash model; override via GEMINI_MODEL in .env if desired
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

INCIDENT_ID_REGEX = re.compile(r"\b(INC\d{3,10})\b", re.IGNORECASE)

INCIDENT_LIST_HINTS = {
    "incident",
    "incidents",
    "ticket",
    "tickets",
    "p1",
    "p2",
    "p3",
    "p4",
    "critical",
    "open incidents",
    "active incidents",
}

KB_PHRASE_TRIGGERS = {
    "how to",
    "how do i",
    "troubleshoot",
    "workaround",
    "known error",
    "runbook",
    "sla",
    "priority matrix",
    "policy",
}


def init_rag_collection():
    """Connects to the existing ChromaDB index built by ingest_kb.py."""
    local_ef = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    return client.get_collection(name=COLLECTION_NAME, embedding_function=local_ef)


def guardrail_route(query: str) -> tuple[str, dict]:
    """
    Deterministic guardrail (NO GenAI):
    - 'MCP_INCIDENT_ID': user asks about a specific INCxxxx ticket without asking how to fix/explain policy.
    - 'MCP_INCIDENT_LIST': user asks for a filtered list of incidents (e.g., open or P1 incidents).
    - 'RAG_GENAI': user asks a knowledge base, runbook, policy, or troubleshooting question.
    """
    q_lower = query.lower().strip()
    id_match = INCIDENT_ID_REGEX.search(query)

    # Explicit KB/policy/how-to phrases take priority for RAG
    has_strong_kb_intent = any(phrase in q_lower for phrase in KB_PHRASE_TRIGGERS) or (
        re.search(r"\b(how|why|fix|resolve|explain)\b", q_lower) is not None
    )

    # 1. Pure incident ID lookup -> bypass Gemini completely
    if id_match and not has_strong_kb_intent:
        return ("MCP_INCIDENT_ID", {"incident_id": id_match.group(1).upper()})

    # 2. Incident list/filter lookup -> bypass Gemini completely
    mentions_list_target = any(hint in q_lower for hint in INCIDENT_LIST_HINTS)
    if mentions_list_target and not has_strong_kb_intent:
        filters = {"limit": 5}
        if "open" in q_lower or "active" in q_lower:
            filters["status"] = "Open"
        elif "in progress" in q_lower:
            filters["status"] = "In Progress"
        elif "resolved" in q_lower:
            filters["status"] = "Resolved"
        elif "closed" in q_lower:
            filters["status"] = "Closed"

        if re.search(r"\bp1\b", q_lower) or "critical" in q_lower:
            filters["priority"] = "P1"
        elif re.search(r"\bp2\b", q_lower) or "high" in q_lower:
            filters["priority"] = "P2"
        elif re.search(r"\bp3\b", q_lower) or "medium" in q_lower:
            filters["priority"] = "P3"
        elif re.search(r"\bp4\b", q_lower) or "low" in q_lower:
            filters["priority"] = "P4"

        return ("MCP_INCIDENT_LIST", filters)

    # 3. Knowledge base / guidance / policy / troubleshooting -> use RAG + Gemini
    return ("RAG_GENAI", {})


def format_incident_card(inc: dict) -> str:
    return (
        f"- **{inc['incident_id']}** | {inc['title']}\n"
        f"  Status: `{inc['status']}` | Priority: `{inc['priority']}` | "
        f"Category: `{inc['category']}` | Group: `{inc['assignment_group']}`\n"
        f"  Description: {inc['description']}\n"
        f"  Resolution/Notes: {inc['resolution_notes']}"
    )


async def run_mcp_tool(tool_name: str, arguments: dict):
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[SERVER_SCRIPT],
    )
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments=arguments)
            raw_text = result.content[0].text
            return json.loads(raw_text)


async def handle_incident_route(route: str, payload: dict) -> str:
    """Executes MCP lookup and formats output deterministically without calling Gemini."""
    if route == "MCP_INCIDENT_ID":
        data = await run_mcp_tool("get_incident", payload)
        if "error" in data:
            return f"[Guardrail: MCP Only | GenAI: OFF]\n{data['error']}"
        return f"[Guardrail: MCP Only | GenAI: OFF]\n{format_incident_card(data)}"

    items = await run_mcp_tool("search_incidents", payload)
    if not items:
        return "[Guardrail: MCP Only | GenAI: OFF]\nNo matching incidents found."

    cards = "\n".join(format_incident_card(item) for item in items)
    return f"[Guardrail: MCP Only | GenAI: OFF]\nShowing {len(items)} matching incident(s):\n{cards}"


def handle_rag_genai_route(query: str, collection, gemini_client: genai.Client) -> str:
    """Retrieves relevant KB chunks across sources and generates an answer with Gemini."""
    results = collection.query(query_texts=[query], n_results=3)

    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]

    if not docs:
        return "[Guardrail: RAG + Gemini | GenAI: ON]\nNo relevant knowledge base articles found."

    context_blocks = []
    sources_used = []
    for doc, meta in zip(docs, metas):
        src_name = meta.get("source_name", "Unknown Source")
        doc_id = meta.get("doc_id", "N/A")
        title = meta.get("title", "Untitled")
        sources_used.append(f"{src_name} ({doc_id}: {title})")
        context_blocks.append(doc)

    context_text = "\n\n---\n\n".join(context_blocks)
    prompt = (
        "Answer the user's question using ONLY the provided knowledge base context.\n"
        "Clearly mention which knowledge source(s) (such as Confluence, SharePoint, or ServiceNow Known Error DB) "
        "support your answer. If the context does not contain the answer, say so clearly.\n\n"
        f"Knowledge Base Context:\n{context_text}\n\n"
        f"User Question: {query}"
    )

    response = gemini_client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.2),
    )

    unique_sources = "\n".join(f"  - {s}" for s in dict.fromkeys(sources_used))
    return (
        f"[Guardrail: RAG + Gemini | GenAI: ON | Model: {GEMINI_MODEL}]\n"
        f"{response.text}\n\n"
        f"**Sources Retrieved:**\n{unique_sources}"
    )


async def process_query(query: str, collection, gemini_client: genai.Client) -> str:
    route, payload = guardrail_route(query)
    if route in {"MCP_INCIDENT_ID", "MCP_INCIDENT_LIST"}:
        return await handle_incident_route(route, payload)
    return handle_rag_genai_route(query, collection, gemini_client)


async def main():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not found in .env. Add it before running RAG queries.")

    collection = init_rag_collection()
    gemini_client = genai.Client(api_key=api_key)

    sample_queries = [
        "What is the status of INC1005?",
        "Show me open P1 incidents",
        "How do I fix Outlook MFA authentication loops after a password reset?",
        "What is the SLA for a P2 incident?",
    ]

    print("=== Running Sample Guardrail Tests ===")
    for q in sample_queries:
        print(f"\nUser: {q}")
        ans = await process_query(q, collection, gemini_client)
        print(ans)

    print("\n=== Interactive Mode (type 'exit' to quit) ===")
    while True:
        user_input = input("\nAsk about an incident or KB topic: ").strip()
        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            break
        answer = await process_query(user_input, collection, gemini_client)
        print(f"\n{answer}")


if __name__ == "__main__":
    asyncio.run(main())