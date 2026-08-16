"""错题本存储单元测试。"""
from app.store.db import init_db
from app.store.notebook import WrongQuestionStore, normalize_points


def _store(tmp_path):
    db = tmp_path / "nb.db"
    init_db(db)
    return WrongQuestionStore(db)


def test_normalize_points():
    assert normalize_points("极限, 洛必达法则、夹逼定理；连续") == ["极限", "洛必达法则", "夹逼定理", "连续"]
    assert normalize_points(["高等数学", "极限"]) == ["高等数学", "极限"]
    assert normalize_points(None) == []
    assert normalize_points("   ") == []


def test_add_and_get(tmp_path):
    store = _store(tmp_path)
    record = store.add(
        "lim x->0 sinx/x = ?",
        subject="高等数学",
        answer="1",
        knowledge_points=["极限"],
    )
    assert record["id"] > 0
    assert record["knowledge_points"] == ["极限"]
    assert record["reviewed"] is False
    assert store.get(record["id"])["question"].startswith("lim")


def test_list_filters(tmp_path):
    store = _store(tmp_path)
    store.add("题目A", subject="高等数学", knowledge_points=["极限"])
    store.add("题目B", subject="概率论", knowledge_points=["分布函数"])
    store.add("题目C", subject="高等数学", knowledge_points=["极限", "连续"])
    assert len(store.list()) == 3
    assert len(store.list(subject="高等数学")) == 2
    assert len(store.list(knowledge_point="极限")) == 2
    assert len(store.list(knowledge_point="不存在")) == 0


def test_stats_aggregation(tmp_path):
    store = _store(tmp_path)
    a = store.add("A", knowledge_points=["极限"])
    store.add("B", knowledge_points=["极限"])
    store.add("C", knowledge_points=["分布函数"])
    store.set_reviewed(a["id"], True)
    stats = store.stats()
    assert stats[0]["knowledge_point"] == "极限"
    assert stats[0]["count"] == 2
    assert stats[0]["unreviewed"] == 1


def test_practice_prioritizes_unreviewed(tmp_path):
    store = _store(tmp_path)
    ids = []
    for i in range(6):
        ids.append(store.add(f"题{i}", knowledge_points=["极限"])["id"])
    store.set_reviewed(ids[0], True)
    store.set_reviewed(ids[1], True)
    practice = store.practice(count=3)
    assert len(practice) == 3
    assert all(not r["reviewed"] for r in practice)


def test_delete_and_review(tmp_path):
    store = _store(tmp_path)
    record = store.add("题目")
    assert store.set_reviewed(record["id"], True) is True
    assert store.get(record["id"])["reviewed"] is True
    assert store.delete(record["id"]) is True
    assert store.delete(record["id"]) is False
    assert store.set_reviewed(record["id"], True) is False
