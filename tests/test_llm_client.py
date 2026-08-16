"""LLM 客户端测试：用 httpx.MockTransport 模拟 DeepSeek 响应，不发起真实网络请求。"""
import json

import httpx
import pytest

from app.llm.client import ChatDelta, LLMClient


class _FakeSettings:
    """测试用最小配置，不依赖 .env。"""

    deepseek_api_key = "test-key"
    deepseek_base_url = "https://api.deepseek.com"
    chat_model = "deepseek-chat"
    reasoner_model = "deepseek-reasoner"
    temperature = 0.7
    max_tokens = 1024
    llm_max_retries = 0
    request_timeout = 120.0


def _completion_json(content: str, model: str) -> dict:
    return {
        "id": "chatcmpl-test",
        "object": "chat.completion",
        "created": 0,
        "model": model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 2, "completion_tokens": 3, "total_tokens": 5},
    }


def _stream_body(chunks: list[str]) -> str:
    body = "".join(
        f"data: {json.dumps({'choices': [{'index': 0, 'delta': {'content': c}}]})}\n\n"
        for c in chunks
    )
    return body + "data: [DONE]\n\n"


def _make_client(handler):
    transport = httpx.MockTransport(handler)
    http_client = httpx.AsyncClient(transport=transport)
    return LLMClient(s=_FakeSettings(), http_client=http_client), http_client


@pytest.mark.asyncio
async def test_chat_non_stream():
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_completion_json("你好，同学！", "deepseek-chat"))

    llm, http = _make_client(handler)
    try:
        content, reasoning = await llm.chat([{"role": "user", "content": "hi"}])
        assert content == "你好，同学！"
        assert reasoning == ""
    finally:
        await http.aclose()


@pytest.mark.asyncio
async def test_chat_stream_concats_deltas():
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=_stream_body(["你", "好", "！"]))

    llm, http = _make_client(handler)
    try:
        chunks = [d async for d in llm.chat_stream([{"role": "user", "content": "hi"}])]
        assert all(isinstance(d, ChatDelta) for d in chunks)
        assert "".join(d.content for d in chunks) == "你好！"
    finally:
        await http.aclose()


@pytest.mark.asyncio
async def test_reasoner_skips_temperature():
    """推理模型请求不应携带 temperature 参数。"""

    async def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["model"] == "deepseek-reasoner"
        assert "temperature" not in body
        return httpx.Response(200, json=_completion_json("推理结果", "deepseek-reasoner"))

    llm, http = _make_client(handler)
    try:
        content, _ = await llm.chat(
            [{"role": "user", "content": "q"}], model=llm.reasoner_model
        )
        assert content == "推理结果"
    finally:
        await http.aclose()


class _RetrySettings(_FakeSettings):
    llm_max_retries = 2


class _OneRetrySettings(_FakeSettings):
    llm_max_retries = 1


@pytest.mark.asyncio
async def test_retries_on_rate_limit_then_success():
    """429 触发自动重试，最终成功。"""
    calls = {"n": 0}

    async def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(429, json={"error": {"message": "rate limited"}})
        return httpx.Response(200, json=_completion_json("ok", "deepseek-chat"))

    transport = httpx.MockTransport(handler)
    http_client = httpx.AsyncClient(transport=transport)
    llm = LLMClient(s=_RetrySettings(), http_client=http_client)
    try:
        content, _ = await llm.chat([{"role": "user", "content": "hi"}])
        assert content == "ok"
        assert calls["n"] == 2
    finally:
        await http_client.aclose()


@pytest.mark.asyncio
async def test_raises_after_failed_retries():
    """持续 500 时重试耗尽后抛错。"""

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": {"message": "boom"}})

    transport = httpx.MockTransport(handler)
    http_client = httpx.AsyncClient(transport=transport)
    llm = LLMClient(s=_OneRetrySettings(), http_client=http_client)
    try:
        with pytest.raises(Exception):
            await llm.chat([{"role": "user", "content": "hi"}])
    finally:
        await http_client.aclose()
