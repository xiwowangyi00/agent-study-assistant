"""论文项目档案：存储 + 工具 + API 测试。"""
from fastapi.testclient import TestClient

from app.api.deps import get_thesis_projects
from app.main import app
from app.store.db import init_db
from app.store.thesis import ThesisProjectStore


def _store(tmp_path):
    db = tmp_path / "thesis.db"
    init_db(db)
    return ThesisProjectStore(db)


def test_store_save_and_upsert_by_title(tmp_path):
    store = _store(tmp_path)
    p = store.save("基于深度学习的推荐系统", direction="推荐系统", stage="开题")
    assert p["title"] == "基于深度学习的推荐系统"
    assert p["stage"] == "开题"
    assert len(store.list()) == 1

    # 同题目 → 更新而非新建
    p2 = store.save("基于深度学习的推荐系统", direction="推荐系统", stage="写作", deadline="2026-12-01")
    assert p2["id"] == p["id"]
    assert p2["stage"] == "写作"
    assert len(store.list()) == 1

    assert store.delete(p["id"]) is True
    assert store.list() == []


def test_thesis_api(tmp_path):
    db = tmp_path / "thesis.db"
    init_db(db)
    store = ThesisProjectStore(db)
    app.dependency_overrides[get_thesis_projects] = lambda: store
    try:
        with TestClient(app) as client:
            r = client.post(
                "/api/thesis-projects",
                json={"title": "知识图谱综述", "stage": "文献综述", "deadline": "2026-10-01"},
            )
            assert r.status_code == 200
            pid = r.json()["id"]

            assert len(client.get("/api/thesis-projects").json()) == 1

            assert client.delete(f"/api/thesis-projects/{pid}").status_code == 200
            assert client.get("/api/thesis-projects").json() == []
            assert client.delete(f"/api/thesis-projects/{pid}").status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_thesis_project_save_tool(tmp_path, monkeypatch):
    from app.agent import tools as tools_mod

    store = _store(tmp_path)
    monkeypatch.setattr("app.store.thesis.get_thesis_projects", lambda: store)

    registry = tools_mod.build_default_registry()
    out = registry.execute(
        "thesis_project_save",
        '{"title": "情感分析研究", "direction": "NLP", "stage": "选题"}',
    )
    assert "已保存论文项目" in out
    assert store.list()[0]["direction"] == "NLP"
