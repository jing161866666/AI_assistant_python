# study_core — Python 版核心逻辑

这是「AI 学习伙伴」核心逻辑的 Python 移植。**TS 版仍是主实现**。

三个阶段依次是：确定性算法 → SQLite 数据/记忆层 → 检索、模型调用与 HTTP 接口。

## 范围

### 第一阶段：确定性核心（纯函数，不碰 IO）

| 模块 | 内容 |
| --- | --- |
| `academic.py` | 校历常量、逐日 teaching_day、调休/停课展开 |
| `schedule.py` | 重复日程展开、跨午夜拆分、空闲时段、冲突检测、手动日程校验 |
| `planning.py` | 投入占比分配、当天任务、规则版排期、模型方案硬约束校验 |
| `progress.py` | 已学章节集合/上限、越界项分类（纯函数层） |

### 第二阶段：SQLite 数据层与记忆层

| 模块 | 内容 |
| --- | --- |
| `db.py` | learner.db 表结构、科目记忆库创建、连接与事件写入 |
| `repo_term.py` | 学期 / 校历事件 / teaching_day / 节次的幂等导入与读回 |
| `repo_schedule.py` | 日程 CRUD、例外、偏好、容量、周视图 |
| `repo_todo.py` | Todo 增删改查、完成勾选、排期提示行 |
| `repo_subject.py` | 科目注册、AI 辅助勾选 |
| `repo_habit.py` | 习惯事件追加、`habit_evidence`、幂等重算、用户自述 |
| `repo_mistake.py` | 错题与重做记录 |

### 第三阶段：检索、模型调用与接口

| 模块 | 内容 |
| --- | --- |
| `retrieval.py` | FTS5 检索、LIKE 子串兜底、向量检索、RRF 融合与重排、跨库合并 |
| `llm.py` | 模型角色配置、OpenAI 兼容调用、embedding、JSON 解析、环境自检 |
| `migrate.py` | 共享 learner.db → 科目记忆库的迁移 |
| `api.py` | FastAPI：健康检查、周视图、日程、Todo、科目、进度、检索 |

**库的落点**

- 通识记忆（`course_code IS NULL`）、日程、科目、Todo、错题、事件流都在 `learner.db`
- 每科的习惯与章节进度在 `data/learners/<learner>-<code>.db`，跨科目不串库

## 配置

把 `.env` 放在项目根目录，模型 Key 分 LLM / FAST / EMBED 三组：

```bash
cp .env.example .env    # 没有 .env.example 时按 .env 的键名自行填写
```

## 用法

```bash
python -m unittest discover -s tests -t . -v
python examples/week_demo.py
python -m study_core.cli --help
uvicorn study_core.api:app --port 8787
```

## 目录

```
study_core/   核心逻辑（纯函数 + 数据层 + API）
examples/     可运行示例
tests/        unittest 用例
data/         运行时数据（已忽略）
```
