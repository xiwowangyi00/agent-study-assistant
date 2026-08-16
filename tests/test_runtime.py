"""运行时配置（设置功能）单元测试。"""
import json

from app.core.runtime import RuntimeConfig


def _cfg(tmp_path, data=None):
    path = tmp_path / "settings.json"
    if data is not None:
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return RuntimeConfig(path)


def test_defaults(tmp_path):
    cfg = _cfg(tmp_path)
    assert cfg.language == "zh"
    assert cfg.theme == "blue"
    assert cfg.permissions()["upload"] is True  # None → 默认开启
    assert cfg.permissions()["web_search"] is False  # None → 沿用 .env（默认关）


def test_load_and_save(tmp_path):
    cfg = _cfg(tmp_path)
    cfg.update({"language": "en", "theme": "green", "permissions": {"web_search": True}})
    reloaded = RuntimeConfig(tmp_path / "settings.json")
    assert reloaded.language == "en"
    assert reloaded.theme == "green"
    assert reloaded.permissions()["web_search"] is True


def test_provider_deepseek_uses_env_defaults(tmp_path):
    cfg = _cfg(tmp_path)
    provider = cfg.provider()
    assert provider["name"] == "deepseek"
    assert provider["base_url"] == "https://api.deepseek.com"


def test_provider_custom(tmp_path):
    cfg = _cfg(tmp_path)
    cfg.update({
        "provider": {
            "name": "custom",
            "base_url": "https://example.com/v1",
            "api_key": "sk-test",
            "chat_model": "gpt-4o-mini",
        }
    })
    provider = cfg.provider()
    assert provider["base_url"] == "https://example.com/v1"
    assert provider["api_key"] == "sk-test"
    assert provider["chat_model"] == "gpt-4o-mini"
    assert provider["reasoner_model"] == "gpt-4o-mini"  # 推理模型留空回退对话模型


def test_update_validates_invalid_values(tmp_path):
    cfg = _cfg(tmp_path)
    cfg.update({"language": "xx", "theme": "zz", "provider": {"name": "bad"}})
    assert cfg.language == "zh"
    assert cfg.theme == "blue"
    assert cfg.provider()["name"] == "deepseek"


def test_provider_presets(tmp_path):
    cfg = _cfg(tmp_path)
    cfg.save_preset({
        "name": "本地 Ollama", "kind": "custom",
        "base_url": "http://localhost:11434/v1", "api_key": "k1", "chat_model": "llama3",
    })
    assert "本地 Ollama" in cfg.presets()

    # 一键激活
    assert cfg.activate_preset("本地 Ollama") is True
    provider = cfg.provider()
    assert provider["base_url"] == "http://localhost:11434/v1"
    assert provider["chat_model"] == "llama3"
    assert cfg.active_preset == "本地 Ollama"

    # 覆盖保存
    cfg.save_preset({"name": "本地 Ollama", "kind": "custom", "base_url": "http://x/v1", "api_key": "k2", "chat_model": "m2"})
    assert len(cfg.presets()) == 1

    # 删除
    assert cfg.delete_preset("本地 Ollama") is True
    assert cfg.activate_preset("本地 Ollama") is False
    assert cfg.active_preset == ""
