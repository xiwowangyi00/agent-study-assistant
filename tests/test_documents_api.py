"""文档上传与管理 API 测试（用临时知识库替换真实单例，不联网）。"""
from fastapi.testclient import TestClient

from app.api.deps import get_kb
from app.main import app
from app.rag.kb import KnowledgeBase
from app.store.db import init_db


def test_documents_api_flow(tmp_path):
    db = tmp_path / "kb.db"
    init_db(db)
    kb = KnowledgeBase(db)
    kb.load_from_db()
    app.dependency_overrides[get_kb] = lambda: kb
    try:
        with TestClient(app) as client:
            # 上传成功（带分类）
            r = client.post(
                "/api/documents",
                files={"file": ("数据结构课件.txt", "数据结构是计算机核心课程。", "text/plain")},
                data={"category": "course"},
            )
            assert r.status_code == 200, r.text
            doc = r.json()
            assert doc["status"] == "ready"
            assert doc["category"] == "course"
            assert doc["chunk_count"] >= 1

            # 论文分类
            r2 = client.post(
                "/api/documents",
                files={"file": ("论文.txt", "注意力机制的研究。", "text/plain")},
                data={"category": "thesis"},
            )
            assert r2.status_code == 200
            assert r2.json()["category"] == "thesis"

            # 非法分类
            r3 = client.post(
                "/api/documents",
                files={"file": ("x.txt", "内容", "text/plain")},
                data={"category": "bad"},
            )
            assert r3.status_code == 422

            # 列表与检索
            assert len(client.get("/api/documents").json()) == 2
            hits = kb.search("数据结构")
            assert hits and hits[0]["doc_name"].startswith("数据结构课件")

            # 不支持格式
            r = client.post(
                "/api/documents",
                files={"file": ("bad.exe", b"MZ...", "application/octet-stream")},
            )
            assert r.status_code == 422

            # 删除
            assert client.delete(f"/api/documents/{doc['id']}").status_code == 200
            assert kb.search("数据结构") == []
            thesis_id = r2.json()["id"]
            assert client.delete(f"/api/documents/{thesis_id}").status_code == 200
            assert client.get("/api/documents").json() == []
    finally:
        app.dependency_overrides.clear()
