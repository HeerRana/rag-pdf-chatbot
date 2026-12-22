"""Formatting utilities for downloading answers and chat transcripts."""

from __future__ import annotations

from datetime import datetime
from typing import Any


def format_answer_markdown(
    question: str,
    answer: str,
    sources: list[dict[str, Any]] | None = None,
) -> str:
    """Format a single Q&A pair and its citations as Markdown."""
    lines = [
        "# DocuMind AI Response",
        "",
        f"*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*",
        "",
        "## Question",
        question.strip() if question else "_(Quick Action)_",
        "",
        "## Answer",
        answer.strip(),
    ]

    if sources:
        lines.extend(["", "## Source References"])
        for idx, src in enumerate(sources, start=1):
            filename = src.get("filename", "Unknown PDF")
            page = src.get("page", "?")
            excerpt = (src.get("excerpt") or "").replace("\n", " ").strip()
            lines.append(f"{idx}. **{filename}** (Page {page})")
            if excerpt:
                lines.append(f"   > {excerpt}")

    return "\n".join(lines).strip() + "\n"


def format_conversation_markdown(messages: list[dict[str, Any]]) -> str:
    """Format an entire chat conversation with citations as Markdown."""
    lines = [
        "# DocuMind AI Conversation Export",
        "",
        f"*Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*",
        "",
        "---",
    ]

    for msg in messages:
        role = msg.get("role", "assistant")
        content = (msg.get("content") or "").strip()
        if role == "user":
            lines.extend(["", f"### You", "", content])
        else:
            lines.extend(["", "### DocuMind AI", "", content])
            sources = msg.get("sources") or []
            if sources:
                lines.extend(["", "**Sources:**"])
                for idx, src in enumerate(sources, start=1):
                    filename = src.get("filename", "Unknown PDF")
                    page = src.get("page", "?")
                    lines.append(f"- [{idx}] {filename} — Page {page}")
        lines.extend(["", "---"])

    return "\n".join(lines).strip() + "\n"
