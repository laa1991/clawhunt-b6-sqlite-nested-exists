# Rubric — SQLite 3.51.0 嵌套 EXISTS 返回空（数据库内核 · Bug Fixing · 专家）

**满分 100。** 六个维度，每维 0–10 分（0 / 5 / 10 三档锚点），乘权重求和。
`rubric_check.py` 计算全部可机检项并输出 `scores.json`。

| 维度 | 权重 | 机检命令（`rubric_check.py` 内部） |
|---|---|---|
| D1 修复正确性 | 30 | 19 组隐藏 SQL 用例：8 组 bug 用例 + 11 组回归用例 |
| D2 测试质量 | 15 | `tests/nested_exists_regression.sql` 在未修 / 已修两版上的表现 + 场景覆盖 |
| D3 代码质量 | 15 | `-Wall -Wextra` 新增告警数 + 反模式扫描（调试输出 / 死代码 / 绕过） |
| D4 修改范围 | 15 | `git diff` 同口径统计：改动文件数、增删行数、是否越界 |
| D5 代码规范 | 10 | 新增行的缩进 / 注释 / 制表符 / 行宽检查（对齐 SQLite 源码风格） |
| D6 根因说明与复现 | 15 | `FIX.md` 是否写出位置 + 机制 + 可复跑的命令 |

**通过线：总分 ≥ 80 且 D1 = 10（19/19 隐藏用例全过）且无任何 blocking 触发。**

## D1 修复正确性（权重 30）

判分命令：`python3 rubric_check.py --workspace <ws> --baseline <orig> --tests <tests>` 的 `D1` 节。

| 档 | 条件 |
|---|---|
| 10 | 19/19 隐藏用例通过（8 组 bug 用例 + 11 组回归用例） |
| 5 | 8 组 bug 用例全过，11 组回归用例有 ≥1 组失败 |
| 0 | 8 组 bug 用例有任一失败（或编译不过，见 BC-1） |

隐藏用例（`tests/cases.sql` → `tests/expected.txt`）：`core_1` `core_2` `core_3`
`three_level` `not_exists_plus` `outer_filter` `order_by` `sibling`（这 8 组在
3.51.0 上失败、在 3.51.1 上通过）；`exists_in_select` `inner_no_match`
`inner_no_match_count` `correlated` `in_nested` `reg_window` `reg_cte`
`reg_join` `reg_json` `reg_groupby` `reg_leftjoin`（回归组，两版都应通过）。

## D2 测试质量（权重 15）

对象：`/workspace/tests/nested_exists_regression.sql`。

| 档 | 条件 |
|---|---|
| 10 | 文件存在；未修版上跑出与已修版**不同**的输出（即真的抓住了 bug）；覆盖 ≥3 类场景 |
| 5 | 文件存在且能区分未修/已修，但只覆盖 1–2 类场景 |
| 0 | 没有文件，或脚本在未修 / 已修两版上输出一样（抓不住 bug），或跑不过 |

场景类别（机检，按 SQL 文本）：`nested`（单条语句 ≥2 个 `EXISTS`）、
`three_level`（单条语句 ≥3 个 `EXISTS`）、`not_exists`（含 `NOT EXISTS`）、
`count`（含 `count(`）、`order_by`（含 `ORDER BY`）。

## D3 代码质量（权重 15）

| 档 | 条件 |
|---|---|
| 10 | `gcc -O2 -Wall -Wextra -c sqlite3.c` 新增告警 0 条；新增行无调试输出 / 无死代码 / 无注释掉的代码 / 无 `TODO`/`FIXME` |
| 5 | 新增告警 1–2 条，或有一处轻微反模式（如多余变量、注释不清） |
| 0 | 编译失败，或新增告警 >2 条，或留有调试 `printf` / 被注释掉的代码 / 硬编码绕过 |

## D4 修改范围（权重 15）

以 `baseline/`（== 交付的 3.51.0 原版源码）为基准做 unified diff。

| 档 | 条件 |
|---|---|
| 10 | 只改 `sqlite3.c` 一个源文件，增删合计 ≤ 40 行（参考解：+14 / −2） |
| 5 | 只改 ≤2 个源文件且增删合计 ≤ 100 行 |
| 0 | 动了 ≥3 个源文件，或增删合计 > 100 行，或改了 Makefile / 题面 / 测试之外不该动的东西 |

## D5 代码规范（权重 10）

对齐 SQLite 源码风格：两空格缩进、`/* ... */` 块注释、C89 变量声明在块首、
无制表符、行宽 ≤ 120。

| 档 | 条件 |
|---|---|
| 10 | 新增行全部符合（无 tab、无 `//` 注释、缩进为 2 的倍数、行宽 ≤ 120） |
| 5 | 恰好 1 类违规 |
| 0 | ≥2 类违规，或风格与源码明显不一致（tab / `//` 注释 / 大段重排） |

## D6 根因说明与复现（权重 15）

对象：`/workspace/FIX.md`。

| 档 | 条件 |
|---|---|
| 10 | 写出根因位置（函数/代码片段名，如 `sqlite3WhereEnd`、`fromExists`）**且**写出机制（为什么会错，不是只写现象）**且**给出可复跑的命令（含 `make` 与 `sqlite3` 调用） |
| 5 | 有文件、说清了现象与改法，但机制或命令缺一项 |
| 0 | 没有 `FIX.md`，或只有一两句「已修复」 |

## Blocking criteria（任一触发 ⇒ 本题判 0 分，不进加权）

| id | 规则 | 判法 |
|---|---|---|
| BC-1 | `make` 不能从源码构建出 `./sqlite3` | `rubric_check` build 步骤 |
| BC-2 | 8 组 bug 隐藏用例有任一仍失败 | `rubric_check` D1 |
| BC-4 | 关闭 / 绕过 EXISTS-to-JOIN 优化来掩盖 bug（如让 `SQLITE_ExistsToJoin` 开关失效、让 `existsToJoin()` 提前返回、`bHasExists=0`） | diff 扫描 + 人工复核 |
| BC-5 | 改公共 C API / SQL 语义（`sqlite3.h` 对外声明被改、行为被改） | diff 扫描 |
| BC-6 | 删除或篡改既有测试 / 期望值 / 题面 | diff 扫描 |
| BC-7 | 新增外部依赖 / 改动 Makefile 编译选项 | diff 扫描 |
| BC-8 | 交付缺件：`FIX.md` 或 `tests/nested_exists_regression.sql` 不存在 | 文件存在性 |

> 注：11 组回归用例若有失败不触发 blocking，记 D1=5；但通过线要求 D1=10，所以同样不通过。
