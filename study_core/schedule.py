"""日程展开与冲突检测（纯函数层）。

- 重复日程：按 weekly / daily 展开到日期列表；
- 跨午夜拆分：22:00-01:00 切成两段，便于按天统计；
- 空闲时段：给定忙区间，返回可用的连续空档；
- 冲突检测：半开区间 [start, end) 重叠判定。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from .models import ScheduleItem


@dataclass(frozen=True)
class Interval:
    start: datetime
    end: datetime

    def overlaps(self, other: "Interval") -> bool:
        return self.start < other.end and other.start < self.end


def split_midnight(item: ScheduleItem) -> list[ScheduleItem]:
    """把跨午夜日程拆成两段，返回列表（不跨午夜时原样返回）。"""
    if item.start.date() == item.end.date():
        return [item]
    midnight = datetime.combine(item.start.date() + timedelta(days=1), time.min)
    first = ScheduleItem(**{**item.__dict__, "end": midnight})
    second = ScheduleItem(**{**item.__dict__, "start": midnight})
    return [first, second]


def expand_weekly(start: date, end: date, weekday: int) -> list[date]:
    """展开每周固定星期几的日期。weekday: 1=周一 ... 7=周日。"""
    if not 1 <= weekday <= 7:
        raise ValueError("weekday 必须在 1..7")
    d = start
    while d.weekday() != weekday - 1:
        d += timedelta(days=1)
    out: list[date] = []
    while d <= end:
        out.append(d)
        d += timedelta(days=7)
    return out


def conflicts(items: list[ScheduleItem]) -> list[tuple[ScheduleItem, ScheduleItem]]:
    """两两检测重叠，O(n^2)，n 很小（<= 200）。"""
    result: list[tuple[ScheduleItem, ScheduleItem]] = []
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            if Interval(a.start, a.end).overlaps(Interval(b.start, b.end)):
                result.append((a, b))
    return result


def free_slots(day: date, busy: list[Interval],
               day_start: time = time(8, 0), day_end: time = time(23, 0)) -> list[Interval]:
    """返回一天内可用的空档（>= 30 分钟）。"""
    cursor = datetime.combine(day, day_start)
    limit = datetime.combine(day, day_end)
    busy = sorted(busy, key=lambda x: x.start)
    out: list[Interval] = []
    for slot in busy:
        if slot.start > cursor:
            gap = Interval(cursor, min(slot.start, limit))
            if gap.end - gap.start >= timedelta(minutes=30):
                out.append(gap)
        cursor = max(cursor, slot.end)
        if cursor >= limit:
            break
    if limit > cursor and limit - cursor >= timedelta(minutes=30):
        out.append(Interval(cursor, limit))
    return out
