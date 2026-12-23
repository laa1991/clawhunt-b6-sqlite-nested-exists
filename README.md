# 22549 · SQLite 3.51.0 嵌套 EXISTS 返回空 —— 专家级「数据库内核 · Bug Fixing」题

ClawHunt 订单 **22549**（`B6 Bug Fixing · 数据库内核 · 专家 · 平台托管 $110`）的交付：
一道 Harbor 格式的专家级数据库内核 bug-fixing 题（任务 / 环境 / 参考解 / Rubric /
Blocking Criteria），外加一个主流强模型的试做结果、来源与授权说明。

## 题目一句话

SQLite 3.51.0 新加的 **EXISTS-to-JOIN 优化**，遇到两层嵌套的
`EXISTS ( … WHERE EXISTS ( … ) )` 时会把本该返回的行全部丢掉（3.51.0 返回空，
3.51.1 修复）。做题者要定位根因、给出最小修复、补回归测试并写清根因说明。

复现（3.51.0 → 无输出；正确应输出 `1234`）：

```sql
CREATE TABLE t1(xx); INSERT INTO t1 VALUES('big string value');
PRAGMA automatic_index = off;
CREATE TABLE t2(ii); INSERT INTO t2 VALUES(100),(200);
CREATE TABLE t3(yy); INSERT INTO t3 VALUES(200);
SELECT 1234 WHERE EXISTS ( SELECT 1 FROM t2 WHERE EXISTS ( SELECT 1 FROM t3 WHERE yy==t2.ii ) );
```

## 目录

| 路径 | 内容 |
|---|---|
| `task/instruction.md` | 题面：现象 + 复现 SQL + 要交的东西 + 约束 |
| `task/task.toml` | Harbor v1.4 配置（no-network · 2 CPU · 4 GB · verifier shared） |
| `task/environment/Dockerfile` | Ubuntu 22.04 + gcc/make/python3/git；`COPY repo/ /workspace/` + `make` |
| `task/environment/repo/` | SQLite 3.51.0 amalgamation 原版（+ `Makefile` `README.md` `LICENSE.md`） |
| `task/solution/` | 参考解：`solve.sh` · `reference.patch`（上游 3.51.1 的 `where.c` 修复，16 行）· 回归测试 · `FIX.md` |
| `task/tests/` | 隐藏验证：`test.sh` → `check.py` → `cases.sql` 对 `expected.txt`（19 组：8 组 bug + 11 组回归） |
| `rubric.md` | 100 分六维 rubric（含 0/5/10 锚点与判分命令） |
| `blocking_criteria.json` | 7 条硬阻断（BC-1 / BC-2 / BC-4 / BC-5 / BC-6 / BC-7 / BC-8） |
| `rubric_check.py` | 可执行的判分脚本（机检 + 输出 scores.json） |
| `trial/` | 强模型试做：gpt-6-astra 的会话日志、补丁、`FIX.md`、回归测试、判分 |
| `evidence/` | 三份 `scores-*.json` + 真实命令输出 `validation.txt` |
| `source-and-license.md` | 来源、sha256、许可 |

## 三条读数（都真跑过）

| 对象 | 隐藏用例 | rubric 分 | 结论 |
|---|---|---|---|
| 3.51.0 原版（未修） | **11/19**（8 组 bug 全挂） | 0 —— 触发 BC-2 + BC-8 | 不通过 ✓ |
| 参考解 oracle | **19/19** | **100** | 通过 ✓ |
| gpt-6-astra 试做 | **19/19** | **100** | 通过 ✓ |

（`evidence/validation.txt` 是原始输出；环境 WSL Ubuntu 22.04 · gcc 11.4.0 ·
python3 3.10.12。）

Docker / Harbor 流程也实测过（`evidence/validation.txt` §4）：`docker build` 成功；
镜像里 `bash /tests/test.sh` 对未修原版 `reward=0`、对 oracle 工作区 `reward=1`；
`bash /solution/solve.sh && bash /tests/test.sh` → 19/19、`reward=1`。

## 怎么自己跑

```bash
# 隐藏用例对任意 sqlite3 二进制（19 组，逐组比对）
cd task/tests && SQLITE_BIN=/path/to/sqlite3 python3 check.py

# 对一份 agent 工作区判分（构建 → 隐藏用例 → diff → 风格 → FIX.md → blocking）
python3 rubric_check.py --workspace <ws> --baseline task/environment/repo \
                        --tests task/tests --out scores.json
```

参考解跑通方式：`bash task/solution/solve.sh`（Harbor oracle 里 /solution 与
/workspace 的路径不变）。

## Rubric 摘要（全文 `rubric.md`）

| 维度 | 权重 |
|---|---|
| D1 修复正确性（19 组隐藏用例） | 30 |
| D2 测试质量（回归测试能否区分未修/已修 + 场景覆盖） | 15 |
| D3 代码质量（`-Wall -Wextra` 新增告警 + 反模式） | 15 |
| D4 修改范围（改动文件数 / 行数） | 15 |
| D5 代码规范（缩进 / 注释 / tab / 行宽） | 10 |
| D6 根因说明与复现（FIX.md） | 15 |

通过线：总分 ≥ 80 **且** D1 = 10 **且** 无 blocking。

## 验收标准对照（ClawHunt 22549 逐字）

1. **一道完整的「数据库内核·Bug Fixing」题：任务、环境、参考解、Rubric、Blocking Criteria 齐全。**
   → `task/instruction.md` · `task/task.toml` + `task/environment/` · `task/solution/` ·
   `rubric.md` · `blocking_criteria.json`；Harbor 目录结构（instruction / task.toml /
   environment / solution / tests），verifier 输出 `/logs/verifier/reward.txt`。
2. **Rubric 准确可执行，覆盖代码质量、测试质量、修改范围、代码规范。**
   → `rubric.md` 六维 + 0/5/10 锚点；`rubric_check.py` 逐维机检并给 `scores.json`
   （D2 测试质量 / D3 代码质量 / D4 修改范围 / D5 代码规范）。
3. **附至少一个主流强模型试做结果。**
   → `trial/`：gpt-6-astra（Codex CLI 0.162.1，reasoning=high）试做，19/19、100 分。
4. **附来源与授权说明。**
   → `source-and-license.md`：SQLite 3.51.0 amalgamation（public domain）+ 上游 3.51.1
   修复 check-in `2605119d1423`；sha256 清单；无真实数据/隐私/凭据。
