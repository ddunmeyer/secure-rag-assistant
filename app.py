"""Streamlit interface for the Secure RAG Assistant."""

import streamlit as st
from rag_pipeline import initialize_vector_store, run_rag, get_active_controls
from conversation import ConversationHistory
from config import GEMINI_MODEL, RAG_MODE
from security import get_security_notice
from compliance import get_compliance_notice


def build_conversation_history(chat_messages):
    """Build RAG memory from prior chat turns (excludes the current unanswered question)."""
    history = ConversationHistory()
    for msg in chat_messages[:-1]:
        if msg["role"] in ("user", "assistant"):
            history.add_message(msg["role"], msg["content"])
    return history


# --- Page Configuration ---
# Must be the first Streamlit call in the script.
st.set_page_config(
    page_title="Secure RAG Assistant",
    page_icon="🔍",
    layout="wide",
)

# --- Initialize Session State ---
# Streamlit re-runs the script on every interaction; session state persists between runs.
if "store_initialized" not in st.session_state:
    st.session_state.store_initialized = False
    st.session_state.doc_count = 0

if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []

# --- Initialize Vector Store (once per session) ---
if not st.session_state.store_initialized:
    with st.spinner("Loading knowledge base... (this may take a moment the first time)"):
        doc_count = initialize_vector_store()
        st.session_state.store_initialized = True
        st.session_state.doc_count = doc_count

# --- Sidebar ---
with st.sidebar:
    st.title("Secure RAG Assistant")
    st.divider()

    st.subheader("System Info")
    st.write(f"Knowledge base: **{st.session_state.doc_count} documents**")
    st.write(f"Conversation memory: **{len(st.session_state.chat_messages)} stored messages**")
    st.write("Embedding model: **all-MiniLM-L6-v2**")
    st.write(f"LLM: **{GEMINI_MODEL}**")
    st.write(f"Pipeline: **LangChain ({RAG_MODE})**")

    st.divider()

    if st.button("Clear Conversation", use_container_width=True):
        st.session_state.chat_messages = []
        st.rerun()

    st.divider()

    st.subheader("How It Works")
    st.markdown("""
    1. Your question is validated by **security checks**
    2. **LangChain** embeds the query and searches **ChromaDB**
    3. Retrieved docs are filtered and sent to **Gemini**
    4. Optional monitoring checks confidence and grounding
    """)

    st.divider()

    st.subheader("Active Controls")
    for control, enabled in get_active_controls().items():
        st.write(f"{'🟢' if enabled else '⚪'} {control}")

    st.divider()
    st.caption(get_security_notice())
    st.caption(get_compliance_notice())

# --- Main Content ---
st.title("Secure RAG Assistant")
st.caption("Ask questions about Python, machine learning, databases, and AI concepts")

# --- Display Chat History ---
for message in st.session_state.chat_messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

        # For assistant messages, show sources, confidence, and grounding info
        if message["role"] == "assistant" and message.get("sources"):
            with st.expander(f"Sources ({len(message['sources'])} documents retrieved)"):
                for i, (source, distance) in enumerate(
                    zip(message["sources"], message["distances"])
                ):
                    # Convert distance to a 0-1 similarity score for display
                    similarity = max(0, 1 - distance / 2)
                    st.markdown(f"**Source {i+1}** — similarity: `{similarity:.2f}`")
                    st.markdown(f"> {source}")
                    st.divider()

            # Show confidence and grounding side by side
            col1, col2 = st.columns(2)
            with col1:
                confidence = message.get("confidence", 0)
                color = "green" if confidence > 0.6 else "orange" if confidence > 0.3 else "red"
                st.markdown(f"**Confidence:** :{color}[{confidence:.0%}]")
            with col2:
                grounding = message.get("grounding", {})
                verdict = grounding.get("verdict", "")
                if verdict == "GROUNDED":
                    st.markdown("**Grounding:** :green[Grounded ✓]")
                elif verdict == "PARTIAL":
                    st.markdown("**Grounding:** :orange[Partial ⚠]")
                elif verdict == "HALLUCINATED":
                    st.markdown("**Grounding:** :red[May hallucinate ✗]")

            # Show warning if grounding check raised a concern
            warning = grounding.get("warning", "")
            if warning:
                st.warning(warning)

            compliance = message.get("compliance", {})
            if compliance:
                with st.expander("Compliance metadata"):
                    st.json(compliance)

# --- Query Input ---
query = st.chat_input("Ask a question about tech topics...")

if query:
    # Display the user's message immediately
    with st.chat_message("user"):
        st.write(query)

    # Store the user message for future re-renders
    st.session_state.chat_messages.append({"role": "user", "content": query})

    # Build memory from chat history (the UI list Streamlit already persists reliably)
    conversation_history = build_conversation_history(st.session_state.chat_messages)

    # Run the RAG pipeline and display the response
    with st.chat_message("assistant"):
        with st.spinner("Searching knowledge base and generating answer..."):
            result = run_rag(query, conversation_history)

        # Display error or answer
        if result["error"]:
            st.error(result["answer"])
        else:
            st.write(result["answer"])

        # Display sources if available
        if result["sources"]:
            with st.expander(f"Sources ({len(result['sources'])} documents retrieved)"):
                for i, (source, distance) in enumerate(
                    zip(result["sources"], result["distances"])
                ):
                    similarity = max(0, 1 - distance / 2)
                    st.markdown(f"**Source {i+1}** — similarity: `{similarity:.2f}`")
                    st.markdown(f"> {source}")
                    st.divider()

        # Display confidence and grounding for successful responses
        if not result["error"] and result["sources"]:
            col1, col2 = st.columns(2)
            with col1:
                confidence = result["confidence"]
                color = "green" if confidence > 0.6 else "orange" if confidence > 0.3 else "red"
                st.markdown(f"**Confidence:** :{color}[{confidence:.0%}]")
            with col2:
                grounding = result["grounding"]
                verdict = grounding.get("verdict", "")
                if verdict == "GROUNDED":
                    st.markdown("**Grounding:** :green[Grounded ✓]")
                elif verdict == "PARTIAL":
                    st.markdown("**Grounding:** :orange[Partial ⚠]")
                elif verdict == "HALLUCINATED":
                    st.markdown("**Grounding:** :red[May hallucinate ✗]")

            warning = grounding.get("warning", "")
            if warning:
                st.warning(warning)

        compliance = result.get("compliance", {})
        if compliance and not result["error"]:
            with st.expander("Compliance metadata"):
                st.json(compliance)

    # Store the assistant message for future re-renders
    st.session_state.chat_messages.append({
        "role": "assistant",
        "content": result["answer"],
        "sources": result["sources"],
        "distances": result["distances"],
        "confidence": result["confidence"],
        "grounding": result["grounding"],
        "compliance": result.get("compliance", {}),
    })
