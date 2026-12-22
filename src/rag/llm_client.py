"""LLM client factory supporting Google Gemini, Groq, and OpenAI via LangChain."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage

from src.config import AppConfig


class LLMConfigurationError(RuntimeError):
    """Raised when no valid LLM API key is configured."""


class LLMInvocationError(RuntimeError):
    """Raised when all configured LLM providers fail to respond."""


@dataclass(frozen=True)
class LLMCallResult:
    """Contains generated text along with the provider and model used."""

    content: str
    provider: str
    model: str


def build_chat_model(config: AppConfig, provider: str) -> tuple[BaseChatModel, str]:
    """Instantiate a LangChain chat model for the specified provider."""
    provider = provider.strip().lower()

    if provider == "gemini":
        if not config.google_api_key:
            raise LLMConfigurationError("GOOGLE_API_KEY is not configured.")
        from langchain_google_genai import ChatGoogleGenerativeAI

        llm = ChatGoogleGenerativeAI(
            model=config.gemini_model,
            google_api_key=config.google_api_key,
            temperature=config.llm_temperature,
        )
        return llm, config.gemini_model

    if provider == "groq":
        if not config.groq_api_key:
            raise LLMConfigurationError("GROQ_API_KEY is not configured.")
        from langchain_groq import ChatGroq

        llm = ChatGroq(
            model=config.groq_model,
            groq_api_key=config.groq_api_key,
            temperature=config.llm_temperature,
        )
        return llm, config.groq_model

    if provider == "openai":
        if not config.openai_api_key:
            raise LLMConfigurationError("OPENAI_API_KEY is not configured.")
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            model=config.openai_model,
            api_key=config.openai_api_key,
            temperature=config.llm_temperature,
        )
        return llm, config.openai_model

    raise LLMConfigurationError(f"Unsupported LLM provider '{provider}'.")


def _extract_text_content(response: Any) -> str:
    """Extract clean text from a LangChain AIMessage across providers."""
    content = getattr(response, "content", response)
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
        return "\n".join(parts).strip()
    return str(content).strip()


def invoke_with_fallback(
    config: AppConfig,
    messages: list[BaseMessage],
    preferred_provider: str | None = None,
) -> LLMCallResult:
    """Invoke the preferred LLM provider, falling back to other configured providers."""
    providers = config.provider_order(preferred_provider)
    if not providers:
        raise LLMConfigurationError(
            "No LLM API key is configured. Please add GOOGLE_API_KEY, GROQ_API_KEY, "
            "or OPENAI_API_KEY to your .env file."
        )

    errors: list[str] = []
    for provider in providers:
        try:
            model, model_name = build_chat_model(config, provider)
            response = model.invoke(messages)
            text = _extract_text_content(response)
            if not text:
                raise RuntimeError(f"Empty response returned by {provider} ({model_name}).")
            return LLMCallResult(content=text, provider=provider, model=model_name)
        except Exception as exc:
            errors.append(f"{provider}: {exc}")

    raise LLMInvocationError(
        "All configured LLM providers failed:\n- " + "\n- ".join(errors)
    )
