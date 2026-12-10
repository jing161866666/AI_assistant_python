"""排期规则：投入占比分配、当天任务、规则版排期、模型方案硬约束校验。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from .models import Subject, Todo
from .schedule import Interval, free_slots

# 各科目默认投入占比（可按库内配置覆盖）
DEFAULT_WEIGHTS: dict[str, float] = {
    "高等数学": 0.30,
    "大学物理": 0.25,
    "程序设计": 0.25,
    "英语": 0.20,
}


@dataclass
class PlanBlock:
    subject: str
    start: datetime
    end: datetime
    reason: str = ""


def normalize(weights: dict[str, float]) -> dict[str, float]:
    total = sum(weights.values()) or 1.0
    return {k: v / total for k, v in weights.items()}


def allocate(minutes: int, weights: dict[str, float]) -> dict[str, int]:
    """按占比把总时长切成整数分钟，余数补给占比最大者。"""
    w = normalize(weights)
    result = {k: int(minutes * v // 5 * 5) for k, v in w.items()}
    rest = minutes - sum(result.values())
    if rest > 0 and result:
        top = max(result, key=result.get)
        result[top] += rest
    return result


def due_today(todos: list[Todo], today: date) -> list[Todo]:
    return [t for t in todos if not t.done and t.due == today]


def overdue(todos: list[Todo], today: date) -> list[Todo]:
    return [t for t in todos if not t.done and t.due and t.due < today]


def rule_plan(day: date, subjects: list[Subject], todos: list[Todo],
              busy: list[Interval], weights: dict[str, float] | None = None) -> list[PlanBlock]:
    """规则版排期：先放已到期任务，再按占比分配空档。"""
    slots = free_slots(day, busy)
    if not slots:
        return []
    budget = sum(int((s.end - s.start).total_seconds() // 60) for s in slots)
    share = allocate(budget, weights or DEFAULT_WEIGHTS)
    blocks: list[PlanBlock] = []
    for subject in subjects:
        minutes = share.get(subject.name, 0)
        if minutes <= 0:
            continue
        cursor = slots[0].start
        end = min(cursor + timedelta(minutes=minutes), slots[0].end)
        blocks.append(PlanBlock(subject.name, cursor, end, "按占比分配"))
    return blocks


def validate_model_plan(blocks: list[dict], busy: list[Interval],
                        limit_minutes: int = 240) -> list[str]:
    """校验模型给出的方案：不撞已有日程、单日不超上限、时间不倒挂。"""
    problems: list[str] = []
    total = 0
    for b in blocks:
        try:
            start = datetime.fromisoformat(b["start"])
            end = datetime.fromisoformat(b["end"])
        except Exception:
            problems.append(f"时间格式错误: {b}")
            continue
        if end <= start:
            problems.append(f"时间倒挂: {b}")
        interval = Interval(start, end)
        if any(interval.overlaps(x) for x in busy):
            problems.append(f"与已有日程冲突: {b}")
        total += int((end - start).total_seconds() // 60)
    if total > limit_minutes:
        problems.append(f"单日总时长 {total} 分钟超过 {limit_minutes} 上限")
    return problems
