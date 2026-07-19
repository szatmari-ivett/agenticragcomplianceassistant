from __future__ import annotations

import streamlit as st

from app.graph.workflow import run_agent
from app.rag.ingest import ingest_documents
from app.rag.vectorstore import get_vector_store


st.set_page_config(
    page_title="DemoCorp Compliance Asszisztens",
    page_icon="📋",
    layout="wide",
)

st.title("DemoCorp Compliance Asszisztens")
st.caption("Agentic RAG prototípus magyar compliance dokumentumokhoz (LangGraph + ChromaDB)")

with st.sidebar:
    st.header("Beállítások")
    llm_provider = st.selectbox("LLM provider", ["dummy", "ollama"], index=0)
    if st.button("Dokumentumok indexelése / frissítése"):
        with st.spinner("PDF-ek feldolgozása és embedding index építése..."):
            stats = ingest_documents(reset=True)
        get_vector_store.cache_clear()
        st.success(f"Index kész: {stats['documents']} PDF, {stats['chunks']} chunk")

    try:
        st.metric("Indexelt chunkok", get_vector_store().count())
    except Exception as exc:
        st.warning(f"Index még nem elérhető: {exc}")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "last_run" not in st.session_state:
    st.session_state.last_run = None

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

query = st.chat_input("Tegyen fel kérdést HR, adatvédelem vagy IT biztonság témában...")
if query:
    st.session_state.messages.append({"role": "user", "content": query})
    with st.chat_message("user"):
        st.markdown(query)

    with st.chat_message("assistant"):
        with st.spinner("Agent fut..."):
            result = run_agent(query=query, llm_provider=llm_provider)
        st.session_state.last_run = result
        answer = result.get("final_answer", "Nincs válasz.")
        st.markdown(answer)
        st.session_state.messages.append({"role": "assistant", "content": answer})

if st.session_state.last_run:
    result = st.session_state.last_run
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Agent trace")
        for step in result.get("trace", []):
            st.write(f"- {step}")
        st.write(f"**Intent:** {result.get('intent', '-')}")
        st.write(f"**Route:** {result.get('route', '-')}")
        st.write(f"**Tool:** {result.get('tool_name', '-')}")
        if result.get("verified") is not None:
            st.write(
                f"**Verifier:** verified={result.get('verified')} | "
                f"confidence={result.get('confidence', 0):.2f}"
            )

    with col2:
        st.subheader("RAG eredmény")
        tool_name = result.get("tool_name")
        if tool_name in {"document_catalog", "policy_validity"}:
            st.info(
                "Ehhez a kérdéshez nem RAG, hanem metadata tool futott "
                f"(`{tool_name}`). Ez várható viselkedés érvényesség- és lista kérdéseknél."
            )
        for step in result.get("rag_trace", []):
            st.write(f"- {step}")
        chunks = result.get("retrieved_chunks", [])
        if chunks:
            for chunk in chunks:
                with st.expander(
                    f"{chunk['title']} | oldal {chunk['page']} | score={chunk['score']}"
                ):
                    st.write(chunk["text"])
        elif tool_name == "rag_search":
            st.warning("RAG futott, de nem talált releváns chunkot.")
