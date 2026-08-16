"""长期记忆：学生画像 + 课程列表（SQLite）。

阶段 2 建立基础档案；笔记、错题本、论文进度等表在对应阶段（3/4/5）扩展。
"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from app.store.db import get_connection


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class MemoryStore:
    def __init__(self, db_path: Path | str) -> None:
        self._db_path = db_path

    def _conn(self) -> sqlite3.Connection:
        return get_connection(self._db_path)

    # ── 学生画像 ──────────────────────────────────────────────

    def get_profile(self) -> dict | None:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM student_profile WHERE id = 1").fetchone()
        return dict(row) if row else None

    def upsert_profile(self, data: dict) -> dict:
        school = str(data.get("school", ""))
        major = str(data.get("major", ""))
        grade = str(data.get("grade", ""))
        now = _now()
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO student_profile (id, school, major, grade, created_at, updated_at)
                VALUES (1, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    school = excluded.school,
                    major = excluded.major,
                    grade = excluded.grade,
                    updated_at = excluded.updated_at
                """,
                (school, major, grade, now, now),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM student_profile WHERE id = 1").fetchone()
        return dict(row)

    # ── 课程列表 ──────────────────────────────────────────────

    def list_courses(self) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM courses ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]

    def add_course(self, name: str, term: str = "") -> dict:
        now = _now()
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO courses (name, term, status, created_at) VALUES (?, ?, 'active', ?)",
                (name, term, now),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM courses WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
        return dict(row)

    def delete_course(self, course_id: int) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM courses WHERE id = ?", (course_id,))
            conn.commit()
        return cur.rowcount > 0
