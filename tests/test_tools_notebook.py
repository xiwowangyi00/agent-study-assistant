"""错题本工具测试（monkeypatch 临时知识库，不联网）。"""
import pytest

from app.agent import tools as tools_mod
from app.store.db import init_db
from app.store.notebook import WrongQuestionStore


@pytest.fixture
def tmp_notebook(tmp_path, monkeypatch):
    db = tmp_path / "nb.db"
    init_db(db)
    store = WrongQuestionStore(db)
    monkeypatch.setattr("app.store.notebook.get_notebook", lambda: store)
    return store


def test_wrong_question_add_tool(tmp_notebook):
    registry = tools_mod.build_default_registry()
    result = registry.execute(
        "wrong_question_add",
        '{"question": "sinx/x 的极限", "subject": "高等数学", "answer": "1", "knowledge_points": ["极限"]}',
    )
    assert "已记录错题 #1" in result
    assert tmp_notebook.list()[0]["knowledge_points"] == ["极限"]


def test_wrong_question_add_missing_question(tmp_notebook):
    registry = tools_mod.build_default_registry()
    result = registry.execute("wrong_question_add", "{}")
    assert "错误" in result


def test_wrong_question_search_tool(tmp_notebook):
    tmp_notebook.add("lim sinx/x", subject="高等数学", answer="1", knowledge_points=["极限"])
    registry = tools_mod.build_default_registry()

    out = registry.execute("wrong_question_search", '{"keyword": "sinx"}')
    assert "lim sinx/x" in out

    out2 = registry.execute("wrong_question_search", '{"knowledge_point": "极限"}')
    assert "lim sinx/x" in out2

    out3 = registry.execute("wrong_question_search", '{"keyword": "不存在"}')
    assert "没有匹配" in out3
