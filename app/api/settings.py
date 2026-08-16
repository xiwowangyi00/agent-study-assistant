"""设置 API（阶段 7：模型服务商 / 语言 / 权限 / 外观）。"""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.core.runtime import LANGUAGES, PROVIDER_NAMES, THEMES, get_runtime

router = APIRouter(prefix="/settings", tags=["settings"])

PROVIDERS = [
    {
        "id": "deepseek",
        "name": "DeepSeek（官方 API）",
        "default_base_url": "https://api.deepseek.com",
        "builtin": True,
    },
    {
        "id": "custom",
        "name": "自定义（OpenAI 兼容）",
        "default_base_url": "",
        "builtin": False,
    },
]


def _current_settings() -> dict:
    runtime = get_runtime()
    provider = runtime.provider()
    return {
        "language": runtime.language,
        "theme": runtime.theme,
        "active_preset": runtime.active_preset,
        "permissions": runtime.permissions(),
        "provider": {
            "name": provider["name"],
            "base_url": provider["base_url"],
            "has_key": bool(provider["api_key"]),
            "chat_model": provider["chat_model"],
            "reasoner_model": provider["reasoner_model"],
        },
    }


@router.get("/providers")
def list_providers():
    """可用的模型服务商预设。"""
    return PROVIDERS


@router.get("")
def get_settings():
    """当前设置（API Key 只返回是否存在，不返回明文）。"""
    return _current_settings()


class ProviderIn(BaseModel):
    name: str = Field(default="deepseek", description="deepseek / custom")
    base_url: str = Field(default="", max_length=500)
    api_key: str = Field(default="", max_length=500, description="留空表示沿用 .env / 已有配置")
    chat_model: str = Field(default="", max_length=200)
    reasoner_model: str = Field(default="", max_length=200)


class PermissionsIn(BaseModel):
    web_search: bool | None = None
    file_access: bool | None = None
    knowledge_search: bool | None = None
    upload: bool | None = None


class SettingsIn(BaseModel):
    provider: ProviderIn | None = None
    language: str | None = None
    theme: str | None = None
    permissions: PermissionsIn | None = None


@router.put("")
def update_settings(body: SettingsIn, request: Request):
    """更新设置；provider 变更后重建 LLM 与引擎（下次请求生效）。"""
    patch: dict = {}
    if body.provider is not None:
        if body.provider.name not in PROVIDER_NAMES:
            raise HTTPException(status_code=422, detail="未知服务商")
        patch["provider"] = body.provider.model_dump()
        patch["active_preset"] = ""  # 手动改配置 → 取消预设标记
    if body.language is not None:
        if body.language not in LANGUAGES:
            raise HTTPException(status_code=422, detail="未知语言")
        patch["language"] = body.language
    if body.theme is not None:
        if body.theme not in THEMES:
            raise HTTPException(status_code=422, detail="未知主题")
        patch["theme"] = body.theme
    if body.permissions is not None:
        patch["permissions"] = body.permissions.model_dump(exclude_none=True)

    get_runtime().update(patch)

    # provider / 权限变化后，清掉缓存的 LLM 与引擎，使其按新配置重建
    request.app.state.llm = None
    request.app.state.engine = None

    return _current_settings()


# ── 服务商预设 ──────────────────────────────────────────

class PresetIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=50, description="预设名称")
    kind: str = Field(default="custom", description="deepseek / custom")
    base_url: str = Field(default="", max_length=500)
    api_key: str = Field(default="", max_length=500)
    chat_model: str = Field(default="", max_length=200)
    reasoner_model: str = Field(default="", max_length=200)


def _masked_presets() -> dict:
    presets = get_runtime().presets()
    return {
        name: {**p, "has_key": bool(p.get("api_key")), "api_key": ""}
        for name, p in presets.items()
    }


@router.get("/presets")
def list_presets():
    """服务商预设列表（API Key 打码）。"""
    return {"presets": _masked_presets(), "active": get_runtime().active_preset}


@router.post("/presets")
def save_preset(body: PresetIn):
    """保存 / 覆盖一个服务商预设。"""
    if body.kind not in PROVIDER_NAMES:
        raise HTTPException(status_code=422, detail="未知服务商类型")
    saved = get_runtime().save_preset(body.model_dump())
    return {**saved, "has_key": bool(saved["api_key"]), "api_key": ""}


@router.delete("/presets/{name}")
def delete_preset(name: str):
    """删除服务商预设。"""
    if not get_runtime().delete_preset(name):
        raise HTTPException(status_code=404, detail="预设不存在")
    return {"deleted": name}


class ActivateIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=50, description="预设名称")


@router.post("/provider/activate")
def activate_provider(body: ActivateIn, request: Request):
    """一键切换服务商预设，并重建 LLM 客户端。"""
    if not get_runtime().activate_preset(body.name):
        raise HTTPException(status_code=404, detail="预设不存在")
    request.app.state.llm = None
    request.app.state.engine = None
    return _current_settings()
