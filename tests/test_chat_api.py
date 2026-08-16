"""会话与基础对话 API 测试（FakeEngine 替换真实引擎，不联网）。"""
import json

from fastapi.testclient import TestClient

from app.api.deps import get_engine
from app.main import app


class FakeEngine:
    def __init__(self, events=None):
        self.events = events if events is not None else [
            {"type": "module", "module": "general"},
            {"type": "delta", "content": "模拟回复"},
            {"type": "message", "content": "模拟回复", "message_id": "m1"},
        ]

    async def run(self, session_id, user_text, model_override=None):
        for event in self.events:
            yield event


def _parse_sse(text: str) -> list[dict]:
    return [json.loads(line[6:]) for line in text.splitlines() if line.startswith("data: ")]


def test_session_crud():
    with TestClient(app) as client:
        r = client.post("/api/sessions")
        assert r.status_code == 200
        sid = r.json()["id"]

        assert any(s["id"] == sid for s in client.get("/api/sessions").json())
        assert client.get(f"/api/sessions/{sid}").json()["messages"] == []

        assert client.delete(f"/api/sessions/{sid}").status_code == 200
        assert client.get(f"/api/sessions/{sid}").status_code == 404


def test_send_message_sse_flow():
    fake = FakeEngine()
    app.dependency_overrides[get_engine] = lambda: fake
    try:
        with TestClient(app) as client:
            sid = client.post("/api/sessions").json()["id"]
            r = client.post(f"/api/sessions/{sid}/messages", json={"content": "你好"})
            assert r.status_code == 200
            assert "text/event-stream" in r.headers["content-type"]

            events = _parse_sse(r.text)
            types = [e["type"] for e in events]
            assert types == ["module", "delta", "message"]
            assert events[-1]["content"] == "模拟回复"
    finally:
        app.dependency_overrides.clear()


def test_send_message_404():
    with TestClient(app) as client:
        r = client.post("/api/sessions/not-exist/messages", json={"content": "hi"})
        assert r.status_code == 404


def test_session_context_endpoint():
    with TestClient(app) as client:
        sid = client.post("/api/sessions").json()["id"]
        c = client.get(f"/api/sessions/{sid}/context").json()
        assert c["messages"] == 1  # system 提示词
        assert c["estimated_tokens"] > 0
        assert c["context_window"] > 0


def test_session_rename_pin_clear():
    with TestClient(app) as client:
        sid = client.post("/api/sessions").json()["id"]

        r = client.put(f"/api/sessions/{sid}", json={"title": "我的复习"})
        assert r.status_code == 200
        assert r.json()["title"] == "我的复习"

        r = client.put(f"/api/sessions/{sid}", json={"pinned": True})
        assert r.json()["pinned"] is True

        # 置顶会话排在最前
        s = client.post("/api/sessions").json()["id"]
        listing = client.get("/api/sessions").json()
        assert listing[0]["id"] == sid

        r = client.post(f"/api/sessions/{sid}/clear")
        assert r.status_code == 200
        assert client.get(f"/api/sessions/{sid}").json()["messages"] == []


def test_regenerate_requires_assistant_reply():
    with TestClient(app) as client:
        sid = client.post("/api/sessions").json()["id"]
        # 没有助手回复 → 400
        r = client.post(f"/api/sessions/{sid}/regenerate")
        assert r.status_code == 400


def test_session_archive_and_restore():
    with TestClient(app) as client:
        sid = client.post("/api/sessions").json()["id"]

        # 归档
        r = client.put(f"/api/sessions/{sid}", json={"archived": True})
        assert r.json()["archived"] is True
        # 默认列表不含归档
        assert all(s["id"] != sid for s in client.get("/api/sessions").json())
        # 归档列表包含
        assert any(s["id"] == sid for s in client.get("/api/sessions", params={"archived": "true"}).json())

        # 恢复
        r = client.put(f"/api/sessions/{sid}", json={"archived": False})
        assert r.json()["archived"] is False
        assert any(s["id"] == sid for s in client.get("/api/sessions").json())

        # 删除
        assert client.delete(f"/api/sessions/{sid}").status_code == 200
        assert client.get(f"/api/sessions/{sid}").status_code == 404
