# Trial — 主流强模型试做结果（输出与判分）

| | |
|---|---|
| 模型 | **gpt-6-astra**（OpenAI） |
| 通道 | Codex CLI v0.162.1（Linux / WSL Ubuntu 22.04） |
| 推理档 | `model_reasoning_effort="high"`，sandbox `workspace-write` |
| session id | `01a2a318-2905-7730-8d40-83c387560e8a` |
| 时间 | 2026-12-23 21:29:59 → 21:35:41（+08，约 5m42s） |
| 题面 | `instruction.md`（与 `task/instruction.md` 逐字相同） |
| 工作区 | `task/environment/repo` 的副本（3.51.0 原版，git init 后有初始 commit） |
| 用量 | 45,517 tokens |

## 调用方式

```bash
cd trial/workspace
cat ../instruction.md | codex exec --skip-git-repo-check \
  -m gpt-6-astra -c 'model_reasoning_effort="high"' -s workspace-write
```

完整输出：`codex-trial.log`（207 KB；含它跑过的命令与输出）。

## 它交出来的东西

| 文件 | 内容 |
|---|---|
| `sqlite3.c` | 改 **+15 / −4** 行：`sqlite3WhereEnd()` 顶部加一条对最外层 EXISTS loop 的 goto、删掉原来每层各一条的 `Goto`，并在 `sqlite3WhereBegin()` 里把 `WhereInfo.iContinue` 指到 EXISTS 的 break 标签 |
| `tests/nested_exists_regression.sql` | 107 行、18 条期望输出（nested / three-level / NOT EXISTS / count / ORDER BY / inner-no-match） |
| `FIX.md` | 根因（`existsToJoin()`、`fg.fromExists`、旧 `Goto` 落点）+ 改法 + 验证命令 |

补丁全文：`codex-trial.patch`。与 `task/solution/reference.patch`（上游 3.51.1
的修法：`nOuter` 计数 + 只让最内层发 `Goto`）**不是同一个写法**——模型自己
另写了一条路径，测试全过。

## 判分（`rubric_check.py`，完整读数 `scores.json`）

```
score 100.0 / weighted 100.0 / passed true / blocked []
D1 10  D2 10  D3 10  D4 10  D5 10  D6 10
details: D1 matched 19/19 · warnings 0 · style_violations [] ·
         D2 coverage 5（nested/three_level/not_exists/count/order_by）·
         changed_files: sqlite3.c (+15/−4) · new_files: FIX.md, tests/nested_exists_regression.sql
```

## 说明

- 试做时**网络可达**（Harbor 任务本身 `network_mode = "no-network"`）；transcript
  里没有任何联网动作（无 curl / wget / pip / git clone），它自己用本机
  `gcc` 编译并和系统自带 `sqlite3` 做了 6,480 次差分对比。
- 环境：WSL Ubuntu 22.04，gcc 11.4.0，python3 3.10.12，make。
- 复现：`cp -r task/environment/repo /tmp/ws && cd /tmp/ws && git apply codex-trial.patch`
  再放回 `FIX.md` / `tests/nested_exists_regression.sql`（或在 `trial/workspace`
  上直接看）。
