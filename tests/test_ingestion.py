"""Tests for PDF validation, PyMuPDF extraction, and text chunking."""

from __future__ import annotations

import pymupdf
import pytest

from src.ingestion.pdf_loader import PDFProcessingError, extract_pdf_from_bytes
from src.ingestion.text_splitter import split_extracted_document
from src.utils.validators import PDFValidationError


def _build_pdf_bytes(pages: list[str]) -> bytes:
    """Create a real in-memory PDF with PyMuPDF for testing."""
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def test_extract_and_split_multipage_pdf() -> None:
    pdf_bytes = _build_pdf_bytes(
        [
            "Chapter 1: Federated Learning\nFederated Learning trains models across decentralized devices without sharing raw user data.",
            "Chapter 2: Edge Computing\nEdge Computing reduces latency by processing data close to IoT sensors instead of distant cloud servers.",
        ]
    )

    extracted = extract_pdf_from_bytes(pdf_bytes, "notes.pdf")
    assert extracted.filename == "notes.pdf"
    assert extracted.total_pages == 2
    assert extracted.non_empty_pages == 2
    assert extracted.pages[0].page_number == 1
    assert "Federated Learning" in extracted.pages[0].text
    assert extracted.pages[1].page_number == 2
    assert "Edge Computing" in extracted.pages[1].text

    chunks = split_extracted_document(extracted, chunk_size=120, chunk_overlap=20)
    assert len(chunks) >= 2
    assert all(c.metadata["filename"] == "notes.pdf" for c in chunks)
    assert all(c.metadata["doc_id"] == extracted.doc_id for c in chunks)
    assert {c.metadata["page"] for c in chunks} == {1, 2}


def test_rejects_non_pdf_extension() -> None:
    with pytest.raises(PDFValidationError):
        extract_pdf_from_bytes(b"%PDF-1.4 fake", "readme.txt")


def test_rejects_empty_file() -> None:
    with pytest.raises(PDFValidationError):
        extract_pdf_from_bytes(b"", "empty.pdf")


def test_rejects_corrupted_pdf() -> None:
    with pytest.raises(PDFProcessingError):
        extract_pdf_from_bytes(b"%PDF-1.4\nnot-a-valid-pdf-stream", "broken.pdf")


def test_rejects_image_only_blank_pdf() -> None:
    blank_pdf = _build_pdf_bytes(["", ""])
    with pytest.raises(PDFProcessingError, match="No extractable text"):
        extract_pdf_from_bytes(blank_pdf, "scanned.pdf")
