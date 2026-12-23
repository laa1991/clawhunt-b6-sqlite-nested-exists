# 来源与授权（Source and License）

## 素材来源

| 素材 | 来源 | 许可 |
|---|---|---|
| 基线源码（`task/environment/repo/`） | SQLite 3.51.0 amalgamation，<https://www.sqlite.org/2025/sqlite-amalgamation-3510000.zip> | Public domain |
| 参考解补丁（`task/solution/reference.patch`） | SQLite 3.51.1 的上游修复（check-in `2605119d1423`，2025-11-13；见 3.51.1 发布说明 2025-11-28） | Public domain |
| 隐藏用例 `tests/cases.sql` | 改编自上游 `test/existsexpr.test` 第 9 节（3.51.1 加入），另加若干同类变体与普通 SQL 回归用例 | Public domain |
| 其余文字（instruction / rubric / FIX.md / trial 记录） | 本单作者原创 | 同本交付 |

SQLite 的版权声明（全文见 `task/environment/repo/LICENSE.md`）：

> SQLite is in the Public Domain. All of the code and documentation in SQLite
> has been dedicated to the public domain by the authors.
> <https://www.sqlite.org/copyright.html>

## 来源可追溯（sha256）

交付的 3.51.0 源码文件（`task/environment/repo/`）：

```
dc58f0b5b74e8416cc29b49163a00d6b8bf08a24dd4127652beaaae307bd1839  sqlite3.c
05c48cbf0a0d7bda2b6d0145ac4f2d3a5e9e1cb98b5d4fa9d88ef620e1940046  sqlite3.h
ea81fb7bd05882e0e0b92c4d60f677b205f7f1fbf085f218b12f0b5b3f0b9e48  sqlite3ext.h
742707922d10336599d2925ebe816d3e2f9d6c94f454b382a685976338264c26  shell.c
```

`sqlite3.c` 自带的版本串：

```
SQLITE_VERSION    "3.51.0"
SQLITE_VERSION_NUMBER 3051000
SQLITE_SOURCE_ID  "2025-11-04 19:38:17 fb2c931ae597f8d00a37574ff67aeed3eced4e5547f9120744ae4bfa8e74527b"
```

## 缺陷与上游修复

- 3.51.0（2025-11-04）引入 EXISTS-to-JOIN 优化（发布说明 6b）。
- 3.51.1（2025-11-28，发布说明第 1 条）：「Fix incorrect results from nested EXISTS
  queries caused by the optimization in item 6b in the 3.51.0 release.」
- 上游修复 check-in：`2605119d1423`（2025-11-13，`src/where.c` 的
  `sqlite3WhereEnd()`，16 增 2 删）。本交付的 `reference.patch` 就是这一改动在
  amalgamation `sqlite3.c` 上的同一处 hunk。

## 合规声明

- 无真实生产数据、无凭证、无个人隐私。
- 无第三方（付费/受限）素材；全部为 SQLite 公有领域代码与本文档作者原创文字。
- 授权覆盖 AI 模型训练与评测，并允许改写加工。
- 环境为 Ubuntu 22.04 + gcc + make + python3（Docker 镜像构建时安装，来自 Ubuntu
  官方源）；运行期无网络（`task.toml` 的 `network_mode = "no-network"`）。
