"""Agent 引擎测试：FakeLLM + 真实路由/工具/会话存储（不联网）。"""
from app.agent.engine import AgentEngine
from app.llm.client import ChatMessage, ToolCall
from app.store.sessions import SessionStore


class FakeLLM:
    """第一次请求返回工具调用，第二次返回最终文本。"""

    chat_model = "deepseek-chat"
    reasoner_model = "deepseek-reasoner"

    def __init__(self, final: str = "6 × 7 = 42"):
        self.final = final
        self.calls = 0
        self.messages = []

    async def chat_complete(self, messages, **kwargs):
        self.calls += 1
        self.messages.append(list(messages))
        if self.calls == 1:
            return ChatMessage(
                tool_calls=[
                    ToolCall(
                        id="call_1",
                        name="calculate",
                        arguments='{"expression": "6*7"}',
                    )
                ]
            )
        return ChatMessage(content=self.final)


async def test_engine_tool_loop_and_persistence():
    llm = FakeLLM()
    store = SessionStore()
    engine = AgentEngine(llm=llm, store=store)
    sid = store.create()["id"]

    events = [e async for e in engine.run(sid, "计算 6*7")]
    types = [e["type"] for e in events]

    assert "module" in types  # 首次路由产生 module 事件
    assert "tool_start" in types
    assert "tool_result" in types
    assert types[-2] == "delta"
    assert types[-1] == "message"
    assert events[-1]["content"] == "6 × 7 = 42"

    # 消息落库：user + assistant
    session = store.get(sid)
    assert session["module"] == "general"  # "计算" 无模块关键词 → general
    assert [m["role"] for m in session["messages"]] == ["user", "assistant"]
    assert session["messages"][-1]["content"] == "6 × 7 = 42"

    # 引擎给 LLM 的消息：system 核心提示词 + 历史（含用户消息）
    first_call = llm.messages[0]
    assert first_call[0]["role"] == "system"
    assert first_call[-1] == {"role": "user", "content": "计算 6*7"}


async def test_engine_routes_course_and_sticky_module():
    llm = FakeLLM()
    store = SessionStore()
    engine = AgentEngine(llm=llm, store=store)
    sid = store.create()["id"]

    events = [e async for e in engine.run(sid, "帮我总结这份课件")]
    module_event = next(e for e in events if e["type"] == "module")
    assert module_event["module"] == "course"

    # 粘性：后续无关键词消息保持 course 模块
    events2 = [e async for e in engine.run(sid, "继续，深入讲讲")]
    module_events2 = [e for e in events2 if e["type"] == "module"]
    assert module_events2 == []  # 模块未变化，不重复发 module 事件
    assert store.get(sid)["module"] == "course"


async def test_engine_switch_command():
    llm = FakeLLM()
    store = SessionStore()
    engine = AgentEngine(llm=llm, store=store)
    sid = store.create()["id"]

    events = [e async for e in engine.run(sid, "进入作业模式")]
    module_event = next(e for e in events if e["type"] == "module")
    assert module_event["module"] == "homework"


async def test_engine_error_yields_error_event():
    class BrokenLLM(FakeLLM):
        async def chat_complete(self, messages, **kwargs):
            raise RuntimeError("boom")

    engine = AgentEngine(llm=BrokenLLM(), store=SessionStore())
    sid = engine.store.create()["id"]
    events = [e async for e in engine.run(sid, "你好")]
    assert events[-1]["type"] == "error"
    assert "boom" in events[-1]["detail"]


async def test_engine_english_directive(tmp_path, monkeypatch):
    from app.core import runtime as runtime_mod
    from app.core.runtime import RuntimeConfig

    cfg = RuntimeConfig(tmp_path / "s.json")
    cfg.update({"language": "en"})
    monkeypatch.setattr(runtime_mod, "_runtime", cfg)

    llm = FakeLLM()
    engine = AgentEngine(llm=llm, store=SessionStore())
    sid = engine.store.create()["id"]
    [e async for e in engine.run(sid, "hello")]
    first_call = llm.messages[0]
    assert any(
        m["role"] == "system" and "English" in m["content"]
        for m in first_call
    )
