"""错题本（阶段 4：作业与考试）：SQLite 持久化 + 考点聚合 + 重练组卷。"""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from app.config import settings
from app.store.db import get_connection

_POINT_SPLIT_RE = None  # 占位：避免在模块顶层引入 re（下方惰性导入）


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_points(points) -> list[str]:
    """把知识点参数规整为去重字符串列表（支持 str 或 list，分隔符 ,，、;）。"""
    if points is None:
        return []
    import re

    if isinstance(points, str):
        parts = re.split(r"[,，、;；]+", points)
    else:
        parts = [str(p) for p in points]
    seen: list[str] = []
    for p in parts:
        p = p.strip()
        if p and p not in seen:
            seen.append(p)
    return seen


class WrongQuestionStore:
    """错题本：题目、答案、解析、考点（可多个）、学科、复习状态。"""

    def __init__(self, db_path: Path | str) -> None:
        self._db_path = db_path

    def _conn(self) -> sqlite3.Connection:
        return get_connection(self._db_path)

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict:
        record = dict(row)
        try:
            record["knowledge_points"] = json.loads(record["knowledge_points"] or "[]")
        except json.JSONDecodeError:
            record["knowledge_points"] = []
        record["reviewed"] = bool(record["reviewed"])
        return record

    # ── 增删改查 ──────────────────────────────────────────

    def add(
        self,
        question: str,
        subject: str = "",
        answer: str = "",
        analysis: str = "",
        knowledge_points=None,
        source: str = "",
        session_id: str = "",
    ) -> dict:
        """新增错题，返回记录（knowledge_points 已规整）。"""
        points = normalize_points(knowledge_points)
        now = _now()
        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO wrong_questions
                    (subject, question, answer, analysis, knowledge_points,
                     source, session_id, reviewed, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (
                    subject,
                    question,
                    answer,
                    analysis,
                    json.dumps(points, ensure_ascii=False),
                    source,
                    session_id,
                    now,
                ),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM wrong_questions WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
        return self._row_to_dict(row)

    def get(self, qid: int) -> dict | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM wrong_questions WHERE id = ?", (qid,)
            ).fetchone()
        return self._row_to_dict(row) if row else None

    def list(
        self,
        subject: str | None = None,
        knowledge_point: str | None = None,
        reviewed: bool | None = None,
    ) -> list[dict]:
        sql = "SELECT * FROM wrong_questions WHERE 1=1"
        params: list = []
        if subject:
            sql += " AND subject = ?"
            params.append(subject)
        if reviewed is not None:
            sql += " AND reviewed = ?"
            params.append(1 if reviewed else 0)
        sql += " ORDER BY id DESC"
        with self._conn() as conn:
            rows = conn.execute(sql, params).fetchall()
        records = [self._row_to_dict(r) for r in rows]
        if knowledge_point:
            records = [
                r for r in records if knowledge_point in r["knowledge_points"]
            ]
        return records

    def delete(self, qid: int) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM wrong_questions WHERE id = ?", (qid,))
            conn.commit()
        return cur.rowcount > 0

    def set_reviewed(self, qid: int, reviewed: bool) -> bool:
        """标记已掌握 / 未掌握。"""
        with self._conn() as conn:
            cur = conn.execute(
                "UPDATE wrong_questions SET reviewed = ? WHERE id = ?",
                (1 if reviewed else 0, qid),
            )
            conn.commit()
        return cur.rowcount > 0

    # ── 考点聚合 ──────────────────────────────────────────

    def stats(self) -> list[dict]:
        """按考点聚合：[{knowledge_point, count, unreviewed}]，按数量降序。"""
        records = self.list()
        agg: dict[str, dict] = {}
        for r in records:
            for p in r["knowledge_points"]:
                item = agg.setdefault(p, {"knowledge_point": p, "count": 0, "unreviewed": 0})
                item["count"] += 1
                if not r["reviewed"]:
                    item["unreviewed"] += 1
        return sorted(agg.values(), key=lambda x: (-x["count"], -x["unreviewed"]))

    # ── 重练组卷 ──────────────────────────────────────────

    def practice(
        self,
        count: int = 3,
        subject: str | None = None,
        knowledge_point: str | None = None,
    ) -> list[dict]:
        """组卷：可选学科/考点过滤；未掌握优先，其余随机。"""
        records = self.list(subject=subject, knowledge_point=knowledge_point)
        if not records:
            return []
        import random

        random.shuffle(records)
        records.sort(key=lambda r: (r["reviewed"], random.random()))
        return records[: max(1, count)]


_notebook: WrongQuestionStore | None = None


def get_notebook() -> WrongQuestionStore:
    """模块级惰性单例：API 与 Agent 工具共享同一实例。"""
    global _notebook
    if _notebook is None:
        _notebook = WrongQuestionStore(settings.db_path)
    return _notebook
