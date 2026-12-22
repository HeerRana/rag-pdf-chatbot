"""ChromaDB vector store manager and persistent document registry."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from src.config import AppConfig
from src.ingestion.pdf_loader import ExtractedDocument, extract_pdf_from_bytes
from src.ingestion.text_splitter import split_extracted_document
from src.vectorstore.embeddings import get_embedding_model


class VectorStoreManager:
    """Manages ChromaDB vectors, document registry metadata, and page text cache."""

    def __init__(self, config: AppConfig, embeddings: Embeddings | None = None) -> None:
        self.config = config
        self.config.ensure_directories()
        self.pages_dir: Path = self.config.data_dir / "pages"
        self.pages_dir.mkdir(parents=True, exist_ok=True)

        self.embeddings = embeddings or get_embedding_model(self.config.embedding_model)
        self._vectorstore = Chroma(
            collection_name=self.config.chroma_collection_name,
            embedding_function=self.embeddings,
            persist_directory=str(self.config.chroma_persist_dir),
            collection_metadata={"hnsw:space": "cosine"},
        )

    def _load_registry(self) -> dict[str, dict[str, Any]]:
        if not self.config.registry_path.exists():
            return {}
        try:
            data = json.loads(self.config.registry_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _save_registry(self, registry: dict[str, dict[str, Any]]) -> None:
        self.config.registry_path.write_text(
            json.dumps(registry, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def _page_cache_path(self, doc_id: str) -> Path:
        return self.pages_dir / f"{doc_id}.json"

    def _save_page_cache(self, extracted: ExtractedDocument) -> None:
        payload = {
            "doc_id": extracted.doc_id,
            "filename": extracted.filename,
            "total_pages": extracted.total_pages,
            "pages": [
                {"page_number": p.page_number, "text": p.text}
                for p in extracted.pages
            ],
        }
        self._page_cache_path(extracted.doc_id).write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def list_documents(self) -> list[dict[str, Any]]:
        """Return all indexed documents ordered newest first."""
        registry = self._load_registry()
        docs = list(registry.values())
        docs.sort(key=lambda d: d.get("uploaded_at", ""), reverse=True)
        return docs

    def get_document(self, doc_id: str) -> dict[str, Any] | None:
        """Return metadata for a single document by ID."""
        return self._load_registry().get(doc_id)

    def document_count(self) -> int:
        """Return number of indexed documents."""
        return len(self._load_registry())

    def chunk_count(self) -> int:
        """Return total vectors currently stored in ChromaDB."""
        try:
            return int(self._vectorstore._collection.count())
        except Exception:
            return 0

    def get_document_pages(self, doc_id: str) -> list[dict[str, Any]]:
        """Return cached page texts for a document."""
        cache_path = self._page_cache_path(doc_id)
        if not cache_path.exists():
            return []
        try:
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
            pages = payload.get("pages", [])
            return pages if isinstance(pages, list) else []
        except Exception:
            return []

    def get_page_text(self, doc_id: str, page_number: int) -> str | None:
        """Return full extracted text for a specific 1-indexed page."""
        for page in self.get_document_pages(doc_id):
            if page.get("page_number") == page_number:
                return page.get("text")
        return None

    def ingest_pdf(self, file_bytes: bytes, filename: str) -> dict[str, Any]:
        """Extract, chunk, embed, and store a PDF document in ChromaDB."""
        extracted = extract_pdf_from_bytes(
            file_bytes=file_bytes,
            filename=filename,
            max_size_mb=self.config.max_upload_mb,
        )
        chunks = split_extracted_document(
            extracted_doc=extracted,
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap,
        )
        if not chunks:
            raise ValueError(f"No text chunks could be created from '{extracted.filename}'.")

        # Clean up previous version if the exact same PDF hash is re-uploaded
        self._delete_vectors_for_doc(extracted.doc_id)

        chunk_ids = [f"{extracted.doc_id}_{i}" for i in range(len(chunks))]
        self._vectorstore.add_documents(documents=chunks, ids=chunk_ids)
        self._save_page_cache(extracted)

        record: dict[str, Any] = {
            "doc_id": extracted.doc_id,
            "filename": extracted.filename,
            "total_pages": extracted.total_pages,
            "non_empty_pages": extracted.non_empty_pages,
            "chunk_count": len(chunks),
            "file_size_bytes": extracted.file_size_bytes,
            "title": extracted.metadata.get("title") or extracted.filename,
            "author": extracted.metadata.get("author", ""),
            "status": "Ready",
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
        }

        registry = self._load_registry()
        registry[extracted.doc_id] = record
        self._save_registry(registry)
        return record

    def _delete_vectors_for_doc(self, doc_id: str) -> None:
        """Delete all vectors belonging to doc_id from ChromaDB."""
        try:
            self._vectorstore._collection.delete(where={"doc_id": doc_id})
        except Exception:
            # Fallback if collection is empty or filter returns no matches
            pass

    def delete_document(self, doc_id: str) -> bool:
        """Remove a document's vectors, page cache, and registry entry."""
        registry = self._load_registry()
        existed = doc_id in registry

        self._delete_vectors_for_doc(doc_id)

        cache_path = self._page_cache_path(doc_id)
        if cache_path.exists():
            cache_path.unlink(missing_ok=True)

        if existed:
            del registry[doc_id]
            self._save_registry(registry)

        return existed

    def clear_all(self) -> None:
        """Delete all documents and reset ChromaDB vectors."""
        registry = self._load_registry()
        for doc_id in list(registry.keys()):
            self.delete_document(doc_id)

    def similarity_search(
        self,
        query: str,
        k: int | None = None,
        doc_ids: list[str] | None = None,
    ) -> list[tuple[Document, float]]:
        """Retrieve top-k chunks with normalized cosine similarity scores in [0, 1]."""
        total_vectors = self.chunk_count()
        if total_vectors == 0 or not query.strip():
            return []

        top_k = min(k or self.config.retrieval_top_k, total_vectors)
        if top_k <= 0:
            return []

        chroma_filter: dict[str, Any] | None = None
        if doc_ids:
            if len(doc_ids) == 1:
                chroma_filter = {"doc_id": doc_ids[0]}
            else:
                chroma_filter = {"doc_id": {"$in": doc_ids}}

        results = self._vectorstore.similarity_search_with_score(
            query=query,
            k=top_k,
            filter=chroma_filter,
        )

        normalized: list[tuple[Document, float]] = []
        for doc, distance in results:
            # Chroma cosine distance = 1 - cosine_similarity -> similarity = 1 - distance
            similarity = max(0.0, min(1.0, 1.0 - float(distance)))
            normalized.append((doc, similarity))
        return normalized
