"""API 依赖：从 app.state 惰性获取单例（测试可用 dependency_overrides 替换）。"""
from fastapi import Depends, Request

from app.agent.engine import AgentEngine
from app.llm.client import LLMClient
from app.rag.kb import KnowledgeBase
from app.store.memory import MemoryStore
from app.store.sessions import SessionStore


def get_llm(request: Request) -> LLMClient:
    llm = getattr(request.app.state, "llm", None)
    if llm is None:
        from app.core.runtime import get_runtime, provider_settings

        provider = get_runtime().provider()
        llm = LLMClient(s=provider_settings(provider))
        request.app.state.llm = llm
    return llm


def get_sessions(request: Request) -> SessionStore:
    store = getattr(request.app.state, "sessions", None)
    if store is None:
        store = SessionStore()
        request.app.state.sessions = store
    return store


def get_memory(request: Request) -> MemoryStore:
    memory = getattr(request.app.state, "memory", None)
    if memory is None:
        from app.config import settings

        memory = MemoryStore(settings.db_path)
        request.app.state.memory = memory
    return memory


def get_kb(request: Request) -> KnowledgeBase:
    """知识库惰性单例：与 app.rag.kb.get_kb 共享同一实例（路由与工具一致）。"""
    kb = getattr(request.app.state, "kb", None)
    if kb is None:
        from app.rag.kb import get_kb as _module_kb

        kb = _module_kb()
        request.app.state.kb = kb
    return kb


def get_notebook(request: Request):
    """错题本惰性单例：与 app.store.notebook.get_notebook 共享同一实例（路由与工具一致）。"""
    nb = getattr(request.app.state, "notebook", None)
    if nb is None:
        from app.store.notebook import get_notebook as _module_notebook

        nb = _module_notebook()
        request.app.state.notebook = nb
    return nb


def get_thesis_projects(request: Request):
    """论文项目档案惰性单例：与 app.store.thesis.get_thesis_projects 共享同一实例。"""
    store = getattr(request.app.state, "thesis_projects", None)
    if store is None:
        from app.store.thesis import get_thesis_projects as _module_store

        store = _module_store()
        request.app.state.thesis_projects = store
    return store


def get_engine(
    request: Request,
    llm: LLMClient = Depends(get_llm),
    store: SessionStore = Depends(get_sessions),
) -> AgentEngine:
    """Agent 引擎（惰性缓存；llm 走依赖注入，便于测试覆盖）。"""
    engine = getattr(request.app.state, "engine", None)
    if engine is None:
        engine = AgentEngine(llm=llm, store=store)
        request.app.state.engine = engine
    return engine
