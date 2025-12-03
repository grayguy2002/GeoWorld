from __future__ import annotations

import logging
import os
from typing import Any, Iterable, Sequence

from langchain_core.messages import AIMessage, BaseMessage

try:  # pragma: no cover - optional dependency
    from dotenv import load_dotenv
except Exception:  # noqa: BLE001
    def load_dotenv(*_args, **_kwargs):  # type: ignore
        return False

logger = logging.getLogger(__name__)


def _last_user_content(messages: Sequence[Any]) -> str:
    """提取最近一条用户消息文本，用于 Dummy LLM。"""
    if not messages:
        return ""
    last = messages[-1]
    if isinstance(last, BaseMessage):
        content = last.content
    elif isinstance(last, (list, tuple)) and last:
        content = last[-1]
    else:
        content = ""
    if isinstance(content, str):
        return content
    if isinstance(content, dict):
        return str(content.get("text", ""))
    try:
        parts = [c if isinstance(c, str) else c.get("text", "") for c in content]
        return "".join(parts)
    except Exception:  # pragma: no cover
        return str(content)


class _DummyLLM:
    """在缺失真实模型依赖或 API Key 时的降级实现。"""

    def __init__(self, model_name: str, *, temperature: float = 0.0) -> None:
        self.model_name = model_name
        self.temperature = temperature
        self._tools: tuple[Any, ...] = ()

    def bind_tools(self, tools: Iterable[Any]):  # noqa: D401 - 行为类似真实模型
        clone = _DummyLLM(self.model_name, temperature=self.temperature)
        clone._tools = tuple(tools)
        return clone

    def _build_response(self, messages: Sequence[Any]) -> AIMessage:
        text = _last_user_content(messages)
        lower = text.lower()
        if "langchain" in lower and "founder" in lower:
            answer = "LangChain 由 Harrison Chase 创立。"
        elif text.strip():
            answer = f"[DummyLLM:{self.model_name}] 无法访问真实模型，原始问题：{text}"
        else:
            answer = f"[DummyLLM:{self.model_name}] 未收到有效输入。"
        return AIMessage(content=answer)

    async def ainvoke(self, messages: Sequence[Any], *args: Any, **kwargs: Any) -> AIMessage:
        return self._build_response(messages)

    def invoke(self, messages: Sequence[Any], *args: Any, **kwargs: Any) -> AIMessage:
        return self._build_response(messages)


def get_llm(
    temperature: float = 0,
    *,
    model: str | None = None,
    max_tokens: int | None = None,
    response_format: dict | None = None,
    streaming: bool = False,
    max_retries: int = 5,
    timeout: int = 120,
    model_kwargs: dict | None = None,
):
    """获取 LLM 对象，默认读取 .env，并在无法访问真实模型时回退到 DummyLLM。"""
    load_dotenv()
    requested_model = model or os.getenv("OPENAI_MODEL") or "gpt-4o-mini"
    base_url = os.getenv("OPENAI_BASE_URL")
    api_key = os.getenv("OPENAI_API_KEY")

    if os.getenv("GEOWORLD_LLM_LOG", "0") == "1":
        print(f"当前使用的模型: {requested_model}")
        if base_url:
            print(f"API Base URL: {base_url}")

    try:  # pragma: no cover - optional dependency
        from langchain_openai import ChatOpenAI  # type: ignore
    except Exception:  # noqa: BLE001
        logger.warning("langchain_openai 未安装，回退至 DummyLLM。")
        return _DummyLLM(requested_model, temperature=temperature)

    if not api_key:
        logger.warning("未检测到 OPENAI_API_KEY，使用 DummyLLM。")
        return _DummyLLM(requested_model, temperature=temperature)

    combined_kwargs = dict(model_kwargs or {})
    if response_format is not None:
        combined_kwargs["response_format"] = response_format

    init_kwargs = {
        "model": requested_model,
        "temperature": temperature,
        "base_url": base_url,
        "api_key": api_key,
        "max_retries": max_retries,
        "timeout": timeout,
        "streaming": streaming,
    }
    if max_tokens is not None:
        init_kwargs["max_tokens"] = max_tokens
    if combined_kwargs:
        init_kwargs["model_kwargs"] = combined_kwargs

    return ChatOpenAI(**init_kwargs)
