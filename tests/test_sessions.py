"""会话存储单元测试。"""
import pytest

from app.store.sessions import SessionNotFoundError, SessionStore


def test_create_and_get():
    store = SessionStore()
    summary = store.create()
    assert summary["id"]
    assert summary["title"] == "新会话"
    assert summary["message_count"] == 0
    assert store.get(summary["id"]) is not None


def test_missing_session_raises():
    store = SessionStore()
    with pytest.raises(SessionNotFoundError):
        store.get_or_404("nope")


def test_append_and_title_from_first_user_message():
    store = SessionStore()
    sid = store.create()["id"]
    store.append_message(sid, "user", "帮我总结这份课件的内容，谢谢！")
    store.append_message(sid, "assistant", "好的。")
    session = store.get(sid)
    assert len(session["messages"]) == 2
    assert session["title"] == "帮我总结这份课件的内容，谢谢！"


def test_trim_history():
    store = SessionStore()
    sid = store.create()["id"]
    for i in range(10):
        store.append_message(sid, "user", f"u{i}")
        store.append_message(sid, "assistant", f"a{i}")
    msgs = store.messages_for_llm(sid, max_messages=4)
    assert len(msgs) == 4
    assert msgs[0] == {"role": "user", "content": "u8"}
    assert msgs[-1] == {"role": "assistant", "content": "a9"}


def test_list_and_delete():
    store = SessionStore()
    s1 = store.create()
    s2 = store.create()
    assert {s["id"] for s in store.list()} == {s1["id"], s2["id"]}
    assert store.delete(s1["id"]) is True
    assert store.delete(s1["id"]) is False


def test_archive_filter():
    store = SessionStore()
    s1 = store.create()
    s2 = store.create()
    store.set_archived(s1["id"], True)

    # 默认只返回未归档
    active = store.list()
    assert [s["id"] for s in active] == [s2["id"]]
    # 仅归档
    archived = store.list(archived=True)
    assert [s["id"] for s in archived] == [s1["id"]]
    # 全部
    assert len(store.list(archived=None)) == 2

    # 恢复
    store.set_archived(s1["id"], False)
    assert len(store.list()) == 2
