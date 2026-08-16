"""长期记忆（SQLite）单元测试。"""
from app.store.db import init_db
from app.store.memory import MemoryStore


def test_profile_upsert_and_get(tmp_path):
    db = tmp_path / "test.db"
    init_db(db)
    memory = MemoryStore(db)

    assert memory.get_profile() is None

    profile = memory.upsert_profile({"school": "X大学", "major": "计算机科学", "grade": "大二"})
    assert profile["major"] == "计算机科学"
    assert profile["school"] == "X大学"

    updated = memory.upsert_profile({"school": "X大学", "major": "软件工程", "grade": ""})
    assert updated["major"] == "软件工程"
    assert memory.get_profile()["grade"] == ""


def test_courses_crud(tmp_path):
    db = tmp_path / "test.db"
    init_db(db)
    memory = MemoryStore(db)

    assert memory.list_courses() == []

    course = memory.add_course("数据结构", "2026秋")
    assert course["name"] == "数据结构"
    assert course["term"] == "2026秋"
    assert course["status"] == "active"

    assert len(memory.list_courses()) == 1

    assert memory.delete_course(course["id"]) is True
    assert memory.list_courses() == []
    assert memory.delete_course(course["id"]) is False
