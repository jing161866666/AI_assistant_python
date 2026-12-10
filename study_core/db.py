"""SQLite 数据层：learner.db 与科目记忆库的建表、连接与事件写入。

设计要点
--------
- 共享库 `learner.db` 里的通识记忆用 `course_code IS NULL` 标记；
- 每个科目一个独立库 `data/learners/<learner>-<code>.db`，跨科目不串库；
- 事件流（event_log）只追加，便于回放与迁移。
"""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

DEFAULT_DB = os.environ.get("DB_PATH", "./data/learner.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS subject (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL,
    code     TEXT,
    color    TEXT
);
CREATE TABLE IF NOT EXISTS schedule (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER,
    title      TEXT NOT NULL,
    start_at   TEXT NOT NULL,
    end_at     TEXT NOT NULL,
    kind       TEXT DEFAULT 'study',
    note       TEXT DEFAULT '',
    completed  INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS todo (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER,
    title      TEXT NOT NULL,
    due        TEXT,
    priority   INTEGER DEFAULT 2,
    done       INTEGER DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS event_log (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    kind    TEXT NOT NULL,
    payload TEXT NOT NULL,
    ts      TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_schedule_start ON schedule(start_at);
CREATE INDEX IF NOT EXISTS idx_todo_done ON todo(done);
"""


def connect(path: str | Path = DEFAULT_DB) -> sqlite3.Connection:
    """打开连接：自动建目录、开启外键与 WAL。"""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(p)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL")
    return con


def init(path: str | Path = DEFAULT_DB) -> None:
    with connect(path) as con:
        con.executescript(SCHEMA)


@contextmanager
def session(path: str | Path = DEFAULT_DB) -> Iterator[sqlite3.Connection]:
    con = connect(path)
    try:
        yield con
        con.commit()
    finally:
        con.close()


def log_event(con: sqlite3.Connection, kind: str, payload: dict[str, Any]) -> None:
    con.execute(
        "INSERT INTO event_log(kind, payload) VALUES(?, ?)",
        (kind, json.dumps(payload, ensure_ascii=False)),
    )


def learner_db(learner: str, code: str, root: str = "./data/learners") -> Path:
    """返回某学习者某科目的记忆库路径（不创建连接）。"""
    return Path(root) / f"{learner}-{code}.db"
