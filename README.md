# ITSM Guardrail Assistant (MCP + RAG + Gemini)

An IT Service Management (ITSM) assistant featuring a **deterministic guardrail router** that separates structured incident lookups from knowledge-base troubleshooting. Direct ticket queries bypass Generative AI completely via **Model Context Protocol (MCP)**—reducing latency, API quota usage, and hallucination risk—while how-to, policy, and troubleshooting questions use **Retrieval-Augmented Generation (RAG)** with **Google Gemini** and source citations.

---

## Architecture & Routing Flow

```text
User Query (Streamlit UI - ui.py)
       │
       ▼
Deterministic Guardrail Router (app.py — No GenAI)
       ├──► [MCP_INCIDENT_ID / MCP_INCIDENT_LIST] ──► FastMCP Server (itsm_mcp_server.py) ──► data/incidents.json
       │                                              (GenAI: OFF | Exact incident records)
       │
       └──► [RAG_GENAI] ──► ChromaDB (all-MiniLM-L6-v2) ──► Multi-Source KB ──► Google Gemini
                            (GenAI: ON  | Cited troubleshooting & policy answers)
```

### Key Components
* **`app.py`**: Deterministic regex/intent guardrail router, MCP client (`stdio_client` + `ClientSession`), and conditional ChromaDB + Gemini RAG pipeline.
* **`itsm_mcp_server.py`**: FastMCP server exposing incident tools (`get_incident`, `search_incidents`) over synthetic ticket data.
* **`ui.py`**: Streamlit chat interface with sample prompts, routing status tags (`MCP Only | GenAI: OFF` vs. `RAG + Gemini | GenAI: ON`), and retrieved source citations.
* **`generate_data.py`**: Generates 100 synthetic IT incidents (`INC1000`–`INC1099`) and multi-source knowledge base documents.
* **`ingest_kb.py`**: Indexes knowledge base chunks into a persistent local ChromaDB vector store (`chroma_kb_db/`) using `all-MiniLM-L6-v2` embeddings.
* **`Dockerfile` & `docker-compose.yml`**: Container configuration for building and running the application with volume mounts and `.env` injection.

---

## Quick Start with Docker

### Prerequisites
* [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running (using Docker VMM or WSL 2 on Windows)
* A Gemini API key from [Google AI Studio](https://aistudio.google.com/)

### Setup & Run
1. **Clone the repository:**
   ```bash
   git clone [https://github.com/](https://github.com/)<your-username>/<your-repo-name>.git
   cd <your-repo-name>
   ```
2. **Create your `.env` file from `.env.example`:**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and add your key:
   ```env
   GEMINI_API_KEY=your_google_ai_studio_api_key_here
   ```
3. **Build and start the container:**
   ```bash
   docker compose up --build
   ```
4. **Open the UI in your browser:**
   Navigate to **`http://localhost:8501`**.

---

## Running Locally (Without Docker)

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
streamlit run ui.py
```

---

## Sample Prompts to Test

### 1. Direct Incident Lookups (`MCP Only | GenAI: OFF`)
* *"What is the status of INC1005?"*
* *"Get me the full details of INC1000."*
* *"Show me open P1 incidents."*
* *"List closed P4 tickets."*
* *"Are there any in progress P2 incidents?"*
* *"Check ticket INC9999."*

### 2. Knowledge Base & Policy Queries (`RAG + Gemini | GenAI: ON`)
* *"How do I fix Outlook MFA authentication loops after a password reset?"*
* *"How do I troubleshoot Cisco AnyConnect Error 789 on VPN?"*
* *"What are the steps to resolve Snowflake warehouse query queuing?"*
* *"What is the response SLA for a P1 critical incident versus a P3 medium incident?"*
* *"What is the policy for joiner RBAC access and Finance ERP changes?"*
* *"What is the workaround for KE-2026-104?"*

### 3. Guardrail Edge Cases
* *"INC1001 has a VPN gateway timeout—how do I fix it?"* (Combines a ticket ID with troubleshooting intent)
* *"Why is INC1004 marked as P1?"* (Combines a ticket ID with a policy/reasoning question)
* *"How do I configure a Linux kernel firewall for SAP HANA?"* (Tests out-of-scope handling against the KB)

---

## Project Structure

```text
itsm-mcp-rag/
├── app.py                  # Guardrail router, MCP client, and RAG + Gemini pipeline
├── itsm_mcp_server.py      # FastMCP server for incident lookups
├── ui.py                   # Streamlit front-end
├── generate_data.py        # Synthetic incident and KB generator
├── ingest_kb.py            # ChromaDB vector store builder
├── requirements.txt        # Python dependencies
├── Dockerfile              # Docker image build instructions
├── docker-compose.yml      # Docker Compose service configuration
├── .dockerignore           # Files excluded from Docker build context
├── .env.example            # Template for environment variables
├── .gitignore              # Files excluded from Git
├── data/                   # Synthetic incidents and KB source files
└── chroma_kb_db/           # Local persisted ChromaDB vector database
```
