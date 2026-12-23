# 22549 交付 · SQLite 3.51.0 嵌套 EXISTS 返回空 — 专家级「数据库内核 · Bug Fixing」题（Harbor）

仓库：https://github.com/laa1991/clawhunt-b6-sqlite-nested-exists
commit：3b33d41c108779095100f9bb6964c0b637870c2f（main）

## 一句话

SQLite 3.51.0 新加的 EXISTS-to-JOIN 优化在「两层嵌套 EXISTS」上把答案丢掉（3.51.0 返回空 / 3.51.1 返回 1234）。交付 = Harbor 格式任务包（任务 / 环境 / 参考解 / 隐藏验证）+ 100 分可执行 Rubric + 7 条 Blocking Criteria + gpt-6-astra 试做（19/19，100 分）+ 来源授权。

## 一、逐条对照验收标准（4 条）

### 1) 一道完整的「数据库内核·Bug Fixing」题：任务、环境、参考解、Rubric、Blocking Criteria 齐全

- 任务（题面）：`task/instruction.md` —— 现象 + 复现 SQL + 交付要求（改 sqlite3.c、写 tests/nested_exists_regression.sql、写 FIX.md）+ 约束
- 环境：`task/environment/Dockerfile`（Ubuntu 22.04 + gcc/make/python3/git；`COPY repo/ /workspace/`；`make`）；`task/environment/repo/` 是 SQLite 3.51.0 amalgamation 原版（sqlite3.c / sqlite3.h / sqlite3ext.h / shell.c / Makefile / README.md / LICENSE.md）
- 配置：`task/task.toml`（Harbor v1.4；network_mode=no-network；cpus 2 / memory 4096 / storage 8192；verifier shared，timeout 600）
- 参考解：`task/solution/solve.sh` + `task/solution/reference.patch`（上游 3.51.1 的 sqlite3WhereEnd() 修复，+14/−2 行，check-in 2605119d1423）+ `task/solution/nested_exists_regression.sql` + `task/solution/FIX.md`
- 验证：`task/tests/test.sh` → `task/tests/check.py` → `task/tests/cases.sql` 对 `task/tests/expected.txt`：19 组（8 组 bug 用例 + 11 组回归用例），reward 写 /logs/verifier/reward.txt
- Rubric：`rubric.md`（100 分 6 维）；Blocking：`blocking_criteria.json`（7 条 BC-1/2/4/5/6/7/8，触发 → 总分 0）

### 2) Rubric 准确可执行，覆盖代码质量、测试质量、修改范围、代码规范

`rubric.md` 六维（权重）：D1 修复正确性 30 · D2 测试质量 15 · D3 代码质量 15 · D4 修改范围 15 · D5 代码规范 10 · D6 根因说明与复现 15；每维 0/5/10 锚点 + 判分命令；通过线：总分 ≥80 且 D1=10 且无 blocking。

`rubric_check.py` 可执行（输出 scores.json）：

    python3 rubric_check.py --workspace <ws> --baseline task/environment/repo --tests task/tests --out scores.json

- D2 测试质量：tests/nested_exists_regression.sql 在未修 / 已修两版上的输出是否不同 + 场景覆盖（nested / three_level / not_exists / count / order_by）
- D3 代码质量：gcc -O2 -Wall -Wextra -c sqlite3.c 新增告警数 + 反模式扫描（调试输出 / TODO / 死代码）
- D4 修改范围：diff 文件数 + 增删行数（10: 1 个源文件 ≤40 行；5: ≤2 文件 ≤100 行；否则 0）
- D5 代码规范：新增行 tab / // 注释 / 奇数缩进 / 行宽 >120 四类违规计数
- D1 正确性：19 组隐藏用例逐组比对；D6：FIX.md 是否给出位置 + 机制 + 命令

### 3) 附至少一个主流强模型试做结果

`trial/`：模型 **gpt-6-astra**（Codex CLI 0.162.1，reasoning_effort=high，sandbox workspace-write），2026-12-23 21:29:59 → 21:35:41 (+08)，45,517 tokens；提示词 = `task/instruction.md` 原文。

