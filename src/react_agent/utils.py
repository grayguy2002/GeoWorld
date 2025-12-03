"""Utility & helper functions adapted for GeoWorld v2."""

from __future__ import annotations

import os
from typing import Optional, Tuple

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(*args, **kwargs):
        return False


def get_llm(
    model: str | None = None,
    temperature: float = 0,
    *,
    max_tokens: int | None = None,
    response_format: dict | None = None,
    streaming: bool = False,
    max_retries: int = 5,
    timeout: int = 120,
    model_kwargs: dict | None = None,
) -> BaseChatModel:
    """
    获取LLM对象，参考v1中的实现，适配v2使用。
    """
    # Ensure .env variables are loaded - check multiple locations
    load_dotenv()  # Current directory
    load_dotenv("../.env")  # Parent directory (root of project)
    load_dotenv("../../.env")  # Two levels up

    # Use provided model or get from environment
    model_name = model or os.getenv("OPENAI_MODEL") or "gpt-4o-mini"
    base_url = os.getenv("OPENAI_BASE_URL")
    api_key = os.getenv("OPENAI_API_KEY")

    if os.getenv("GEOWORLD_LLM_LOG", "0") == "1":
        print(f"当前使用的模型: {model_name}")
        if base_url:
            print(f"API Base URL: {base_url}")

    try:
        from langchain_openai import ChatOpenAI
    except ImportError as e:
        print(f"❌ langchain_openai 未安装: {e}")
        raise ImportError("需要安装 langchain_openai: pip install langchain_openai")

    # Handle missing API key gracefully
    if not api_key:
        print("⚠️  OPENAI_API_KEY 未设置!")
        print("请设置环境变量或创建 .env 文件:")
        print("OPENAI_API_KEY=sk-your-key-here")
        print("OPENAI_MODEL=gpt-4o-mini")
        raise ValueError("OPENAI_API_KEY is required")

    combined_kwargs = dict(model_kwargs or {})
    if response_format is not None:
        combined_kwargs["response_format"] = response_format

    init_kwargs = {
        "model": model_name,
        "temperature": temperature,
        "api_key": api_key,
        "max_retries": max_retries,
        "timeout": timeout,
        "streaming": streaming,
    }

    if base_url:
        init_kwargs["base_url"] = base_url
    if max_tokens is not None:
        init_kwargs["max_tokens"] = max_tokens
    if combined_kwargs:
        init_kwargs["model_kwargs"] = combined_kwargs

    return ChatOpenAI(**init_kwargs)


def get_message_text(msg: BaseMessage) -> str:
    """Get the text content of a message."""
    content = msg.content
    if isinstance(content, str):
        return content
    if isinstance(content, dict):
        return content.get("text", "")
    texts = [c if isinstance(c, str) else (c.get("text") or "") for c in content]
    return "".join(texts).strip()


def _parse_model_name(fully_specified_name: str) -> Tuple[str | None, str]:
    """Parse provider/model format."""
    if "/" in fully_specified_name:
        provider, model = fully_specified_name.split("/", maxsplit=1)
        return provider, model
    return None, fully_specified_name


def load_chat_model(fully_specified_name: str) -> BaseChatModel:
    """Load a chat model using GeoWorld unified LLM factory."""
    _provider, model = _parse_model_name(fully_specified_name)
    return get_llm(model=model)


MODEL_CONTEXT_LIMITS: dict[str, int] = {
    "gpt-4o": 128_000,
    "gpt-4o-mini": 128_000,
    "gpt-4.1": 128_000,
    "gpt-4.1-mini": 128_000,
    "gpt-4-turbo": 128_000,
    "gpt-4.1-nano": 65_536,
    "o1": 200_000,
    "o1-mini": 200_000,
}
DEFAULT_CONTEXT_LIMIT = 128_000


def _normalize_model_slug(model_name: str) -> str:
    return model_name.split("/", 1)[-1].lower()


def resolve_model_context_limit(model_name: str) -> int:
    slug = _normalize_model_slug(model_name)
    for prefix, limit in MODEL_CONTEXT_LIMITS.items():
        if slug.startswith(prefix):
            return limit
    return DEFAULT_CONTEXT_LIMIT


def extract_total_tokens(message: BaseMessage) -> Optional[int]:
    usage = getattr(message, "usage_metadata", None)
    if isinstance(usage, dict):
        total = usage.get("total_tokens")
        if isinstance(total, int):
            return total
        input_tokens = usage.get("input_tokens")
        output_tokens = usage.get("output_tokens")
        if isinstance(input_tokens, int) and isinstance(output_tokens, int):
            return input_tokens + output_tokens

    response_metadata = getattr(message, "response_metadata", None)
    if isinstance(response_metadata, dict):
        token_usage = response_metadata.get("token_usage") or response_metadata.get("usage")
        if isinstance(token_usage, dict):
            total = token_usage.get("total_tokens")
            if isinstance(total, int):
                return total
            prompt = token_usage.get("prompt_tokens") or token_usage.get("input_tokens")
            completion = token_usage.get("completion_tokens") or token_usage.get("output_tokens")
            if isinstance(prompt, int) and isinstance(completion, int):
                return prompt + completion

    additional_kwargs = getattr(message, "additional_kwargs", None)
    if isinstance(additional_kwargs, dict):
        usage = additional_kwargs.get("usage")
        if isinstance(usage, dict):
            total = usage.get("total_tokens")
            if isinstance(total, int):
                return total

    return None


def compute_context_percent(model_name: str, message: BaseMessage) -> Optional[int]:
    total_tokens = extract_total_tokens(message)
    if total_tokens is None:
        return None
    limit = resolve_model_context_limit(model_name)
    used = min(total_tokens, limit)
    remaining = max(limit - used, 0)
    percent = int(round((remaining / limit) * 100))
    return max(0, min(100, percent))
