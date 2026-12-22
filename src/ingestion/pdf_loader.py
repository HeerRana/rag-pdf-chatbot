"""PDF text extraction using PyMuPDF (fitz) with validation and error handling."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Any

import pymupdf

from src.utils.validators import sanitize_filename, validate_pdf_bytes


class PDFProcessingError(RuntimeError):
    """Raised when a PDF cannot be parsed or contains no extractable text."""


@dataclass(frozen=True)
class ExtractedPage:
    """Represents extracted text for a single PDF page (1-indexed)."""

    page_number: int
    text: str


@dataclass(frozen=True)
class ExtractedDocument:
    """Structured output of PDF extraction."""

    doc_id: str
    filename: str
    total_pages: int
    pages: list[ExtractedPage]
    file_size_bytes: int
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def non_empty_pages(self) -> int:
        return len(self.pages)

    @property
    def total_characters(self) -> int:
        return sum(len(p.text) for p in self.pages)


def _clean_page_text(raw_text: str) -> str:
    """Normalize whitespace while keeping meaningful paragraph structure."""
    if not raw_text:
        return ""
    # Normalize Windows/Mac line endings
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    # Remove soft hyphens across line breaks (common in academic PDFs)
    text = re.sub(r"-\n([a-z])", r"\1", text)
    # Strip trailing spaces on each line
    lines = [line.rstrip() for line in text.split("\n")]
    text = "\n".join(lines)
    # Collapse 3+ consecutive newlines into 2
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def compute_doc_id(file_bytes: bytes) -> str:
    """Generate a deterministic short ID from the PDF content hash."""
    return hashlib.sha256(file_bytes).hexdigest()[:16]


def extract_pdf_from_bytes(
    file_bytes: bytes,
    filename: str,
    max_size_mb: int = 50,
) -> ExtractedDocument:
    """Validate and extract page-level text from PDF bytes."""
    clean_name = sanitize_filename(filename)
    validate_pdf_bytes(file_bytes, clean_name, max_size_mb=max_size_mb)

    try:
        pdf = pymupdf.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise PDFProcessingError(f"Failed to open '{clean_name}': {exc}") from exc

    try:
        if pdf.is_encrypted:
            # Attempt empty password in case PDF only has owner permissions
            if not pdf.authenticate(""):
                raise PDFProcessingError(
                    f"'{clean_name}' is password-protected and cannot be read."
                )

        total_pages = pdf.page_count
        if total_pages == 0:
            raise PDFProcessingError(f"'{clean_name}' has 0 pages.")

        pages: list[ExtractedPage] = []
        for idx in range(total_pages):
            page = pdf.load_page(idx)
            raw_text = page.get_text("text") or ""
            cleaned = _clean_page_text(raw_text)
            if cleaned:
                pages.append(ExtractedPage(page_number=idx + 1, text=cleaned))

        if not pages:
            raise PDFProcessingError(
                f"No extractable text was found in '{clean_name}'. "
                "It may be a scanned image-only PDF without an OCR text layer."
            )

        raw_meta = pdf.metadata or {}
        doc_metadata = {
            "title": (raw_meta.get("title") or "").strip(),
            "author": (raw_meta.get("author") or "").strip(),
            "subject": (raw_meta.get("subject") or "").strip(),
        }

        return ExtractedDocument(
            doc_id=compute_doc_id(file_bytes),
            filename=clean_name,
            total_pages=total_pages,
            pages=pages,
            file_size_bytes=len(file_bytes),
            metadata=doc_metadata,
        )
    finally:
        pdf.close()