- 输出：`trial/codex-trial.log`（207 KB）· 补丁 `trial/codex-trial.patch`（sqlite3.c +15/−4）· `trial/FIX.md` · `trial/nested_exists_regression.sql`（107 行、18 条期望）· 判分 `trial/scores.json`
- 判分：rubric_check → **score 100 / passed**；D1 19/19；D2 覆盖 5 类；D3 warnings 0；D5 0 违规；D6 全项
- 它的修法与参考解不同（改 sqlite3WhereBegin 的 iContinue + sqlite3WhereEnd 顶部一条 goto），测试全过

### 4) 附来源与授权说明

`source-and-license.md`：SQLite 3.51.0 amalgamation（public domain，来源 https://www.sqlite.org/2025/sqlite-amalgamation-3510000.zip ，sha256 清单在文档里，SQLITE_SOURCE_ID 2025-11-04 19:38:17 fb2c931a…）；参考解 = 上游 3.51.1 修复（check-in 2605119d1423，public domain）；隐藏用例改编自上游 test/existsexpr.test §9；无真实生产数据、无凭据、无隐私；授权覆盖 AI 训练与评测及改写加工。

## 二、真实命令与原始输出（环境 WSL Ubuntu 22.04 · gcc 11.4.0 · GNU Make 4.3 · Python 3.10.12）

原文同时存在 `evidence/validation.txt`；三份判分 JSON 在 `evidence/scores-{baseline,oracle,trial}.json`。

```
## environment
2026-12-23 21:39:04 CST
Linux ANN 6.18.58.1-microsoft-standard-WSL2 ... x86_64 GNU/Linux
gcc (Ubuntu 11.4.0-1ubuntu1~22.04.5) 11.4.0
GNU Make 4.3
Python 3.10.12

## 1) unpatched 3.51.0 · check.py (hidden cases)
groups: 11/19 matched
  FAIL core_1: expected ['1234'] got []
  FAIL core_2: expected ['big string value'] got []
  FAIL core_3: expected ['1'] got ['0']
  FAIL three_level: expected ['1234'] got []
  FAIL not_exists_plus: expected ['1234'] got []
  FAIL outer_filter: expected ['big string value'] got []
  FAIL order_by: expected ['1234'] got []
  FAIL sibling: expected ['1234'] got []
exit=1

## 2) official 3.51.1 (fixed) · check.py (hidden cases)
groups: 19/19 matched
exit=0

## 3) rubric_check.py scores
scores-baseline.json score= 0.0 weighted= 32.5 passed= False blocked= ['BC-2: bug_not_fixed', 'BC-8: missing_deliverables: FIX.md,tests/nested_exists_regression.sql'] dims= {'D1': 0, 'D4': 5, 'D2': 0, 'D3': 10, 'D5': 10, 'D6': 0}
scores-oracle.json score= 100.0 weighted= 100.0 passed= True blocked= [] dims= {'D1': 10, 'D4': 10, 'D2': 10, 'D3': 10, 'D5': 10, 'D6': 10}
scores-trial.json score= 100.0 weighted= 100.0 passed= True blocked= [] dims= {'D1': 10, 'D4': 10, 'D2': 10, 'D3': 10, 'D5': 10, 'D6': 10}
```

复跑参考解（oracle）= 把 `task/solution/reference.patch` 打进 `task/environment/repo` 的副本、放入 `nested_exists_regression.sql` 与 `FIX.md` 后跑 `rubric_check.py`，得 `evidence/scores-oracle.json`。

## 三、文件清单（每个都在仓库里）

- `task/instruction.md` · `task/task.toml`
- `task/environment/Dockerfile` · `task/environment/repo/{sqlite3.c,sqlite3.h,sqlite3ext.h,shell.c,Makefile,README.md,LICENSE.md}`
- `task/solution/{solve.sh,reference.patch,nested_exists_regression.sql,FIX.md}`
- `task/tests/{test.sh,check.py,cases.sql,expected.txt}`
- `rubric.md` · `blocking_criteria.json` · `rubric_check.py`
- `trial/{README.md,instruction.md,codex-trial.log,codex-trial.patch,FIX.md,nested_exists_regression.sql,scores.json}`
- `evidence/{validation.txt,scores-baseline.json,scores-oracle.json,scores-trial.json}`
- `source-and-license.md` · `README.md`
