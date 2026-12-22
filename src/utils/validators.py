"""Input validation helpers for uploaded PDFs and user queries."""

from __future__ import annotations

import re
from pathlib import Path


class PDFValidationError(ValueError):
    """Raised when an uploaded file fails PDF validation."""


def sanitize_filename(filename: str) -> str:
    """Return a safe basename for an uploaded file."""
    base = Path(filename or "document.pdf").name
    cleaned = re.sub(r"[^\w.\- ()]", "_", base).strip()
    return cleaned or "document.pdf"


def validate_pdf_bytes(file_bytes: bytes, filename: str, max_size_mb: int = 50) -> None:
    """Validate basic PDF file integrity before parsing."""
    if not filename or not filename.lower().endswith(".pdf"):
        raise PDFValidationError(f"'{filename or 'unknown'}' is not a .pdf file.")

    if not file_bytes:
        raise PDFValidationError(f"'{filename}' is empty (0 bytes).")

    max_bytes = max_size_mb * 1024 * 1024
    if len(file_bytes) > max_bytes:
        size_mb = len(file_bytes) / (1024 * 1024)
        raise PDFValidationError(
            f"'{filename}' ({size_mb:.1f} MB) exceeds the {max_size_mb} MB limit."
        )

    # Standard PDF files start with %PDF- (allow leading whitespace/BOM if present)
    header = file_bytes[:1024].lstrip()
    if not header.startswith(b"%PDF-"):
        raise PDFValidationError(
            f"'{filename}' does not appear to be a valid PDF document (missing %PDF header)."
        )
