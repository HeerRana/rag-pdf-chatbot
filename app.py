"""Streamlit entry point for DocuMind AI — Intelligent RAG-Based PDF Chatbot."""

from __future__ import annotations

import streamlit as st

from src.config import AppConfig, load_config
from src.ingestion.pdf_loader import PDFProcessingError
from src.rag.chain import RAGPipeline
from src.rag.llm_client import LLMConfigurationError, LLMInvocationError
from src.ui.components import (
    render_brand_header,
    render_chat_message,
    render_document_list,
    render_welcome_screen,
)
from src.ui.styles import get_custom_css
from src.utils.chat_storage import (
    clear_chat_history,
    load_chat_history,
    load_ui_prefs,
    save_chat_history,
    save_ui_prefs,
)
from src.utils.exporters import format_conversation_markdown
from src.utils.validators import PDFValidationError
from src.vectorstore.store import VectorStoreManager

st.set_page_config(
    page_title="DocuMind AI · RAG PDF Chatbot",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource(show_spinner="Initializing embedding model and vector store...")
def get_vector_store(_config: AppConfig) -> VectorStoreManager:
    """Cache the VectorStoreManager across Streamlit reruns."""
    return VectorStoreManager(config=_config)


def _init_session_state(config: AppConfig) -> None:
    history_path = config.data_dir / "chat_history.json"
    prefs_path = config.data_dir / "ui_prefs.json"

    if "messages" not in st.session_state:
        st.session_state.messages = load_chat_history(history_path)
    if "theme" not in st.session_state:
        prefs = load_ui_prefs(prefs_path)
        saved_theme = prefs.get("theme", "light")
        st.session_state.theme = saved_theme if saved_theme in ("light", "dark") else "light"

    defaults = {
        "processed_upload_tokens": set(),
        "selected_doc_scope": "ALL",
        "selected_provider": None,
        "pending_action": None,
        "show_section_input": False,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _handle_query(
    pipeline: RAGPipeline,
    prompt: str,
    mode: str = "qa",
    doc_ids: list[str] | None = None,
    preferred_provider: str | None = None,
) -> None:
    """Append user prompt, run RAG pipeline, persist history, and store assistant response."""
    history_path = pipeline.config.data_dir / "chat_history.json"
    history_snapshot = list(st.session_state.messages)
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Searching documents and generating grounded answer..."):
            try:
                response = pipeline.ask(
                    question=prompt,
                    chat_history=history_snapshot,
                    doc_ids=doc_ids,
                    mode=mode,
                    preferred_provider=preferred_provider,
                )
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": response.answer,
                        "sources": [s.to_dict() for s in response.sources],
                        "provider_used": response.provider_used,
                        "model_used": response.model_used,
                        "mode": response.mode,
                        "not_found": response.not_found,
                    }
                )
            except (LLMConfigurationError, LLMInvocationError) as exc:
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": f"**Configuration / API Error:** {exc}",
                        "sources": [],
                    }
                )
            except Exception as exc:
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": f"**Unexpected Error:** {exc}",
                        "sources": [],
                    }
                )

    save_chat_history(history_path, st.session_state.messages)
    st.rerun()


