"""会话存储。

阶段 1：进程内内存实现（重启即失）；阶段 2 换成 SQLite 持久化。
对外接口保持不变，便于平滑替换。
"""
import uuid
from datetime import datetime, timezone


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class SessionNotFoundError(KeyError):
    pass


class SessionStore:
    """内存版会话存储：会话 id、消息列表、历史裁剪。"""

    def __init__(self) -> None:
        self._sessions: dict[str, dict] = {}

    def create(self, title: str = "新会话") -> dict:
        sid = uuid.uuid4().hex
        now = _now_iso()
        session = {
            "id": sid,
            "title": title,
            "module": None,  # 阶段 2（模块路由）起使用
            "pinned": False,
            "archived": False,
            "created_at": now,
            "updated_at": now,
            "messages": [],
        }
        self._sessions[sid] = session
        return self.summary(session)

    def get(self, session_id: str) -> dict | None:
        return self._sessions.get(session_id)

    def get_or_404(self, session_id: str) -> dict:
        session = self.get(session_id)
        if session is None:
            raise SessionNotFoundError(session_id)
        return session

    def list(self, archived: bool | None = False) -> list[dict]:
        """会话列表；archived=None 全部 / True 仅归档 / False（默认）仅未归档。"""
        items = [
            s for s in self._sessions.values()
            if archived is None or s.get("archived", False) == archived
        ]
        # 最近活跃在前；稳定排序保证置顶组内仍按活跃序
        items.sort(key=lambda s: s["updated_at"], reverse=True)
        items.sort(key=lambda s: not s.get("pinned", False))
        return [self.summary(s) for s in items]

    def delete(self, session_id: str) -> bool:
        return self._sessions.pop(session_id, None) is not None

    def rename(self, session_id: str, title: str) -> None:
        session = self.get_or_404(session_id)
        session["title"] = (title or "").strip() or "新会话"
        session["updated_at"] = _now_iso()

    def set_pinned(self, session_id: str, pinned: bool) -> None:
        session = self.get_or_404(session_id)
        session["pinned"] = bool(pinned)
        session["updated_at"] = _now_iso()

    def set_archived(self, session_id: str, archived: bool) -> None:
        session = self.get_or_404(session_id)
        session["archived"] = bool(archived)
        session["updated_at"] = _now_iso()

    def clear_messages(self, session_id: str) -> None:
        """清空会话消息（保留会话，从头开始）。"""
        session = self.get_or_404(session_id)
        session["messages"] = []
        session["updated_at"] = _now_iso()

    def append_message(self, session_id: str, role: str, content: str) -> dict:
        session = self.get_or_404(session_id)
        message = {
            "id": uuid.uuid4().hex,
            "role": role,
            "content": content,
            "created_at": _now_iso(),
        }
        session["messages"].append(message)
        session["updated_at"] = message["created_at"]
        # 用首条用户消息作为会话标题
        if role == "user" and session["title"] == "新会话":
            session["title"] = content.strip().replace("\n", " ")[:24] or "新会话"
        return message

    def set_module(self, session_id: str, module: str | None) -> None:
        """设置/更新会话当前模块（阶段 2 模块路由）。"""
        session = self.get_or_404(session_id)
        session["module"] = module
        session["updated_at"] = _now_iso()

    def messages_for_llm(self, session_id: str, max_messages: int | None = None) -> list[dict]:
        """返回用于 LLM 的消息列表（system 由路由拼接），超出则只保留最近 max_messages 条。"""
        session = self.get_or_404(session_id)
        messages = session["messages"]
        if max_messages and len(messages) > max_messages:
            messages = messages[-max_messages:]
        return [{"role": m["role"], "content": m["content"]} for m in messages]

    @staticmethod
    def summary(session: dict) -> dict:
        return {
            "id": session["id"],
            "title": session["title"],
            "module": session["module"],
            "pinned": session.get("pinned", False),
            "archived": session.get("archived", False),
            "created_at": session["created_at"],
            "updated_at": session["updated_at"],
            "message_count": len(session["messages"]),
        }
