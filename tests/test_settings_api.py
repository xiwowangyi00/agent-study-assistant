"""设置 API 测试（monkeypatch 运行时配置，不污染真实设置文件）。"""
from fastapi.testclient import TestClient

from app.core import runtime as runtime_mod
from app.core.runtime import RuntimeConfig
from app.main import app


def _patch_runtime(tmp_path, monkeypatch):
    cfg = RuntimeConfig(tmp_path / "settings.json")
    monkeypatch.setattr(runtime_mod, "_runtime", cfg)
    return cfg


def test_get_settings_shape(tmp_path, monkeypatch):
    _patch_runtime(tmp_path, monkeypatch)
    with TestClient(app) as client:
        r = client.get("/api/settings")
        assert r.status_code == 200
        data = r.json()
        assert data["language"] in ("zh", "en")
        assert "theme" in data
        assert set(data["permissions"]) == {"web_search", "file_access", "knowledge_search", "upload"}
        assert "has_key" in data["provider"]


def test_update_settings_persists(tmp_path, monkeypatch):
    cfg = _patch_runtime(tmp_path, monkeypatch)
    with TestClient(app) as client:
        r = client.put(
            "/api/settings",
            json={"language": "en", "theme": "green", "permissions": {"web_search": False, "upload": True}},
        )
        assert r.status_code == 200
        data = r.json()
        assert data["language"] == "en"
        assert data["theme"] == "green"
        assert data["permissions"]["web_search"] is False
        assert cfg.language == "en"


def test_update_provider_clears_caches(tmp_path, monkeypatch):
    _patch_runtime(tmp_path, monkeypatch)
    with TestClient(app) as client:
        r = client.put(
            "/api/settings",
            json={"provider": {"name": "custom", "base_url": "https://x/v1", "api_key": "k", "chat_model": "m"}},
        )
        assert r.status_code == 200
        assert getattr(app.state, "llm", "unset") is None
        assert getattr(app.state, "engine", "unset") is None


def test_invalid_provider_rejected(tmp_path, monkeypatch):
    _patch_runtime(tmp_path, monkeypatch)
    with TestClient(app) as client:
        r = client.put("/api/settings", json={"provider": {"name": "nope"}})
        assert r.status_code == 422


def test_provider_presets_api(tmp_path, monkeypatch):
    _patch_runtime(tmp_path, monkeypatch)
    with TestClient(app) as client:
        # 保存预设
        r = client.post(
            "/api/settings/presets",
            json={"name": "本地", "kind": "custom", "base_url": "http://localhost:11434/v1", "api_key": "k", "chat_model": "llama3"},
        )
        assert r.status_code == 200
        assert r.json()["has_key"] is True

        # 列表（Key 打码）
        presets = client.get("/api/settings/presets").json()
        assert "本地" in presets["presets"]
        assert presets["presets"]["本地"]["api_key"] == ""

        # 一键激活
        r = client.post("/api/settings/provider/activate", json={"name": "本地"})
        assert r.status_code == 200
        assert r.json()["provider"]["base_url"] == "http://localhost:11434/v1"
        assert r.json()["active_preset"] == "本地"

        # 删除 + 激活不存在
        assert client.delete("/api/settings/presets/本地").status_code == 200
        assert client.post("/api/settings/provider/activate", json={"name": "本地"}).status_code == 404


def test_tool_permission_gating(tmp_path, monkeypatch):
    from app.agent import tools as tools_mod

    cfg = _patch_runtime(tmp_path, monkeypatch)
    cfg.update({"permissions": {"web_search": False, "file_access": False, "knowledge_search": False}})
    registry = tools_mod.build_default_registry()

    assert "已禁用" in registry.execute("web_search", '{"query": "x"}')
    assert "已禁用" in registry.execute("knowledge_search", '{"query": "x"}')
    assert "已禁用" in registry.execute("file_list", "{}")

    # 开启后放行（联网用 mock 避免真实请求）
    monkeypatch.setattr(tools_mod, "_duckduckgo_search", lambda q, max_results=5: "fake result")
    cfg.update({"permissions": {"web_search": True}})
    assert "fake result" in registry.execute("web_search", '{"query": "x"}')
