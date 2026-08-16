"""会话与基础对话 API（阶段 1/2）。"""
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.agent.skills import module_skill
from app.api.deps import get_engine, get_sessions
from app.agent.engine import AgentEngine
from app.config import settings
from app.llm.tokens import estimate_messages_tokens
from app.store.sessions import SessionNotFoundError, SessionStore

router = APIRouter(prefix="/sessions", tags=["chat"])


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.post("")
def create_session(store: SessionStore = Depends(get_sessions)):
    """创建会话。"""
    return store.create()


@router.get("")
def list_sessions(
    archived: bool | None = Query(default=False, description="false 未归档 / true 仅归档 / 缺省同 false"),
    store: SessionStore = Depends(get_sessions),
):
    """列出会话摘要（默认排除已归档）。"""
    return store.list(archived=archived)


@router.get("/{session_id}")
def get_session(session_id: str, store: SessionStore = Depends(get_sessions)):
    """获取会话详情（含全部消息）。"""
    try:
        return store.get_or_404(session_id)
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="会话不存在")


class SessionUpdateIn(BaseModel):
    title: str | None = Field(default=None, max_length=100, description="新标题")
    pinned: bool | None = Field(default=None, description="置顶 / 取消置顶")
    archived: bool | None = Field(default=None, description="归档 / 恢复")


@router.put("/{session_id}")
def update_session(
    session_id: str,
    body: SessionUpdateIn,
    store: SessionStore = Depends(get_sessions),
):
    """重命名 / 置顶 / 归档会话。"""
    try:
        store.get_or_404(session_id)
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="会话不存在")
    if body.title is not None:
        store.rename(session_id, body.title)
    if body.pinned is not None:
        store.set_pinned(session_id, body.pinned)
    if body.archived is not None:
        store.set_archived(session_id, body.archived)
    return store.get(session_id)


@router.post("/{session_id}/clear")
def clear_session(session_id: str, store: SessionStore = Depends(get_sessions)):
    """清空会话消息（保留会话）。"""
    try:
        store.get_or_404(session_id)
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="会话不存在")
    store.clear_messages(session_id)
    return {"cleared": session_id}


@router.get("/{session_id}/context")
def session_context(session_id: str, store: SessionStore = Depends(get_sessions)):
    """会话上下文用量（token 估算，供输入栏显示）。"""
    try:
        session = store.get_or_404(session_id)
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="会话不存在")

    messages = [{"role": "system", "content": settings.system_prompt}]
    if session["module"]:
        skill = module_skill(session["module"])
        if skill:
            messages.append({"role": "system", "content": skill})
    messages.extend(store.messages_for_llm(session_id, settings.session_max_messages))
    return {
        "messages": len(messages),
        "estimated_tokens": estimate_messages_tokens(messages),
        "context_window": settings.context_window,
    }


@router.post("/{session_id}/regenerate")
async def regenerate_reply(
    session_id: str,
    store: SessionStore = Depends(get_sessions),
    engine: AgentEngine = Depends(get_engine),
):
    """重新生成：移除最后一条助手回复，用最后一条用户消息重新跑引擎（SSE 流式）。"""
    try:
        session = store.get_or_404(session_id)
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="会话不存在")

    messages = session["messages"]
    if not messages or messages[-1]["role"] != "assistant":
        raise HTTPException(status_code=400, detail="没有可重新生成的助手回复")
    messages.pop()
    user_text = next(
        (m["content"] for m in reversed(messages) if m["role"] == "user"), None
    )
    if user_text is None:
        raise HTTPException(status_code=400, detail="没有用户消息可重新生成")

    async def event_stream():
        try:
            async for event in engine.run(session_id, user_text, store_user=False):
                yield _sse(event)
        except Exception as exc:  # noqa: BLE001
            yield _sse({"type": "error", "detail": f"{type(exc).__name__}: {exc}"})

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.delete("/{session_id}")
def delete_session(session_id: str, store: SessionStore = Depends(get_sessions)):
    """删除会话。"""
    if not store.delete(session_id):
        raise HTTPException(status_code=404, detail="会话不存在")
    return {"deleted": session_id}


class MessageIn(BaseModel):
    content: str = Field(..., min_length=1, max_length=20000, description="用户消息")
    model: str | None = Field(default=None, description="可选模型：chat / reasoner")


@router.post("/{session_id}/messages")
async def send_message(
    session_id: str,
    body: MessageIn,
    store: SessionStore = Depends(get_sessions),
    engine: AgentEngine = Depends(get_engine),
):
    """发送消息，经 Agent 引擎处理（模块路由 + 工具调用），SSE 流式返回。"""
    try:
        store.get_or_404(session_id)
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="会话不存在")

    async def event_stream():
        try:
            async for event in engine.run(session_id, body.content, model_override=body.model):
                yield _sse(event)
        except Exception as exc:  # noqa: BLE001 —— 把错误转为 SSE error 事件
            yield _sse({"type": "error", "detail": f"{type(exc).__name__}: {exc}"})

    return StreamingResponse(event_stream(), media_type="text/event-stream")
