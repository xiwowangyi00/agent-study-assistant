"""SQLite 持久化：连接管理与建表（阶段 2 起）。"""
import sqlite3
from pathlib import Path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS student_profile (
    id         INTEGER PRIMARY KEY CHECK (id = 1),
    school     TEXT NOT NULL DEFAULT '',
    major      TEXT NOT NULL DEFAULT '',
    grade      TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS courses (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    term       TEXT NOT NULL DEFAULT '',
    status     TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS documents (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'ready',
    char_count   INTEGER NOT NULL DEFAULT 0,
    category     TEXT NOT NULL DEFAULT 'course',
    content_hash TEXT NOT NULL DEFAULT '',
    created_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chunks (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id  INTEGER NOT NULL,
    idx     INTEGER NOT NULL,
    text    TEXT NOT NULL,
    section TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS wrong_questions (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    subject          TEXT NOT NULL DEFAULT '',
    question         TEXT NOT NULL,
    answer           TEXT NOT NULL DEFAULT '',
    analysis         TEXT NOT NULL DEFAULT '',
    knowledge_points TEXT NOT NULL DEFAULT '',
    source           TEXT NOT NULL DEFAULT '',
    session_id       TEXT NOT NULL DEFAULT '',
    reviewed         INTEGER NOT NULL DEFAULT 0,
    created_at       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS thesis_projects (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT NOT NULL,
    direction  TEXT NOT NULL DEFAULT '',
    stage      TEXT NOT NULL DEFAULT '选题',
    deadline   TEXT NOT NULL DEFAULT '',
    outline    TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def get_connection(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path) -> None:
    """建库建表（幂等），并对旧库做轻量迁移。"""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = get_connection(db_path)
    try:
        conn.executescript(_SCHEMA)
        # 旧库迁移（CREATE IF NOT EXISTS 不会加列）
        doc_cols = {row["name"] for row in conn.execute("PRAGMA table_info(documents)").fetchall()}
        if "category" not in doc_cols:
            conn.execute(
                "ALTER TABLE documents ADD COLUMN category TEXT NOT NULL DEFAULT 'course'"
            )
        if "content_hash" not in doc_cols:
            conn.execute(
                "ALTER TABLE documents ADD COLUMN content_hash TEXT NOT NULL DEFAULT ''"
            )
        chunk_cols = {row["name"] for row in conn.execute("PRAGMA table_info(chunks)").fetchall()}
        if "section" not in chunk_cols:
            conn.execute("ALTER TABLE chunks ADD COLUMN section TEXT NOT NULL DEFAULT ''")
        conn.commit()
    finally:
        conn.close()
