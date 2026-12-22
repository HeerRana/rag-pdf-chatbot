"""Core RAG orchestration: contextualization, ChromaDB retrieval, prompt assembly, and citations."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from src.config import AppConfig
from src.rag.llm_client import LLMCallResult, invoke_with_fallback
from src.rag.prompts import CONTEXTUALIZE_SYSTEM_PROMPT, get_system_prompt_for_mode
from src.vectorstore.store import VectorStoreManager


@dataclass(frozen=True)
class SourceReference:
    """Represents a verifiable source citation linked to a PDF page."""

    index: int
    doc_id: str
    filename: str
    page: int
    excerpt: str
    full_chunk: str
    similarity_score: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "doc_id": self.doc_id,
            "filename": self.filename,
            "page": self.page,
            "excerpt": self.excerpt,
            "full_chunk": self.full_chunk,
            "similarity_score": round(self.similarity_score, 4),
        }


@dataclass(frozen=True)
class RAGResponse:
    """Structured output returned by the RAG pipeline."""

    answer: str
    sources: list[SourceReference] = field(default_factory=list)
    standalone_query: str = ""
    provider_used: str = ""
    model_used: str = ""
    mode: str = "qa"
    not_found: bool = False


LLMInvoker = Callable[[AppConfig, list[BaseMessage], str | None], LLMCallResult]

_NOT_FOUND_MARKERS = (
    "could not find this information in the uploaded documents",
    "could not find that section or topic in the uploaded documents",
    "not mentioned in the uploaded documents",
    "not provided in the uploaded documents",
    "does not contain information about",
    "do not contain information about",
    "no information about this in the provided",
)


def _make_excerpt(text: str, max_chars: int = 240) -> str:
    """Create a clean single-paragraph preview excerpt."""
    compact = re.sub(r"\s+", " ", text).strip()
    if len(compact) <= max_chars:
        return compact
    truncated = compact[:max_chars].rsplit(" ", 1)[0]
    return truncated.rstrip(".,;:") + "..."


def _is_not_found_answer(answer: str) -> bool:
    lowered = answer.lower()
    return any(marker in lowered for marker in _NOT_FOUND_MARKERS)


class RAGPipeline:
    """Orchestrates retrieval-augmented generation over ChromaDB PDF chunks."""

    def __init__(
        self,
        config: AppConfig,
        vector_store: VectorStoreManager,
        llm_invoker: LLMInvoker | None = None,
    ) -> None:
        self.config = config
        self.vector_store = vector_store
        self._invoke_llm = llm_invoker or invoke_with_fallback

    def _contextualize_query(
        self,
        question: str,
        chat_history: list[dict[str, Any]],
        preferred_provider: str | None = None,
    ) -> str:
        """Rewrite a follow-up question into a standalone search query using recent turns."""
        recent = [m for m in chat_history[-6:] if m.get("role") in ("user", "assistant")]
        if not recent:
            return question

        history_lines: list[str] = []
        for msg in recent:
            label = "User" if msg["role"] == "user" else "Assistant"
            text = (msg.get("content") or "").strip()
            if len(text) > 500:
                text = text[:500] + "..."
            history_lines.append(f"{label}: {text}")

        messages: list[BaseMessage] = [
            SystemMessage(content=CONTEXTUALIZE_SYSTEM_PROMPT),
            HumanMessage(
                content=(
                    "Conversation History:\n"
                    + "\n".join(history_lines)
                    + f"\n\nLatest User Question: {question}\n\nStandalone Search Query:"
                )
            ),
        ]
        try:
            result = self._invoke_llm(self.config, messages, preferred_provider)
            rewritten = result.content.strip().strip('"').strip("'")
            return rewritten or question
        except Exception:
            return question

    def _gather_full_doc_chunks(
        self,
        doc_ids: list[str] | None,
        max_chars: int = 22000,
    ) -> list[dict[str, Any]]:
        """Sample pages evenly across target document(s) for holistic summarization/notes."""
        docs = self.vector_store.list_documents()
        if doc_ids:
            docs = [d for d in docs if d["doc_id"] in doc_ids]
        if not docs:
            return []

        per_doc_budget = max(4000, max_chars // len(docs))
        selected: list[dict[str, Any]] = []

        for doc in docs:
            pages = self.vector_store.get_document_pages(doc["doc_id"])
            if not pages:
                continue

            total = len(pages)
            # Sample evenly if a document has many pages
            max_pages = min(total, 14)
            if total <= max_pages:
                indices = list(range(total))
            else:
                step = (total - 1) / (max_pages - 1)
                indices = sorted({round(i * step) for i in range(max_pages)})

            used = 0
            for idx in indices:
                page_obj = pages[idx]
                text = (page_obj.get("text") or "").strip()
                if not text:
                    continue
                snippet = text[:2200]
                if used + len(snippet) > per_doc_budget and used > 0:
                    break
                selected.append(
                    {
                        "doc_id": doc["doc_id"],
                        "filename": doc["filename"],
                        "page": int(page_obj["page_number"]),
                        "content": snippet,
                        "score": 1.0,
                    }
                )
                used += len(snippet)

        return selected

    def _retrieve_context(
        self,
        query: str,
        mode: str,
        doc_ids: list[str] | None = None,
        top_k: int | None = None,
    ) -> list[dict[str, Any]]:
        """Retrieve relevant chunks via ChromaDB similarity search (or page sampling for summaries)."""
        if mode == "summarize_doc":
            sampled = self._gather_full_doc_chunks(doc_ids=doc_ids)
            if sampled:
                return sampled

        effective_k = top_k or self.config.retrieval_top_k
        if mode in ("important_questions", "bullet_notes", "summarize_section"):
            effective_k = max(effective_k, 8)

        results = self.vector_store.similarity_search(
            query=query,
            k=effective_k,
            doc_ids=doc_ids,
        )

        # For section/chapter requests, also boost exact heading/phrase page hits
        items: list[dict[str, Any]] = []
        seen_keys: set[tuple[str, int, str]] = set()

        for doc, score in results:
            meta = doc.metadata or {}
            d_id = str(meta.get("doc_id", ""))
            fname = str(meta.get("filename", "Document.pdf"))
            page = int(meta.get("page", 1))
            key = (d_id, page, doc.page_content[:80])
            if key not in seen_keys:
                seen_keys.add(key)
                items.append(
                    {
                        "doc_id": d_id,
                        "filename": fname,
                        "page": page,
                        "content": doc.page_content,
                        "score": score,
                    }
                )

        if mode == "summarize_section":
            section_match = re.search(
                r"(chapter\s+\w+|section\s+[\w.]+|unit\s+\w+|part\s+\w+)",
                query,
                flags=re.IGNORECASE,
            )
            if section_match:
                phrase = section_match.group(1).lower()
                docs = self.vector_store.list_documents()
                if doc_ids:
                    docs = [d for d in docs if d["doc_id"] in doc_ids]
                for d in docs:
                    for page_obj in self.vector_store.get_document_pages(d["doc_id"]):
                        ptext = page_obj.get("text") or ""
                        if phrase in ptext.lower():
                            pnum = int(page_obj["page_number"])
                            key = (d["doc_id"], pnum, ptext[:80])
                            if key not in seen_keys:
                                seen_keys.add(key)
                                items.insert(
                                    0,
                                    {
                                        "doc_id": d["doc_id"],
                                        "filename": d["filename"],
                                        "page": pnum,
                                        "content": ptext[:2500],
                                        "score": 0.95,
                                    },
                                )

        return items

    def ask(
        self,
        question: str,
        chat_history: list[dict[str, Any]] | None = None,
        doc_ids: list[str] | None = None,
        top_k: int | None = None,
        mode: str = "qa",
        preferred_provider: str | None = None,
    ) -> RAGResponse:
        """Execute the complete RAG pipeline for a user query or quick action."""
        clean_question = (question or "").strip()
        if not clean_question:
            raise ValueError("Please enter a non-empty question.")

        if self.vector_store.document_count() == 0 or self.vector_store.chunk_count() == 0:
            return RAGResponse(
                answer="Please upload and process at least one PDF document before asking questions.",
                sources=[],
                standalone_query=clean_question,
                mode=mode,
                not_found=True,
            )

        history = chat_history or []
        standalone_query = clean_question
        if mode == "qa" and history:
            standalone_query = self._contextualize_query(
                clean_question, history, preferred_provider=preferred_provider
            )

        retrieved = self._retrieve_context(
            query=standalone_query,
            mode=mode,
            doc_ids=doc_ids,
            top_k=top_k,
        )

        # Guard against completely empty or irrelevant retrieval in QA mode
        if not retrieved or (mode == "qa" and max(r["score"] for r in retrieved) < 0.10):
            return RAGResponse(
                answer=(
                    "I could not find this information in the uploaded documents. "
                    "Try rephrasing your question or uploading a document that covers this topic."
                ),
                sources=[],
                standalone_query=standalone_query,
                mode=mode,
                not_found=True,
            )

        context_blocks: list[str] = []
        for idx, item in enumerate(retrieved, start=1):
            context_blocks.append(
                f"[Source {idx} | File: {item['filename']} | Page: {item['page']}]\n"
                f"{item['content']}"
            )
        context_text = "\n\n---\n\n".join(context_blocks)

        messages: list[BaseMessage] = [
            SystemMessage(content=get_system_prompt_for_mode(mode))
        ]

        # Include brief prior conversation turns for natural follow-ups
        if mode == "qa" and history:
            for msg in history[-4:]:
                role = msg.get("role")
                text = (msg.get("content") or "").strip()
                if not text:
                    continue
                if role == "user":
                    messages.append(HumanMessage(content=text))
                elif role == "assistant":
                    messages.append(AIMessage(content=text[:1000]))

        messages.append(
            HumanMessage(
                content=(
                    f"Retrieved Document Excerpts:\n\n{context_text}\n\n"
                    f"User Request: {clean_question}"
                )
            )
        )

        llm_result = self._invoke_llm(self.config, messages, preferred_provider)
        not_found = _is_not_found_answer(llm_result.content)

        sources: list[SourceReference] = []
        if not not_found:
            # Deduplicate citations per (doc_id, page), keeping highest relevance chunk
            deduped: dict[tuple[str, int], dict[str, Any]] = {}
            for item in retrieved:
                key = (item["doc_id"], item["page"])
                if key not in deduped or item["score"] > deduped[key]["score"]:
                    deduped[key] = item

            ordered = sorted(
                deduped.values(),
                key=lambda x: (-x["score"], x["filename"], x["page"]),
            )
            for idx, item in enumerate(ordered[:5], start=1):
                sources.append(
                    SourceReference(
                        index=idx,
                        doc_id=item["doc_id"],
                        filename=item["filename"],
                        page=item["page"],
                        excerpt=_make_excerpt(item["content"]),
                        full_chunk=item["content"],
                        similarity_score=item["score"],
                    )
                )

        return RAGResponse(
            answer=llm_result.content,
            sources=sources,
            standalone_query=standalone_query,
            provider_used=llm_result.provider,
            model_used=llm_result.model,
            mode=mode,
            not_found=not_found,
        )