def main() -> None:
    config = load_config()
    _init_session_state(config)
    history_path = config.data_dir / "chat_history.json"
    prefs_path = config.data_dir / "ui_prefs.json"
    st.markdown(get_custom_css(st.session_state.theme), unsafe_allow_html=True)

    vector_store = get_vector_store(config)
    vector_store.config = config
    pipeline = RAGPipeline(config=config, vector_store=vector_store)
    docs = vector_store.list_documents()
    configured_providers = config.configured_providers()

    # ---------------- Sidebar ----------------
    with st.sidebar:
        render_brand_header()

        # Theme & Chat Controls Row
        col_new, col_clear, col_theme = st.columns([0.4, 0.36, 0.24])
        with col_new:
            if st.button("New Chat", use_container_width=True):
                st.session_state.messages = []
                st.session_state.pending_action = None
                clear_chat_history(history_path)
                st.rerun()
        with col_clear:
            if st.button("Clear", use_container_width=True, disabled=not st.session_state.messages):
                st.session_state.messages = []
                clear_chat_history(history_path)
                st.rerun()
        with col_theme:
            theme_icon = "🌙" if st.session_state.theme == "light" else "☀️"
            if st.button(theme_icon, help="Toggle Light / Dark mode", use_container_width=True):
                st.session_state.theme = "dark" if st.session_state.theme == "light" else "light"
                save_ui_prefs(prefs_path, {"theme": st.session_state.theme})
                st.rerun()

        st.markdown("### Upload PDFs")
        uploaded_files = st.file_uploader(
            "Upload one or more PDF documents",
            type=["pdf"],
            accept_multiple_files=True,
            label_visibility="collapsed",
        )

        current_upload_tokens = {
            f"{uf.name}:{uf.size}" for uf in (uploaded_files or [])
        }
        st.session_state.processed_upload_tokens &= current_upload_tokens

        if uploaded_files:
            new_files = []
            for uf in uploaded_files:
                token = f"{uf.name}:{uf.size}"
                if token not in st.session_state.processed_upload_tokens:
                    new_files.append((uf, token))

            if new_files:
                for uf, token in new_files:
                    with st.status(f"Processing {uf.name}...", expanded=False) as status_box:
                        try:
                            file_bytes = uf.getvalue()
                            record = vector_store.ingest_pdf(file_bytes=file_bytes, filename=uf.name)
                            status_box.update(
                                label=f"Ready: {record['filename']} ({record['total_pages']} pages)",
                                state="complete",
                            )
                        except (PDFValidationError, PDFProcessingError, ValueError) as exc:
                            status_box.update(label=f"Failed: {uf.name}", state="error")
                            st.error(str(exc))
                        except Exception as exc:
                            status_box.update(label=f"Error: {uf.name}", state="error")
                            st.error(f"Unexpected error processing {uf.name}: {exc}")
                        finally:
                            st.session_state.processed_upload_tokens.add(token)
                docs = vector_store.list_documents()

        st.markdown(f"### Knowledge Base ({len(docs)})")
        doc_to_delete = render_document_list(docs)
        if doc_to_delete:
            deleted = vector_store.delete_document(doc_to_delete)
            if deleted:
                st.toast("Document removed from vector database.")
            st.rerun()

        if docs:
            scope_options = ["ALL"] + [d["doc_id"] for d in docs]
            scope_labels = {"ALL": "All Uploaded Documents"}
            for d in docs:
                scope_labels[d["doc_id"]] = d["filename"]

            if st.session_state.selected_doc_scope not in scope_options:
                st.session_state.selected_doc_scope = "ALL"

            st.session_state.selected_doc_scope = st.selectbox(
                "Search Scope",
                options=scope_options,
                index=scope_options.index(st.session_state.selected_doc_scope),
                format_func=lambda k: scope_labels.get(k, k),
            )

        if configured_providers:
            default_idx = (
                configured_providers.index(config.llm_provider)
                if config.llm_provider in configured_providers
                else 0
            )
            st.session_state.selected_provider = st.selectbox(
                "LLM Provider",
                options=configured_providers,
                index=default_idx,
                format_func=lambda p: p.capitalize(),
            )
        else:
            st.warning("No API key found. Add `GOOGLE_API_KEY`, `GROQ_API_KEY`, or `OPENAI_API_KEY` to `.env`.")

        if st.session_state.messages:
            st.download_button(
                label="Export Chat (.md)",
                data=format_conversation_markdown(st.session_state.messages),
                file_name="documind_conversation.md",
                mime="text/markdown",
                use_container_width=True,
            )

    # ---------------- Main Workspace ----------------
    active_doc_ids = (
        None
        if st.session_state.selected_doc_scope == "ALL"
        else [st.session_state.selected_doc_scope]
    )

    # Quick Study / Analysis Toolbar when documents are available
    if docs:
        q1, q2, q3, q4, q5 = st.columns(5)
        with q1:
            if st.button("Summarize PDF", use_container_width=True):
                st.session_state.pending_action = (
                    "summarize_doc",
                    "Summarize the entire uploaded document with key takeaways and page references.",
                )
        with q2:
            if st.button("Section Summary", use_container_width=True):
                st.session_state.show_section_input = not st.session_state.show_section_input
        with q3:
            if st.button("Study Questions", use_container_width=True):
                st.session_state.pending_action = (
                    "important_questions",
                    "Generate important questions and grounded answers from this document.",
                )
        with q4:
            if st.button("Explain Simply", use_container_width=True):
                st.session_state.pending_action = (
                    "explain_simply",
                    "Explain the main technical or complex concepts in this document in simple English.",
                )
        with q5:
            if st.button("Bullet Notes", use_container_width=True):
                st.session_state.pending_action = (
                    "bullet_notes",
                    "Create concise, organized bullet-point revision notes from the document.",
                )

        if st.session_state.show_section_input:
            with st.form("section_summary_form", clear_on_submit=True):
                sec_col1, sec_col2 = st.columns([0.78, 0.22])
                with sec_col1:
                    section_query = st.text_input(
                        "Chapter or topic to summarize",
                        placeholder="e.g., Chapter 2, Edge Computing Advantages, Methodology",
                        label_visibility="collapsed",
                    )
                with sec_col2:
                    submitted = st.form_submit_button("Summarize", use_container_width=True)
                if submitted and section_query.strip():
                    st.session_state.show_section_input = False
                    st.session_state.pending_action = (
                        "summarize_section",
                        f"Summarize {section_query.strip()} based on the uploaded document.",
                    )

    # Welcome Screen or Chat Transcript
    if not st.session_state.messages:
        clicked = render_welcome_screen(
            doc_count=len(docs),
            chunk_count=vector_store.chunk_count(),
            configured_providers=configured_providers,
        )
        if clicked:
            st.session_state.pending_action = clicked
    else:
        for idx, msg in enumerate(st.session_state.messages):
            prev_user_q = ""
            if msg.get("role") == "assistant" and idx > 0:
                prev_user_q = st.session_state.messages[idx - 1].get("content", "")
            render_chat_message(
                msg_index=idx,
                message=msg,
                vector_store=vector_store,
                question_for_export=prev_user_q,
            )

    # Execute queued quick action or suggested prompt
    if st.session_state.pending_action:
        action_mode, action_prompt = st.session_state.pending_action
        st.session_state.pending_action = None
        _handle_query(
            pipeline=pipeline,
            prompt=action_prompt,
            mode=action_mode,
            doc_ids=active_doc_ids,
            preferred_provider=st.session_state.selected_provider,
        )

    # Bottom-fixed Chat Input
    user_prompt = st.chat_input(
        "Ask a question about your uploaded PDFs..."
        if docs
        else "Upload a PDF in the sidebar to start chatting...",
        disabled=not docs,
    )
    if user_prompt:
        _handle_query(
            pipeline=pipeline,
            prompt=user_prompt,
            mode="qa",
            doc_ids=active_doc_ids,
            preferred_provider=st.session_state.selected_provider,
        )


if __name__ == "__main__":
    main()
