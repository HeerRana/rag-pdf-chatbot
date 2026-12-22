"""Chunking pipeline that splits extracted PDF pages into LangChain Documents."""

from __future__ import annotations

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.ingestion.pdf_loader import ExtractedDocument


def split_extracted_document(
    extracted_doc: ExtractedDocument,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
) -> list[Document]:
    """Split each extracted page into overlapping text chunks with page metadata."""
    if chunk_overlap >= chunk_size:
        chunk_overlap = max(0, chunk_size // 5)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", "? ", "! ", " ", ""],
        length_function=len,
    )

    chunks: list[Document] = []
    global_idx = 0

    for page in extracted_doc.pages:
        page_splits = splitter.split_text(page.text)
        for page_chunk_idx, text in enumerate(page_splits):
            cleaned = text.strip()
            if not cleaned:
                continue
            chunks.append(
                Document(
                    page_content=cleaned,
                    metadata={
                        "doc_id": extracted_doc.doc_id,
                        "filename": extracted_doc.filename,
                        "page": page.page_number,
                        "total_pages": extracted_doc.total_pages,
                        "chunk_index": global_idx,
                        "page_chunk_index": page_chunk_idx,
                    },
                )
            )
            global_idx += 1

    return chunks
