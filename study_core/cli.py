"""命令行入口：study-core <command>。"""

from __future__ import annotations

import argparse
import sys
from datetime import date

from . import academic, db, llm


def cmd_week(args: argparse.Namespace) -> int:
    d = date.fromisoformat(args.date) if args.date else date.today()
    print(f"日期 {d} | 教学周 {academic.week_of(d)} | teaching_day {academic.teaching_day(d)}")
    return 0


def cmd_init(_: argparse.Namespace) -> int:
    db.init()
    print(f"已初始化 {db.DEFAULT_DB}")
    return 0


def cmd_check(_: argparse.Namespace) -> int:
    for role, status in llm.check().items():
        print(f"{role:8s} {status}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="study-core")
    sub = parser.add_subparsers(dest="command", required=True)

    p_week = sub.add_parser("week", help="查看某天属于第几教学周")
    p_week.add_argument("--date", help="YYYY-MM-DD，默认今天")
    p_week.set_defaults(func=cmd_week)

    sub.add_parser("init", help="初始化 learner.db").set_defaults(func=cmd_init)
    sub.add_parser("check", help="模型连通性自检").set_defaults(func=cmd_check)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
