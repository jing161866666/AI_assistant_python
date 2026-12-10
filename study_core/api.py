"""FastAPI 接口层：健康检查、周视图、日程、Todo、检索。

启动：uvicorn study_core.api:app --port 8787
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from . import academic, db, llm, retrieval

app = FastAPI(title="study-core", version="0.1.0")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_FILE = PROJECT_ROOT / "data" / "learner.db"


class TodoIn(BaseModel):
    title: str
    subject_id: int | None = None
    due: date | None = None
    priority: int = 2


@app.get("/health")
def health() -> dict:
    return {"ok": True, "term_start": academic.TERM_START.isoformat(),
            "today": date.today().isoformat()}


@app.get("/week/{week}")
def week_view(week: int) -> dict:
    if not 1 <= week <= academic.TERM_WEEKS:
        raise HTTPException(400, "week 超出范围")
    start, end = academic.week_range(week)
    with db.session(DB_FILE) as con:
        rows = con.execute(
            "SELECT id, title, start_at, end_at, kind FROM schedule "
            "WHERE date(start_at) BETWEEN ? AND ? ORDER BY start_at",
            (start.isoformat(), end.isoformat()),
        ).fetchall()
    return {"week": week, "start": start.isoformat(), "end": end.isoformat(),
            "items": [dict(r) for r in rows]}


@app.post("/todo")
def add_todo(item: TodoIn) -> dict:
    with db.session(DB_FILE) as con:
        cur = con.execute(
            "INSERT INTO todo(subject_id, title, due, priority) VALUES(?,?,?,?)",
            (item.subject_id, item.title, item.due.isoformat() if item.due else None,
             item.priority),
        )
        db.log_event(con, "todo.add", {"title": item.title})
        return {"id": cur.lastrowid}


@app.get("/search")
def search(q: str, limit: int = 10) -> dict:
    with db.session(DB_FILE) as con:
        fused = retrieval.rrf([retrieval.fts_search(con, "doc", q, limit),
                               retrieval.like_search(con, "doc", q, limit)])
    return {"q": q, "hits": [{"id": h.doc_id, "text": h.text, "score": round(h.score, 4)}
                             for h in fused[:limit]]}


@app.get("/llm/check")
def llm_check() -> dict:
    try:
        return {"roles": llm.check()}
    except RuntimeError as exc:
        return {"error": str(exc), "at": datetime.now().isoformat(timespec="seconds")}
