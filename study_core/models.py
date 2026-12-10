"""通用的数据模型：科目、课程、日程、Todo。

全部使用 dataclass，保持纯数据、无 IO，方便在校历/排期等纯函数层之间传递。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time


@dataclass(frozen=True)
class Subject:
    """科目。code 为空表示通识（不绑具体课程）。"""

    id: int
    name: str
    code: str | None = None
    color: str | None = None


@dataclass(frozen=True)
class CourseSlot:
    """一门课在周历上的固定节次。"""

    subject_id: int
    weekday: int          # 1=周一 ... 7=周日
    start: time
    end: time
    location: str = ""
    weeks: tuple[int, ...] = ()


@dataclass
class ScheduleItem:
    """日程项：既可能是课程，也可能是自习、社团等。"""

    id: int | None
    subject_id: int | None
    title: str
    start: datetime
    end: datetime
    kind: str = "study"   # study | class | club | exam | other
    note: str = ""
    completed: bool = False
    tags: list[str] = field(default_factory=list)


@dataclass
class Todo:
    id: int | None
    subject_id: int | None
    title: str
    due: date | None = None
    priority: int = 2
    done: bool = False
    created_at: datetime | None = None


@dataclass(frozen=True)
class ChapterProgress:
    """某科目某章节的掌握进度。"""

    subject_id: int
    chapter: str
    learned: bool = False
    score: float = 0.0
    updated_at: datetime | None = None
