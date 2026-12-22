"""Centralized configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=False)


def _get_setting(name: str, default: str = "") -> str:
    """Read setting from environment variables first, then Streamlit secrets if available."""
    raw = os.getenv(name, "").strip()
    if raw:
        return raw
    try:
        import streamlit as st

        if name in st.secrets:
            val = str(st.secrets[name]).strip()
            if val:
                return val
    except Exception:
        pass
    return default


def _get_int(name: str, default: int) -> int:
    raw = _get_setting(name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _get_float(name: str, default: float) -> float:
    raw = _get_setting(name)
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _clean_secret(name: str) -> str:
    value = _get_setting(name)
    placeholder_prefixes = ("your_", "sk-your", "gsk_your")
    if not value or value.lower().startswith(placeholder_prefixes):
        return ""
    return value


@dataclass(frozen=True)
class AppConfig:
    """Application settings resolved from environment variables and defaults."""

    project_root: Path = PROJECT_ROOT
    data_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "data")
    uploads_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "data" / "uploads")
    chroma_persist_dir: Path = field(
        default_factory=lambda: Path(
            os.getenv("CHROMA_PERSIST_DIR", str(PROJECT_ROOT / "data" / "chroma_db"))
        )
    )
    chroma_collection_name: str = field(
        default_factory=lambda: os.getenv("CHROMA_COLLECTION_NAME", "pdf_knowledge_base").strip()
        or "pdf_knowledge_base"
    )
    registry_path: Path = field(
        default_factory=lambda: PROJECT_ROOT / "data" / "document_registry.json"
    )

    # LLM configuration
    llm_provider: str = field(
        default_factory=lambda: (_get_setting("LLM_PROVIDER", "gemini").lower() or "gemini")
    )
    google_api_key: str = field(default_factory=lambda: _clean_secret("GOOGLE_API_KEY"))
    groq_api_key: str = field(default_factory=lambda: _clean_secret("GROQ_API_KEY"))
    openai_api_key: str = field(default_factory=lambda: _clean_secret("OPENAI_API_KEY"))

    gemini_model: str = field(
        default_factory=lambda: _get_setting("GEMINI_MODEL", "gemini-3.5-flash-lite")
        or "gemini-3.5-flash-lite"
    )
    groq_model: str = field(
        default_factory=lambda: _get_setting("GROQ_MODEL", "llama-3.3-70b-versatile")
        or "llama-3.3-70b-versatile"
    )
    openai_model: str = field(
        default_factory=lambda: _get_setting("OPENAI_MODEL", "gpt-4o-mini") or "gpt-4o-mini"
    )
    llm_temperature: float = field(default_factory=lambda: _get_float("LLM_TEMPERATURE", 0.2))

    # Embedding & RAG parameters
    embedding_model: str = field(
        default_factory=lambda: os.getenv(
            "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
        ).strip()
        or "sentence-transformers/all-MiniLM-L6-v2"
    )
    chunk_size: int = field(default_factory=lambda: _get_int("CHUNK_SIZE", 1000))
    chunk_overlap: int = field(default_factory=lambda: _get_int("CHUNK_OVERLAP", 200))
    retrieval_top_k: int = field(default_factory=lambda: _get_int("RETRIEVAL_TOP_K", 5))
    max_upload_mb: int = field(default_factory=lambda: _get_int("MAX_UPLOAD_MB", 50))

    def ensure_directories(self) -> None:
        """Ensure local runtime directories exist."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.chroma_persist_dir.mkdir(parents=True, exist_ok=True)

    def configured_providers(self) -> list[str]:
        """Return providers that currently have a non-placeholder API key configured."""
        available: list[str] = []
        if self.google_api_key:
            available.append("gemini")
        if self.groq_api_key:
            available.append("groq")
        if self.openai_api_key:
            available.append("openai")
        return available

    def provider_order(self, preferred_provider: str | None = None) -> list[str]:
        """Return ordered list of providers to try (preferred first, then configured fallbacks)."""
        preferred = (preferred_provider or self.llm_provider).strip().lower()
        configured = self.configured_providers()
        ordered: list[str] = []
        if preferred in configured:
            ordered.append(preferred)
        for p in configured:
            if p not in ordered:
                ordered.append(p)
        return ordered


def load_config() -> AppConfig:
    """Reload .env and return a fresh AppConfig instance."""
    load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=True)
    cfg = AppConfig()
    cfg.ensure_directories()
    return cfg
