"""技能（模块工作流）加载：app/skills/*.md，带缓存。"""
from functools import lru_cache
from pathlib import Path

_SKILLS_DIR = Path(__file__).resolve().parent.parent / "skills"

_MODULE_SKILLS = {"course", "homework", "thesis"}


@lru_cache(maxsize=None)
def load_skill(name: str) -> str | None:
    path = _SKILLS_DIR / f"{name}.md"
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8")


def module_skill(module: str) -> str | None:
    return load_skill(module) if module in _MODULE_SKILLS else None
