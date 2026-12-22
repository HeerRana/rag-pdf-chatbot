"""End-to-end tests for ChromaDB vector store, semantic retrieval, and RAG pipeline."""

from __future__ import annotations

from pathlib import Path

import pymupdf
from langchain_core.messages import BaseMessage

from src.config import AppConfig
from src.rag.chain import RAGPipeline
from src.rag.llm_client import LLMCallResult
from src.utils.exporters import format_answer_markdown, format_conversation_markdown
from src.vectorstore.store import VectorStoreManager


def _create_sample_pdf(pages: list[str]) -> bytes:
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((60, 72), text, fontsize=11)
    raw = doc.tobytes()
    doc.close()
    return raw


def _grounded_test_llm(
    config: AppConfig,
    messages: list[BaseMessage],
    preferred_provider: str | None = None,
) -> LLMCallResult:
    """Deterministic grounded LLM stub that verifies context retrieval without external API calls."""
    system_text = str(messages[0].content)
    user_text = str(messages[-1].content)

    # Contextualization step
    if "query rewriter" in system_text.lower():
        return LLMCallResult(
            content="Explain advantages of Edge Computing over centralized cloud",
            provider="test-stub",
            model="grounded-stub",
        )

    # Extract retrieved context block
    if "Retrieved Document Excerpts:" in user_text:
        context_part, _, request_part = user_text.partition("User Request:")
        query = request_part.strip().lower()
    else:
        context_part = user_text
        query = user_text.lower()

    if "federated learning" in query and "federated learning" in context_part.lower():
        answer = (
            "Federated Learning trains a shared machine learning model collaboratively across "
            "distributed devices while keeping raw data local for privacy [ai_notes.pdf, p. 1]."
        )
    elif ("edge computing" in query or "advantages" in query) and "edge computing" in context_part.lower():
        answer = (
            "Edge Computing lowers latency, saves bandwidth, and improves real-time responsiveness "
            "by processing data near the source [edge_report.pdf, p. 1]."
        )
    elif "chapter 2" in query and "chapter 2" in context_part.lower():
        answer = (
            "### Chapter 2 Summary\n"
            "- Covers Differential Privacy and Secure Aggregation techniques [ai_notes.pdf, p. 2]."
        )
    else:
        answer = "I could not find this information in the uploaded documents."

    return LLMCallResult(content=answer, provider="test-stub", model="grounded-stub")


def test_end_to_end_rag_retrieval_citations_and_deletion(tmp_path: Path) -> None:
    cfg = AppConfig(
        project_root=tmp_path,
        data_dir=tmp_path / "data",
        uploads_dir=tmp_path / "data" / "uploads",
        chroma_persist_dir=tmp_path / "data" / "chroma_db",
        registry_path=tmp_path / "data" / "document_registry.json",
        chroma_collection_name="test_collection",
        chunk_size=400,
        chunk_overlap=50,
        retrieval_top_k=3,
    )

    store = VectorStoreManager(config=cfg)
    pipeline = RAGPipeline(config=cfg, vector_store=store, llm_invoker=_grounded_test_llm)

    ai_pdf = _create_sample_pdf(
        [
            (
                "Chapter 1: Federated Learning Overview\n"
                "Federated Learning is a decentralized machine learning paradigm where client devices "
                "train local models on private data and share only model updates with a central coordinator."
            ),
            (
                "Chapter 2: Privacy Mechanisms\n"
                "Differential Privacy adds calibrated noise to gradient updates, while Secure Aggregation "
                "ensures the server only observes the combined update across participating clients."
            ),
        ]
    )
    edge_pdf = _create_sample_pdf(
        [
            (
                "Edge Computing Architecture\n"
                "The key advantages of Edge Computing include ultra-low latency for autonomous systems, "
                "reduced backhaul network bandwidth consumption, and improved operational resilience."
            )
        ]
    )

    rec1 = store.ingest_pdf(ai_pdf, "ai_notes.pdf")
    rec2 = store.ingest_pdf(edge_pdf, "edge_report.pdf")

    assert store.document_count() == 2
    assert store.chunk_count() >= 3
    assert rec1["total_pages"] == 2
    assert rec2["total_pages"] == 1

    # 1. Present question -> grounded answer + source page citation
    res_fl = pipeline.ask("Explain Federated Learning in simple language.")
    assert not res_fl.not_found
    assert "Federated Learning" in res_fl.answer
    assert len(res_fl.sources) >= 1
    assert res_fl.sources[0].filename == "ai_notes.pdf"
    assert res_fl.sources[0].page == 1

    # Verify clickable source page text cache works
    page_text = store.get_page_text(rec1["doc_id"], 1)
    assert page_text is not None
    assert "decentralized machine learning" in page_text

    # 2. Section summary
    res_ch2 = pipeline.ask("Summarize Chapter 2", mode="summarize_section")
    assert not res_ch2.not_found
    assert "Differential Privacy" in res_ch2.answer
    assert any(s.page == 2 for s in res_ch2.sources)

    # 3. Follow-up question with history contextualization
    res_followup = pipeline.ask(
        "What are its main advantages?",
        chat_history=[
            {"role": "user", "content": "Tell me about Edge Computing."},
            {"role": "assistant", "content": "Edge Computing processes data close to devices."},
        ],
    )
    assert not res_followup.not_found
    assert any(s.filename == "edge_report.pdf" for s in res_followup.sources)

    # 4. Absent question -> explicitly states not found & hides irrelevant citations
    res_absent = pipeline.ask("What is the recipe for chocolate lava cake?")
    assert res_absent.not_found
    assert "could not find" in res_absent.answer.lower()
    assert res_absent.sources == []

    # 5. Export formatting
    md_single = format_answer_markdown(
        "Explain Federated Learning",
        res_fl.answer,
        [s.to_dict() for s in res_fl.sources],
    )
    assert "ai_notes.pdf" in md_single
    md_conv = format_conversation_markdown(
        [
            {"role": "user", "content": "Explain Federated Learning"},
            {"role": "assistant", "content": res_fl.answer, "sources": [s.to_dict() for s in res_fl.sources]},
        ]
    )
    assert "DocuMind AI Conversation Export" in md_conv

    # 6. Document deletion removes vectors from ChromaDB
    deleted = store.delete_document(rec2["doc_id"])
    assert deleted is True
    assert store.document_count() == 1
    remaining_hits = store.similarity_search("Edge Computing advantages", k=5)
    assert all(doc.metadata.get("filename") != "edge_report.pdf" for doc, _ in remaining_hits)


def test_chat_history_and_ui_prefs_persistence(tmp_path: Path) -> None:
    from src.utils.chat_storage import (
        clear_chat_history,
        load_chat_history,
        load_ui_prefs,
        save_chat_history,
        save_ui_prefs,
    )

    history_file = tmp_path / "data" / "chat_history.json"
    prefs_file = tmp_path / "data" / "ui_prefs.json"

    assert load_chat_history(history_file) == []
    sample = [
        {"role": "user", "content": "Who made the project?"},
        {"role": "assistant", "content": "Heer Rana, Dhruvi Darji, and Pranjal Jethva.", "sources": []},
    ]
    save_chat_history(history_file, sample)
    assert load_chat_history(history_file) == sample

    clear_chat_history(history_file)
    assert load_chat_history(history_file) == []

    save_ui_prefs(prefs_file, {"theme": "dark"})
    assert load_ui_prefs(prefs_file) == {"theme": "dark"}
