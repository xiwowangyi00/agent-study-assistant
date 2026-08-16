"""端到端集成测试：真实 Agent 引擎 + 脚本化 LLM + 临时存储（不联网）。

覆盖：模块路由 → knowledge_search 工具 → wrong_question_add 工具 → 最终回答落库。
"""
import json

from fastapi.testclient import TestClient

from app.api.deps import get_llm
from app.llm.client import ChatMessage, ToolCall
from app.main import app
from app.rag.kb import KnowledgeBase
from app.store.db import init_db
from app.store.notebook import WrongQuestionStore


class ScriptedLLM:
    """按调用次数返回：1) knowledge_search 2) wrong_question_add 3) 最终文本。"""

    chat_model = "deepseek-chat"
    reasoner_model = "deepseek-reasoner"

    def __init__(self):
        self.calls = []

    async def chat_complete(self, messages, **kwargs):
        self.calls.append(list(messages))
        n = len(self.calls)
        if n == 1:
            return ChatMessage(
                tool_calls=[ToolCall(id="c1", name="knowledge_search", arguments='{"query": "二叉树"}')]
            )
        if n == 2:
            return ChatMessage(
                tool_calls=[
                    ToolCall(
                        id="c2",
                        name="wrong_question_add",
                        arguments='{"question": "二叉树最多几个子节点？", "knowledge_points": ["二叉树"]}',
                    )
                ]
            )
        return ChatMessage(content="**总结** [来源：课件.md · 二叉树]")


def _parse_sse(text: str) -> list[dict]:
    return [json.loads(line[6:]) for line in text.splitlines() if line.startswith("data: ")]


def test_e2e_chat_with_tools(tmp_path, monkeypatch):
    # 清掉此前测试缓存的引擎/LLM（它们绑定真实 LLM），确保走脚本化 LLM
    app.state.engine = None
    app.state.llm = None

    # 临时知识库（含一篇带章节的文档）
    kb_db = tmp_path / "kb.db"
    init_db(kb_db)
    kb = KnowledgeBase(kb_db)
    kb.load_from_db()
    kb.add_document("课件.md", "# 二叉树\n二叉树每个节点最多有两个子节点。", category="course")
    monkeypatch.setattr("app.rag.kb._kb", kb)

    # 临时错题本
    nb_db = tmp_path / "nb.db"
    init_db(nb_db)
    nb = WrongQuestionStore(nb_db)
    monkeypatch.setattr("app.store.notebook._notebook", nb)

    llm = ScriptedLLM()
    app.dependency_overrides[get_llm] = lambda: llm
    try:
        with TestClient(app) as client:
            sid = client.post("/api/sessions").json()["id"]
            r = client.post(f"/api/sessions/{sid}/messages", json={"content": "帮我总结二叉树"})
            assert r.status_code == 200, r.text
            events = _parse_sse(r.text)
            types = [e["type"] for e in events]

            assert "module" in types  # 路由到 course
            assert "tool_start" in types
            assert "tool_result" in types
            assert types[-2] == "delta"
            assert types[-1] == "message"

            # 知识库检索命中（临时 kb，带章节）
            tool_results = [e for e in events if e["type"] == "tool_result"]
            assert any("课件.md" in e["summary"] for e in tool_results)
            assert any("二叉树" in e["summary"] for e in tool_results)

            # 错题入库
            assert len(nb.list()) == 1
            assert nb.list()[0]["knowledge_points"] == ["二叉树"]

            # 最终消息落库
            detail = client.get(f"/api/sessions/{sid}").json()
            assert detail["messages"][-1]["role"] == "assistant"
            assert "课件.md" in detail["messages"][-1]["content"]
    finally:
        app.dependency_overrides.clear()
