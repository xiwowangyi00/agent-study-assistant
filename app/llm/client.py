"""LLM 网关：DeepSeek（OpenAI 兼容）异步客户端封装。

阶段 1 能力：普通对话 / 推理模型 / 流式输出 / 超时与自动重试。
"""
from dataclasses import dataclass, field

import httpx
from openai import AsyncOpenAI

from app.config import settings


@dataclass
class ChatDelta:
    """流式输出的一小段：正文内容与（可选的）推理过程。"""
    content: str = ""
    reasoning: str = ""


@dataclass
class ToolCall:
    """模型请求调用某个工具。"""
    id: str
    name: str
    arguments: str  # JSON 字符串


@dataclass
class ChatMessage:
    """完整一次补全结果（非流式）。"""
    content: str = ""
    reasoning: str = ""
    tool_calls: list = field(default_factory=list)


class LLMClient:
    """DeepSeek / OpenAI 兼容聊天客户端（异步）。

    构造时可注入 Settings 与 httpx 客户端（测试用 MockTransport 拦截网络）。
    """

    def __init__(self, s=None, http_client: httpx.AsyncClient | None = None) -> None:
        s = s or settings
        self.chat_model = s.chat_model
        self.reasoner_model = s.reasoner_model
        self.temperature = s.temperature
        self.max_tokens = s.max_tokens
        self._client = AsyncOpenAI(
            api_key=s.deepseek_api_key or "missing-api-key",
            base_url=s.deepseek_base_url,
            timeout=s.request_timeout,
            max_retries=s.llm_max_retries,
            http_client=http_client,
        )

    def _kwargs(self, messages, model, temperature, max_tokens) -> dict:
        kw = {"model": model, "messages": messages}
        # 推理模型（reasoner）不支持 temperature
        if model != self.reasoner_model:
            kw["temperature"] = self.temperature if temperature is None else temperature
        kw["max_tokens"] = self.max_tokens if max_tokens is None else max_tokens
        return kw

    async def chat(
        self,
        messages: list[dict],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> tuple[str, str]:
        """非流式对话，返回 (正文, 推理过程)。"""
        resp = await self._client.chat.completions.create(
            **self._kwargs(messages, model or self.chat_model, temperature, max_tokens)
        )
        msg = resp.choices[0].message
        return msg.content or "", getattr(msg, "reasoning_content", "") or ""

    async def chat_complete(
        self,
        messages: list[dict],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        tools: list[dict] | None = None,
        tool_choice: str | None = None,
        response_format: dict | None = None,
    ) -> ChatMessage:
        """非流式补全（支持工具调用与 JSON 模式），供 Agent 引擎使用。"""
        kwargs = self._kwargs(messages, model or self.chat_model, temperature, max_tokens)
        if tools:
            kwargs["tools"] = tools
        if tool_choice:
            kwargs["tool_choice"] = tool_choice
        if response_format:
            kwargs["response_format"] = response_format
        resp = await self._client.chat.completions.create(**kwargs)
        msg = resp.choices[0].message
        tool_calls = [
            ToolCall(id=tc.id, name=tc.function.name, arguments=tc.function.arguments)
            for tc in (msg.tool_calls or [])
        ]
        return ChatMessage(
            content=msg.content or "",
            reasoning=getattr(msg, "reasoning_content", "") or "",
            tool_calls=tool_calls,
        )

    async def chat_stream(
        self,
        messages: list[dict],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ):
        """流式对话，逐段产出 ChatDelta（可能同时含正文与推理过程）。"""
        stream = await self._client.chat.completions.create(
            **self._kwargs(messages, model or self.chat_model, temperature, max_tokens),
            stream=True,
        )
        async for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            content = getattr(delta, "content", None) or ""
            reasoning = getattr(delta, "reasoning_content", None) or ""
            if content or reasoning:
                yield ChatDelta(content=content, reasoning=reasoning)
