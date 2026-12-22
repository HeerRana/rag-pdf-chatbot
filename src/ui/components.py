"""Reusable Streamlit UI components for DocuMind AI."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from src.utils.exporters import format_answer_markdown
from src.vectorstore.store import VectorStoreManager

SUGGESTED_QUESTIONS = [
    ("Summarize Document", "summarize_doc", "Provide a comprehensive summary of the uploaded document."),
    ("Explain Simply", "explain_simply", "Explain the core concepts in this document in simple English."),
    ("Key Study Questions", "important_questions", "Generate important questions and answers from this document."),
    ("Bullet-Point Notes", "bullet_notes", "Create structured bullet-point revision notes from the document."),
    ("Compare Concepts", "qa", "Compare the two main concepts or approaches discussed in the document."),
    ("Find Topic Page", "qa", "Which page discusses the main limitations or challenges?"),
]


def render_brand_header() -> None:
    """Render the sidebar application logo and brand name."""
    st.markdown(
        """
        <div class="dm-brand">
            <div class="dm-brand-icon">D</div>
            <div>
                <div class="dm-brand-title">DocuMind AI</div>
                <div class="dm-brand-sub">RAG PDF Intelligence</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_document_list(
    docs: list[dict[str, Any]],
    on_delete_key_prefix: str = "del_doc_",
) -> str | None:
    """Render uploaded PDF cards with metadata and delete buttons. Returns doc_id to delete."""
    if not docs:
        st.caption("No PDFs uploaded yet. Upload one above to begin.")
        return None

    doc_to_delete: str | None = None
    for doc in docs:
        doc_id = doc["doc_id"]
        filename = html.escape(str(doc.get("filename", "Untitled.pdf")))
        total_pages = int(doc.get("total_pages", 0))
        chunk_count = int(doc.get("chunk_count", 0))
        status = html.escape(str(doc.get("status", "Ready")))
        size_kb = max(1, round(int(doc.get("file_size_bytes", 0)) / 1024))

        col_info, col_btn = st.columns([0.82, 0.18], vertical_alignment="center")
        with col_info:
            st.markdown(
                f"""
                <div class="dm-doc-card" title="{filename}">
                    <div class="dm-doc-name">{filename}</div>
                    <div class="dm-doc-meta">
                        <span>{total_pages} pg · {chunk_count} chunks · {size_kb} KB</span>
                        <span class="dm-status-badge">{status}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with col_btn:
            if st.button("✕", key=f"{on_delete_key_prefix}{doc_id}", help=f"Remove {doc.get('filename')}"):
                doc_to_delete = doc_id

    return doc_to_delete


def render_welcome_screen(
    doc_count: int,
    chunk_count: int,
    configured_providers: list[str],
) -> tuple[str, str] | None:
    """Render welcome hero and clickable suggested prompts. Returns (mode, prompt) if clicked."""
    provider_label = ", ".join(p.capitalize() for p in configured_providers) if configured_providers else "Not configured (.env)"

    st.markdown(
        f"""
        <div class="dm-hero">
            <span class="dm-hero-pill">Retrieval-Augmented Generation · ChromaDB + Sentence Transformers</span>
            <h1>Chat with your PDFs — grounded &amp; cited</h1>
            <p>
                Upload lecture notes, research papers, technical manuals, or business reports.
                Every answer is retrieved from your documents and paired with verifiable page references.
            </p>
            <div class="dm-stat-row">
                <div class="dm-stat-chip"><strong>{doc_count}</strong> Indexed PDFs</div>
                <div class="dm-stat-chip"><strong>{chunk_count}</strong> Vector Chunks</div>
                <div class="dm-stat-chip">LLM: <strong>{html.escape(provider_label)}</strong></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if doc_count == 0:
        st.info("Upload one or more PDF files in the left sidebar to unlock document chat and study tools.")
        return None

    st.markdown("**Try a starter prompt**")
    cols = st.columns(2)
    for idx, (title, mode, prompt) in enumerate(SUGGESTED_QUESTIONS):
        with cols[idx % 2]:
            if st.button(f"{title} — {prompt[:48]}...", key=f"welcome_prompt_{idx}", use_container_width=True):
                return mode, prompt

    return None


@st.dialog("Referenced Source Page", width="large")
def open_source_dialog(source: dict[str, Any], full_page_text: str | None) -> None:
    """Modal viewer displaying the exact PDF page and matched excerpt."""
    filename = source.get("filename", "Document.pdf")
    page = source.get("page", "?")
    score_pct = round(float(source.get("similarity_score", 0.0)) * 100)

    st.markdown(f"### {filename} — Page {page}")
    st.caption(f"Semantic similarity score: {score_pct}%")

    st.markdown("**Matched Excerpt**")
    st.info(source.get("full_chunk") or source.get("excerpt") or "")

    st.markdown("**Full Extracted Page Text**")
    if full_page_text:
        st.text_area(
            label="Extracted page content",
            value=full_page_text,
            height=340,
            label_visibility="collapsed",
        )
    else:
        st.warning("Full page text cache is unavailable for this document.")


def render_chat_message(
    msg_index: int,
    message: dict[str, Any],
    vector_store: VectorStoreManager,
    question_for_export: str = "",
) -> None:
    """Render a user or assistant message with copy/download actions and source citation cards."""
    role = message.get("role", "assistant")
    content = message.get("content", "")

    if role == "user":
        with st.chat_message("user"):
            st.markdown(content)
        return

    with st.chat_message("assistant"):
        st.markdown(content)

        provider = message.get("provider_used")
        model = message.get("model_used")
        if provider and model:
            st.markdown(
                f'<div class="dm-msg-meta">Model: {html.escape(provider)} / {html.escape(model)}</div>',
                unsafe_allow_html=True,
            )

        sources = message.get("sources") or []
        col_copy, col_dl, _ = st.columns([0.16, 0.22, 0.62])
        with col_copy:
            with st.popover("Copy", use_container_width=True):
                st.caption("Click the copy icon at the top-right of the box:")
                st.code(content, language="markdown")
        with col_dl:
            md_export = format_answer_markdown(
                question=question_for_export,
                answer=content,
                sources=sources,
            )
            st.download_button(
                label="Download .md",
                data=md_export,
                file_name=f"documind_answer_{msg_index + 1}.md",
                mime="text/markdown",
                key=f"dl_ans_{msg_index}",
                use_container_width=True,
            )

        if sources:
            st.markdown('<div class="dm-sources-header">Source References</div>', unsafe_allow_html=True)
            for s_idx, src in enumerate(sources):
                fname = html.escape(str(src.get("filename", "Document.pdf")))
                page = int(src.get("page", 1))
                excerpt = html.escape(str(src.get("excerpt", "")))
                score_pct = round(float(src.get("similarity_score", 0.0)) * 100)

                col_card, col_view = st.columns([0.82, 0.18], vertical_alignment="center")
                with col_card:
                    st.markdown(
                        f"""
                        <div class="dm-source-card">
                            <div class="dm-source-top">
                                <div class="dm-source-title">[{s_idx + 1}] {fname}</div>
                                <div class="dm-source-badges">
                                    <span class="dm-page-pill">Page {page}</span>
                                    <span class="dm-score-pill">{score_pct}% match</span>
                                </div>
                            </div>
                            <div class="dm-source-excerpt">{excerpt}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with col_view:
                    if st.button(
                        f"View p.{page}",
                        key=f"view_src_{msg_index}_{s_idx}",
                        use_container_width=True,
                    ):
                        full_text = vector_store.get_page_text(str(src.get("doc_id", "")), page)
                        open_source_dialog(src, full_text)
