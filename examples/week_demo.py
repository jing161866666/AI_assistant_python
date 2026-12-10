"""第 3 周（国庆 + 调休）示例：打印本周教学日与空闲时段。"""

from datetime import date, datetime, time

from study_core import academic, schedule


def main() -> None:
    start, end = academic.week_range(3)
    print(f"第 3 周：{start} ~ {end}")
    for offset in range(7):
        d = date.fromordinal(start.toordinal() + offset)
        print(f"  {d} 教学日={academic.is_teaching_day(d)} 第{academic.teaching_day(d)}教学日")

    busy = [
        schedule.Interval(datetime(2026, 9, 21, 8, 0), datetime(2026, 9, 21, 9, 40)),
        schedule.Interval(datetime(2026, 9, 21, 14, 0), datetime(2026, 9, 21, 15, 40)),
    ]
    slots = schedule.free_slots(date(2026, 9, 21), busy)
    print("空闲：", [(s.start.strftime("%H:%M"), s.end.strftime("%H:%M")) for s in slots])


if __name__ == "__main__":
    main()
