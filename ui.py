import os
import asyncio
import streamlit as st
from dotenv import load_dotenv
from google import genai

from app import init_rag_collection, process_query

load_dotenv()

st.set_page_config(page_title="ITSM Guardrail Assistant", page_icon="🛡️", layout="wide")
st.title("🛡️ ITSM Guardrail Assistant (MCP + RAG + Gemini)")
st.caption("Simple incident queries bypass GenAI via MCP; knowledge base & troubleshooting queries use RAG + Gemini.")

@st.cache_resource
def get_rag_and_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        st.error("GEMINI_API_KEY is missing. Pass it via environment variable or .env file.")
        st.stop()
    collection = init_rag_collection()
    client = genai.Client(api_key=api_key)
    return collection, client

collection, gemini_client = get_rag_and_client()

with st.sidebar:
    st.subheader("Sample Prompts")
    samples = [
        "What is the status of INC1005?",
        "Show me open P1 incidents",
        "How do I fix Outlook MFA authentication loops after a password reset?",
        "What is the SLA for a P2 incident?",
    ]
    for s in samples:
        if st.button(s, use_container_width=True):
            st.session_state["queued_prompt"] = s

    st.divider()
    st.markdown("**Guardrail Rule:**\n- Incident lookup → `MCP Only` (`GenAI: OFF`)\n- KB / How-to / Policy → `RAG + Gemini` (`GenAI: ON`)")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("Ask about an incident (e.g., INC1005) or KB/policy/troubleshooting...")
if "queued_prompt" in st.session_state:
    prompt = st.session_state.pop("queued_prompt")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Routing through guardrail..."):
            reply = asyncio.run(process_query(prompt, collection, gemini_client))
        st.markdown(reply)

    st.session_state.messages.append({"role": "assistant", "content": reply})