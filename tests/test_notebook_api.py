"""错题本 API 测试（依赖注入临时库，不联网）。"""
from fastapi.testclient import TestClient

from app.api.deps import get_notebook
from app.main import app
from app.store.db import init_db
from app.store.notebook import WrongQuestionStore


def test_wrong_questions_api(tmp_path):
    db = tmp_path / "nb.db"
    init_db(db)
    store = WrongQuestionStore(db)
    app.dependency_overrides[get_notebook] = lambda: store
    try:
        with TestClient(app) as client:
            # 新增
            r = client.post(
                "/api/wrong-questions",
                json={
                    "question": "lim x->0 sinx/x?",
                    "subject": "高等数学",
                    "answer": "1",
                    "knowledge_points": ["极限"],
                },
            )
            assert r.status_code == 200, r.text
            qid = r.json()["id"]

            # 列表与过滤
            assert len(client.get("/api/wrong-questions").json()) == 1
            assert len(client.get("/api/wrong-questions", params={"subject": "高等数学"}).json()) == 1
            assert len(client.get("/api/wrong-questions", params={"reviewed": "false"}).json()) == 1
            assert len(client.get("/api/wrong-questions", params={"reviewed": "true"}).json()) == 0

            # 考点统计
            stats = client.get("/api/wrong-questions/stats").json()
            assert stats[0]["knowledge_point"] == "极限"
            assert stats[0]["count"] == 1

            # 组卷
            practice = client.get("/api/wrong-questions/practice", params={"count": 2}).json()
            assert len(practice) == 1

            # 标记已掌握 + 删除
            assert client.put(f"/api/wrong-questions/{qid}/review", json={"reviewed": True}).status_code == 200
            assert len(client.get("/api/wrong-questions", params={"reviewed": "true"}).json()) == 1

            assert client.delete(f"/api/wrong-questions/{qid}").status_code == 200
            assert client.get("/api/wrong-questions").json() == []
            assert client.delete(f"/api/wrong-questions/{qid}").status_code == 404
    finally:
        app.dependency_overrides.clear()
