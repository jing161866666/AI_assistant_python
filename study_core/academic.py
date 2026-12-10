"""校历常量与 teaching_day 计算（纯函数层，不碰 IO）。"""

from __future__ import annotations

from datetime import date, timedelta

# 2026-2027 学年第一学期：第 1 教学周周一
TERM_START = date(2026, 9, 7)
TERM_WEEKS = 18

# 节假日（停课，不占教学日）
HOLIDAYS: set[date] = {
    date(2026, 10, 1), date(2026, 10, 2), date(2026, 10, 3),
    date(2026, 10, 4), date(2026, 10, 5), date(2026, 10, 6), date(2026, 10, 7),
}

# 调休（周末上课日）
MAKEUP_DAYS: set[date] = {date(2026, 9, 26), date(2026, 10, 10)}


def is_teaching_day(d: date) -> bool:
    """工作日且非节假日；调休日也算教学日。"""
    if d in HOLIDAYS:
        return False
    if d in MAKEUP_DAYS:
        return True
    return d.weekday() < 5


def teaching_day(d: date) -> int:
    """从学期开始累计的第几个教学日（1 起），非教学日返回 0。"""
    if d < TERM_START or not is_teaching_day(d):
        return 0
    count = 0
    cur = TERM_START
    while cur <= d:
        if is_teaching_day(cur):
            count += 1
        cur += timedelta(days=1)
    return count


def week_of(d: date) -> int:
    """教学周（1 起）；早于学期开始返回 0。"""
    if d < TERM_START:
        return 0
    return (d - TERM_START).days // 7 + 1


def week_range(week: int) -> tuple[date, date]:
    start = TERM_START + timedelta(days=7 * (week - 1))
    return start, start + timedelta(days=6)
