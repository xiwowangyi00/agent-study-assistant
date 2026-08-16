"""运行时配置（设置功能）：JSON 持久化，可覆盖 .env 默认值。

支持：模型服务商（DeepSeek / 自定义 OpenAI 兼容）、语言、主题、权限开关。
持久化于 data/settings.json；单进程本地应用，直接读写 JSON 即可。
"""
import json
from pathlib import Path

from app.config import settings

LANGUAGES = ("zh", "en")
THEMES = ("blue", "dark", "green", "purple", "orange", "auto")
PROVIDER_NAMES = ("deepseek", "custom")
PERMISSION_KEYS = ("web_search", "file_access", "knowledge_search", "upload")

_DEFAULT: dict = {
    "provider": {
        "name": "deepseek",   # deepseek | custom
        "base_url": "",       # 空 = 用 .env 默认
        "api_key": "",        # 空 = 用 .env 默认
        "chat_model": "",
        "reasoner_model": "",
    },
    "active_preset": "",      # 当前激活的服务商预设名（空 = 手动配置）
    "provider_presets": {},   # name -> {name, kind, base_url, api_key, chat_model, reasoner_model}
    "language": "zh",
    "theme": "blue",
    "permissions": {
        "web_search": None,        # None = 用 .env 默认
        "file_access": None,
        "knowledge_search": None,
        "upload": None,
    },
}


def _deep_copy(data: dict) -> dict:
    return json.loads(json.dumps(data))


def _merge(base: dict, override: dict | None) -> dict:
    out = dict(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


class RuntimeConfig:
    """运行时设置：load / update / save，并提供与 .env 合并后的有效值。"""

    def __init__(self, path: Path) -> None:
        self._path = Path(path)
        self._data = _deep_copy(_DEFAULT)
        self.load()

    def load(self) -> None:
        if not self._path.is_file():
            return
        try:
            stored = json.loads(self._path.read_text(encoding="utf-8"))
            self._data = _merge(_deep_copy(_DEFAULT), stored)
        except Exception:  # noqa: BLE001 —— 损坏的设置文件不致命
            self._data = _deep_copy(_DEFAULT)

    def save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(self._data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        tmp.replace(self._path)

    # ── 读取 ──────────────────────────────────────────

    def get(self) -> dict:
        """原始设置（深拷贝，API 用）。"""
        return _deep_copy(self._data)

    @property
    def language(self) -> str:
        lang = self._data.get("language", "zh")
        return lang if lang in LANGUAGES else "zh"

    @property
    def theme(self) -> str:
        theme = self._data.get("theme", "blue")
        return theme if theme in THEMES else "blue"

    @property
    def active_preset(self) -> str:
        return self._data.get("active_preset", "") or ""

    def presets(self) -> dict:
        """服务商预设（深拷贝）。"""
        return _deep_copy(self._data.get("provider_presets", {}))

    def permissions(self) -> dict:
        """有效权限（None 用 .env 默认）。"""
        perms = self._data.get("permissions", {})
        return {
            "web_search": settings.search_enabled if perms.get("web_search") is None else bool(perms.get("web_search")),
            "file_access": True if perms.get("file_access") is None else bool(perms.get("file_access")),
            "knowledge_search": True if perms.get("knowledge_search") is None else bool(perms.get("knowledge_search")),
            "upload": True if perms.get("upload") is None else bool(perms.get("upload")),
        }

    def provider(self) -> dict:
        """有效服务商配置（与 .env 合并）。"""
        p = self._data.get("provider", {})
        name = p.get("name", "deepseek")
        if name not in PROVIDER_NAMES:
            name = "deepseek"
        if name == "custom":
            chat_model = (p.get("chat_model") or "").strip() or settings.chat_model
            return {
                "name": "custom",
                "base_url": (p.get("base_url") or "").strip().rstrip("/"),
                "api_key": (p.get("api_key") or "").strip(),
                "chat_model": chat_model,
                "reasoner_model": (p.get("reasoner_model") or "").strip() or chat_model,
            }
        return {
            "name": "deepseek",
            "base_url": settings.deepseek_base_url,
            "api_key": (p.get("api_key") or "").strip() or settings.deepseek_api_key,
            "chat_model": (p.get("chat_model") or "").strip() or settings.chat_model,
            "reasoner_model": (p.get("reasoner_model") or "").strip() or settings.reasoner_model,
        }

    # ── 更新 ──────────────────────────────────────────

    def update(self, patch: dict) -> dict:
        """合并并校验更新，写盘后返回最新设置。"""
        self._data = _merge(self._data, patch)
        # 校验（非法值回退默认）
        lang = self._data.get("language")
        if lang not in LANGUAGES:
            self._data["language"] = "zh"
        theme = self._data.get("theme")
        if theme not in THEMES:
            self._data["theme"] = "blue"
        pname = self._data.get("provider", {}).get("name")
        if pname not in PROVIDER_NAMES:
            self._data["provider"]["name"] = "deepseek"
        for key in PERMISSION_KEYS:
            value = self._data.get("permissions", {}).get(key)
            if value is not None:
                self._data["permissions"][key] = bool(value)
        self.save()
        return self.get()

    # ── 服务商预设 ──────────────────────────────────────

    def save_preset(self, preset: dict) -> dict:
        """保存/覆盖预设（name 为主键）。"""
        name = str(preset.get("name", "")).strip()
        if not name:
            raise ValueError("预设名称不能为空")
        presets = self._data.setdefault("provider_presets", {})
        presets[name] = {
            "name": name,
            "kind": preset.get("kind", "custom") if preset.get("kind") in PROVIDER_NAMES else "custom",
            "base_url": str(preset.get("base_url", "")).strip(),
            "api_key": str(preset.get("api_key", "")).strip(),
            "chat_model": str(preset.get("chat_model", "")).strip(),
            "reasoner_model": str(preset.get("reasoner_model", "")).strip(),
        }
        self.save()
        return _deep_copy(presets[name])

    def delete_preset(self, name: str) -> bool:
        presets = self._data.get("provider_presets", {})
        if name not in presets:
            return False
        del presets[name]
        if self._data.get("active_preset") == name:
            self._data["active_preset"] = ""
        self.save()
        return True

    def activate_preset(self, name: str) -> bool:
        """一键切换：把预设应用到当前 provider。"""
        presets = self._data.get("provider_presets", {})
        preset = presets.get(name)
        if not preset:
            return False
        self._data["provider"] = {
            "name": preset["kind"],
            "base_url": preset.get("base_url", ""),
            "api_key": preset.get("api_key", ""),
            "chat_model": preset.get("chat_model", ""),
            "reasoner_model": preset.get("reasoner_model", ""),
        }
        self._data["active_preset"] = name
        self.save()
        return True


_runtime: RuntimeConfig | None = None


def get_runtime() -> RuntimeConfig:
    """模块级惰性单例（API、工具、依赖共享）。"""
    global _runtime
    if _runtime is None:
        _runtime = RuntimeConfig(Path(settings.data_path) / "settings.json")
    return _runtime


def provider_settings(provider: dict):
    """把有效服务商配置包装成 LLMClient 可读的设置对象（鸭子类型）。"""
    return type(
        "_ProviderSettings",
        (),
        {
            "deepseek_api_key": provider["api_key"],
            "deepseek_base_url": provider["base_url"],
            "chat_model": provider["chat_model"],
            "reasoner_model": provider["reasoner_model"],
            "temperature": settings.temperature,
            "max_tokens": settings.max_tokens,
            "request_timeout": settings.request_timeout,
            "llm_max_retries": settings.llm_max_retries,
        },
    )()
