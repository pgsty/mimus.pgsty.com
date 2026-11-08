---
title: "跟进上游"
description: "上游变化时，如何从 openHalo 的 PG14 源码重新生成语法与 SQL 层。"
weight: 30
icon: fa-solid fa-code-branch
---

OpenHalo 18 持续跟进上游 [HaloTech-Co-Ltd/openHalo](https://github.com/HaloTech-Co-Ltd/openHalo)。在 `github.com/pgsty/openhalo` 仓库中，分支 `pg14`（tag `v1.0-pg14`，提交 `f9aedb8`）保存了追平到上游提交 `90fc8d7`（自初始导入 `2c26131` 之后新增的 36 个提交）的 PostgreSQL 14 源码树，外加 PGSTY 的两个整理提交（`b891c5e` 将默认超级用户从 `halo0root` 改回 `postgres`，`f9aedb8` 调整默认套接字目录并默认开启 MySQL 监听）。

## 重新生成语法与 SQL 层 {#regenerate}

MySQL Bison 语法文件（`contrib/aux_mysql/src/parser/mys_gram.y`）与扩展 SQL 脚本（`contrib/aux_mysql/sql/aux_mysql.sql`）不由人工直接编辑，而是通过 `contrib/aux_mysql/tools/` 下的两个 Python 脚本从 `pg14` 分支自动生成：

- `tools/port_grammar.py`：读取 openHalo 的 `src/backend/parser/mysql/mys_gram.y`，将其中的解析节点转换为 PostgreSQL 18 结构（`A_Const`、`ReturningClause`、`PartitionStrategy` 等）及核外枚举标记（`AT_ModifyColumn`、`CONSTR_AUTOINC`、`ONCONFLICT_REPLACE`）。
- `tools/port_aux_sql.py`：合并 openHalo 的 `contrib/aux_mysql/aux_mysql--*.sql` 脚本（含 `1.4--1.5`），并将依赖 openHalo 魔改解析器的 SQL 写法改写为标准 PostgreSQL 18 SQL，使 `CREATE EXTENSION aux_mysql` 可直接在原生 PostgreSQL 解析器下执行。

两个脚本中的每条替换规则都对匹配次数做了精确断言。一旦上游改动触及某条规则的上下文，生成过程会立即抛出断言错误，不会静默产出半套代码。

在 `openhalo` 仓库根目录下，将 `pg14` 分支的源文件导出到临时目录并运行生成脚本：

```bash
T=$(mktemp -d)
git show pg14:src/backend/parser/mysql/mys_gram.y > "$T/mys_gram.y"
mkdir "$T/aux_mysql"
for f in $(git ls-tree --name-only pg14 contrib/aux_mysql/); do
  git show "pg14:$f" > "$T/aux_mysql/$(basename "$f")"
done

cd contrib/aux_mysql
python3 -I tools/port_grammar.py "$T/mys_gram.y" src/parser/mys_gram.y
python3 -I tools/port_aux_sql.py "$T/aux_mysql" sql/aux_mysql.sql
git show pg14:src/include/parser/mysql/mys_kwlist.h > src/parser/mys_kwlist.h
rm -rf "$T"
```

移植自 openHalo 的 C 运行时代码位于 `contrib/aux_mysql/src/mysm/`，保留原始版权声明头，并通过 `mysm_compat.h` 适配 PostgreSQL 18 的内部接口。

## 上游 36 个提交的移植明细（`2c26131..90fc8d7`） {#commits}

下表记录 `contrib/aux_mysql/UPSTREAM.md` 中自 `2c26131` 至 `90fc8d7` 共 36 个上游提交的处理方式，并附注 2026-11-07 对抗审查核实的边界说明：

| # | 提交 | 上游主题 | 类别 | OpenHalo 18 中的处理与审查附注 |
| --- | --- | --- | --- | --- |
| 1 | `46f0316` | correct `postgresql.conf.sample` format | 内核 | 不适用（PG 14 配置样例缩进；OpenHalo 18 使用 PG 18.6 的 `postgresql.conf.sample`）。 |
| 2 | `804d66b` | correct environment setup steps | 文档 | 保留在 `pg14` 分支；OpenHalo 18 的 `README.md` 按新流程重写。 |
| 3 | `c53f1e8` | fix compilation warnings (#4) | 内核 | 不适用（仅调整分叉 `varchar.c` 的缩进；OpenHalo 18 使用官方 `varchar.c`）。 |
| 4 | `df498b5` | Update `README.md` | 文档 | 保留在 `pg14` 分支。 |
| 5 | `11e6313` | fix the issue socket file not deleted when quit | C | 不适用（`aux_mysql` 仅监听 TCP；PostgreSQL 自身的 Unix 套接字由内核清理）。 |
| 6 | `550037b` | check MySQL listen enabled before `on_proc_exit` | C | 不适用（同 #5）。 |
| 7 | `45a0039` | improve the output of environment variables | SQL + C | 已移植：SQL 重新生成（`@@datadir`、`@@character_sets_dir`）；`getENV` 移入 `src/mysm/systemVar.c`，未导出 `PGDATA` 时回退到 `DataDir`；收回 `mysql.getenv()` 的 `PUBLIC` 执行权限。 |
| 8 | `05ed76e` | format code and improve errno output (#13) | C | 已并入 `src/mysm/systemVar.c` 的 `getENV`。 |
| 9 | `f2a4ed4` | Fix typo and garbled | 语法 + C | 已移植：语法重新生成；同步 `mys_parser.c`、`mys_adtext.c`、`mys_adtext.h` 与 `strfuncs.c` 中的注释修复。 |
| 10 | `f66d311` | Tweak code logic (#22) | C | 已移植（`getENV` 返回路径）。 |
| 11 | `f3e3e15` | Added handling for `CMDTAG_ALTER_SYSTEM` (#23) | C | 已由 `mys_end_command()` 覆盖（对所有非结果集工具命令统一返回 `OK` 包）。 |
| 12 | `c2dbc91` | Minor cleanups (#24) | 内核 | 不适用（清理 PG 14 `configure` 中的 SM3 选项；OpenHalo 18 使用官方 PG 18 `configure`）。 |
| 13 | `aa679e6` | Adjust the display of data types (#25) | SQL | 已通过重新生成 SQL 移植（`year`、`binary`、`varbinary`、`bit` 的展示格式）。 |
| 14 | `e4f58ea` | Some supplementary revisions to #25 (#26) | SQL | 已通过重新生成 SQL 移植。 |
| 15 | `3debcfa` | Some environments might require ICU (#27) | 文档 | 已写入 `README.md` 依赖说明。 |
| 16 | `bf7f1c0` | README: remote login with `mysql` CLI (#28) | 文档 | 已写入 `README.md`（修改 `listen_addresses` 后需补充 `pg_ctl restart`，见 `F16b`）。 |
| 17 | `cc0a7d1` | Add `CONTRIBUTING.md` (#29) | 文档 | 文件已保留（其中提及的 `database_compat_mode` 在 18 中已废弃，见 `F16b`）。 |
| 18 | `b223ca4` | The version information indicates adjustments (#39) | C | 已移植：当 `mysql.halo_mysql_version` 低于 `8.0` 时握手包通告字符集 `45`（`utf8mb4_general_ci`），否则通告 `255`。 |
| 19 | `1b250eb` | `CMDTAG_CREATE_ROLE` / `CMDTAG_DROP_ROLE` (#38) | C | 已由 `mys_end_command()` 覆盖（同 #11）。 |
| 20 | `0d621b7` | `CREATE USER ... IDENTIFIED BY` (#40) | 语法 | 已移植：语法重新生成，并在 `mys_kwlist.h` 中同步关键字 `IDENTIFIED`。 |
| 21 | `d86ca29` | `mysql.uuid()` 改用 `gen_random_uuid()`，移除 `uuid-ossp`，升至 1.5 | SQL | 已移植：`port_aux_sql.py` 纳入 `1.4--1.5`，`aux_mysql.control` 移除 `requires = 'uuid-ossp'`。 |
| 22 | `936b453` | Adjust comment content (#46) | C | 已同步 `sysvar_core.c`、`uuid_short_core.c`、`systemVar.h` 与 `uuidShort.h` 的文件头注释。 |
| 23 | `58cbe8c` | Merge branch `master` | 合并 | 合并提交（内容同 #22）。 |
| 24 | `264834a` | `SHOW ENGINE INNODB STATUS` | 语法 | 已通过重新生成语法移植（返回 MySQL 错误码 1235 及明确的不支持提示）。 |
| 25 | `f3518a1` | Improve `show_create_table_impl` / `show_table_full_columns` | SQL | SQL 已重新生成且支持回放列级 PG 排序规则名；但在 `v18.6` 中完整 `SHOW CREATE TABLE` 因字面 `\n` 和缺失 `AUTO_INCREMENT` 无法直接回放（`F06`，已在本地提交 `9dc937f` 修复）。 |
| 26 | `3e43ac3` | fix #47: `SHOW CHARACTER SET WHERE` (#48) | 语法 | 已通过重新生成语法移植。 |
| 27 | `cdbd589` | Support `ALTER USER` (#50) | C | 已由 `mys_end_command()` 覆盖（同 #11）。 |
| 28 | `6d871d5` | Merge PG-14.18 (#52) | 内核 + C | PG 14.18 修复已包含在 PG 18.6 中；移除 `mysql.ci_collation`；列排序规则映射移入 `mys_rewrite.c` 的 `rectify_column_collation()`（`v18.6` 在二进制表 `ALTER TABLE ADD` 和数组列上存在回归 `F09a`/`F09b`，其中 `F09a` 已在本地提交 `9dc937f` 修复）。 |
| 29 | `6602ba8` | Merge PG-14.18 (#53) | 合并 | 空合并提交。 |
| 30 | `154ce7a` | Fix bugs（`SHOW WARNINGS` 断连、`mysql.setval`、空表 `AUTO_INCREMENT`、超 `int4` 起点、`MODIFY` 自增列、改排序规则重写表） | SQL + C | 语法错误后不断连、超 `int4` 起点及 PG 18 `ALTER TYPE` 重写已生效；但在 `v18.6` 中 `mysql.setval`、空表重置与组合 `MODIFY` 存在回归（`F01`–`F03`、`F07`、`F08`，已在本地提交 `9dc937f` 修复）。 |
| 31 | `c742044` | Supports compilation on macOS (#60) | C | 已移植 `uuid_short_core.c` 的 macOS 分支与语法中的 `ulong`（已在源码中静态核实，EL9 审查未执行 macOS 编译）。 |
| 32 | `e271848` | Update `configure` (#61) | 内核 | 不适用（PG 14 `configure` 清理）。 |
| 33 | `ecd1942` | improve detail of transaction (#62) | C | 已由 `mys_txn.c` 覆盖（`autocommit=0` 下执行 `COMMIT` 或 `ROLLBACK` 后下一条语句正常开启新事务）。 |
| 34 | `b910654` | Add Discord link to `README` | 文档 | 已保留在 `v18.6` 的 `README.md` 中。 |
| 35 | `eb69c22` | Add acknowledgment for IMT Atlantique student project | 文档 | 已保留在 `v18.6` 的 `README.md` 中。 |
| 36 | `90fc8d7` | Update `COPYRIGHT` | 文档 | 已保留在 `contrib/aux_mysql/COPYRIGHT` 中。 |
