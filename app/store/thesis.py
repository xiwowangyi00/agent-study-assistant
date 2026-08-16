"""论文项目档案（阶段 5）：SQLite 持久化——题目/方向/阶段/截止/大纲。"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from app.config import settings
from app.store.db import get_connection

STAGES = ("选题", "文献综述", "开题", "写作", "修改定稿", "答辩")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ThesisProjectStore:
    """论文项目进度档案：按题目去重的轻量 upsert。"""

    def __init__(self, db_path: Path | str) -> None:
        self._db_path = db_path

    def _conn(self) -> sqlite3.Connection:
        return get_connection(self._db_path)

    def list(self) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM thesis_projects ORDER BY id DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def get(self, project_id: int) -> dict | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM thesis_projects WHERE id = ?", (project_id,)
            ).fetchone()
        return dict(row) if row else None

    def save(
        self,
        title: str,
        direction: str = "",
        stage: str = "选题",
        deadline: str = "",
        outline: str = "",
    ) -> dict:
        """按题目 upsert：标题相同则更新字段，否则新建。返回记录。"""
        now = _now()
        stage = stage if stage in STAGES else ("选题" if not stage else stage)
        with self._conn() as conn:
            row = conn.execute(
                "SELECT id FROM thesis_projects WHERE title = ?", (title,)
            ).fetchone()
            if row:
                conn.execute(
                    """
                    UPDATE thesis_projects
                    SET direction = ?, stage = ?, deadline = ?, outline = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (direction, stage, deadline, outline, now, row["id"]),
                )
                project_id = row["id"]
            else:
                cur = conn.execute(
                    """
                    INSERT INTO thesis_projects
                        (title, direction, stage, deadline, outline, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (title, direction, stage, deadline, outline, now, now),
                )
                project_id = cur.lastrowid
            conn.commit()
            record = conn.execute(
                "SELECT * FROM thesis_projects WHERE id = ?", (project_id,)
            ).fetchone()
        return dict(record)

    def delete(self, project_id: int) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM thesis_projects WHERE id = ?", (project_id,))
            conn.commit()
        return cur.rowcount > 0


_thesis_store: ThesisProjectStore | None = None


def get_thesis_projects() -> ThesisProjectStore:
    """模块级惰性单例：API 与 Agent 工具共享同一实例。"""
    global _thesis_store
    if _thesis_store is None:
        _thesis_store = ThesisProjectStore(settings.db_path)
    return _thesis_store
