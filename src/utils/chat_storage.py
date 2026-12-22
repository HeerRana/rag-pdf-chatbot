"""Local JSON persistence for chat history and UI preferences."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_chat_history(path: Path) -> list[dict[str, Any]]:
    """Load saved chat messages from disk, returning [] if missing or invalid."""
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_chat_history(path: Path, messages: list[dict[str, Any]]) -> None:
    """Persist chat messages to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(messages, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def clear_chat_history(path: Path) -> None:
    """Remove saved chat messages on disk."""
    if path.exists():
        path.unlink(missing_ok=True)


def load_ui_prefs(path: Path) -> dict[str, Any]:
    """Load persisted UI preferences (e.g., light/dark theme)."""
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_ui_prefs(path: Path, prefs: dict[str, Any]) -> None:
    """Persist UI preferences to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(prefs, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
