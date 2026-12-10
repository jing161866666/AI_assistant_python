"""检索：FTS5 → LIKE 兜底 → 向量 → RRF 融合 → 跨库合并。"""

from __future__ import annotations

import math
import sqlite3
from dataclasses import dataclass

RRF_K = 60


@dataclass
class Hit:
    doc_id: int
    text: str
    score: float = 0.0
    source: str = ""


def fts_search(con: sqlite3.Connection, table: str, query: str, limit: int = 20) -> list[Hit]:
    try:
        rows = con.execute(
            f"SELECT rowid, snippet({table}, 0, '<b>', '</b>', '…', 12) AS s, bm25({table}) AS r "
            f"FROM {table} WHERE {table} MATCH ? ORDER BY r LIMIT ?",
            (query, limit),
        ).fetchall()
    except sqlite3.OperationalError:
        return []
    return [Hit(r["rowid"], r["s"], -float(r["r"]), "fts") for r in rows]


def like_search(con: sqlite3.Connection, table: str, query: str, limit: int = 20) -> list[Hit]:
    rows = con.execute(
        f"SELECT rowid, substr(body, 1, 160) AS s FROM {table} "
        f"WHERE body LIKE ? LIMIT ?",
        (f"%{query}%", limit),
    ).fetchall()
    return [Hit(r["rowid"], r["s"], 0.0, "like") for r in rows]


def rrf(lists: list[list[Hit]], k: int = RRF_K) -> list[Hit]:
    """Reciprocal Rank Fusion：多路结果按排名倒数加权合并。"""
    scores: dict[int, float] = {}
    seen: dict[int, Hit] = {}
    for hits in lists:
        for rank, hit in enumerate(hits, start=1):
            scores[hit.doc_id] = scores.get(hit.doc_id, 0.0) + 1.0 / (k + rank)
            seen.setdefault(hit.doc_id, hit)
    merged = [seen[i] for i in sorted(scores, key=scores.get, reverse=True)]
    for hit in merged:
        hit.score = scores[hit.doc_id]
    return merged


def cosine(a: list[float], b: list[float]) -> float:
    num = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return num / (na * nb)


def vector_search(query_vec: list[float], docs: list[tuple[int, str, list[float]]],
                  limit: int = 20) -> list[Hit]:
    scored = [(cosine(query_vec, vec), doc_id, text) for doc_id, text, vec in docs]
    scored.sort(reverse=True)
    return [Hit(doc_id, text, s, "vector") for s, doc_id, text in scored[:limit]]
