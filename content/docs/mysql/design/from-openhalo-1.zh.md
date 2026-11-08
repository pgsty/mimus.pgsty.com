---
title: "从 openHalo 1.0 到 18"
description: "openHalo 1.0 改了约 320 个内核文件；OpenHalo 18 把全部 MySQL 逻辑移进一个扩展。"
weight: 10
icon: fa-solid fa-code-compare
---

openHalo 1.0（`HaloTech-Co-Ltd/openHalo`，对应 `github.com/pgsty/openhalo` 中的 `pg14` 分支 / tag `v1.0-pg14`）通过直接修改 PostgreSQL 14 内核来实现 MySQL 兼容。OpenHalo 18（`v18.6`）保留了 openHalo 的 MySQL 语法与函数库，但将线协议、解析器、解析树改写与事务语义全部移入 `aux_mysql` 扩展，底座只保留 12 个文件的通用协议钩子。

## openHalo 1.0 对 PostgreSQL 14 的改动 {#openhalo-1}

对比 openHalo 1.0 与官方 PostgreSQL 14（初始接近 `REL_14_13`，后合并 `REL_14_18`），其内核结构有六个特点：

| 方面 | openHalo 1.0（`v1.0-pg14`） |
| --- | --- |
| 内核基线 | 由商业版 Halo 裁剪而来，残留未使用的 Oracle 兼容字段（`proaccess`）、回移的 `MERGE` 实现以及 TDS 协议标签。 |
| 内核改动规模 | 修改约 320 个内核文件（约 1.2 万行修改），并在 `src/` 内新增约 11 万行代码（`mys_gram.y` 约 2.4 万行、`mys_tablecmds.c` 约 1.7 万行，以及一批从 PG 14 分叉拷贝的 analyzer 与 executor 文件）。 |
| 扩展 ABI | 与官方 PostgreSQL 14 二进制不兼容：修改了 `DestReceiver` 回调签名、`pg_proc` 系统表增加一列、`N_ACL_RIGHTS` 改为 14。 |
| 钩子耦合 | 内核虽定义了 `ParserRoutine`（约 30 个 analyzer 函数指针）与 `ProtocolRoutine`，但实现直接与 `postgres` 主程序编译在一起。 |
| 内置类型分支 | 在 `bool`、`float`、`numeric`、`varlena`、`like` 等内置类型函数中硬编码“当前连接是 MySQL 协议就切换行为”的分支（如布尔值输出 `1`/`0`、非严格模式非法数字返回 `0`、大小写不敏感比较）。 |
| 原生解析器魔改 | `contrib/aux_mysql`（3.5 万行 SQL + `mysm` C 库）在执行 `CREATE EXTENSION` 时依赖 openHalo 魔改过的 PostgreSQL 原生解析器（原生 SQL 中直接使用反引号、`"双引号"` 字符串、`\'` 转义和 `DATE(text)`）。 |
{.fields}

## 为什么放弃直接将 1.0 分叉变基到 PostgreSQL 18 {#why-not-rebase}

将约 320 个内核修改文件和 11 万行分叉代码跨越四个大版本（15、16、17、18）直接变基到 PostgreSQL 18 不可取，原因有三点：

1. **上游内部结构大幅演进**：从 PostgreSQL 14 到 18，`MERGE` 已原生内置、`Value` 节点删除并改为 `A_Const` 联合体、`returningList` 改为 `ReturningClause`、`GrantRoleStmt` 与 `PartitionStrategy` 重构、`varatt.h` 拆分，数以百计的 analyzer 与 executor 函数签名发生变化。
2. **每个大版本都要重复分叉**：openHalo 1.0 将 `tablecmds.c`、`parse_clause.c`、`parse_expr.c`、`execMain.c` 等核心文件复制为 `mys_*` 分叉文件。每次升级 PostgreSQL 大版本或合入小版本安全补丁（例如上游提交 `6d871d5` 合并 PG 14.18），都必须手工把改动同步进这些分叉副本。
3. **割裂第三方扩展生态**：修改 `pg_proc`、`DestReceiver` 和 `N_ACL_RIGHTS` 破坏了扩展 ABI，使 PGDG 现成的 PostGIS、pgvector、Citus、TimescaleDB 等二进制包无法直接加载，背离了“在同一底座上复用 PostgreSQL 扩展生态”的目标。

## openHalo 1.0 与 OpenHalo 18 对比 {#comparison}

| 维度 | openHalo 1.0（`v1.0-pg14`） | OpenHalo 18（`v18.6`） |
| --- | --- | --- |
| PostgreSQL 底座 | PostgreSQL 14.18，修改约 320 个内核文件 | PostgreSQL 18.6 + 通用协议钩子（12 个文件，`+357/−18`） |
| MySQL 兼容层位置 | 编译进内核（分叉 analyzer/executor）+ `aux_mysql` SQL 层 | 全部位于 `contrib/aux_mysql`（`aux_mysql.so` + SQL），默认预加载 |
| 系统表与 ABI | 修改 `pg_proc`、`DestReceiver` 与 ACL 位 | 不改系统表与解析节点；安装头 `libpq-be.h` 的 `ClientSocket` 末尾新增 `int protocol_id`（`sizeof(ClientSocket)` 从 144 变为 152 字节，见[ABI 兼容性](/docs/kernel/abi/)） |
| 认证机制 | `mysql_native_password` | 默认 `caching_sha2_password`（TLS 或 RSA-OAEP），直接校验 PostgreSQL `pg_authid` 的 SCRAM/MD5 凭据；按需支持 `mysql_clear_password` |
| 扩展安装 | 手工执行 `CREATE EXTENSION aux_mysql` | `mysql.auto_create_extension = on` 时在 `mysql.database`（`postgres`）中自动创建 |
| 配置参数 | 内核内置 GUC（`mysql.listener_on`、`mysql.port`、`mysql.halo_mysql_version`、`database_compat_mode`） | 由 `aux_mysql` 注册同名 `mysql.*` 参数；移除 `database_compat_mode` 与 `mysql.ci_collation` |

## `aux_mysql` 如何替代分叉的内核分析器 {#extension-design}

OpenHalo 18 通过四项设计将原分叉内核中的 MySQL 逻辑收归到 `aux_mysql` 扩展中，且不在内核里增加任何 MySQL 专属钩子：

1. **线协议与会话生命周期（`mysql_proto.c`、`mys_auth.c`、`mys_stmt.c`、`mys_txn.c`）**：约 3,400 行新写的 C 代码基于 12 个文件的[协议钩子](/docs/kernel/protocol-hook/)实现 MySQL 握手、`caching_sha2_password`、`COM_STMT_*` 二进制预编译协议、自动提交、DDL 隐式提交和基于保存点的语句级回滚。
2. **脚本化语法与 SQL 移植（`tools/port_grammar.py`、`tools/port_aux_sql.py`）**：`port_grammar.py` 将 openHalo 的 `mys_gram.y` 自动转换为 PostgreSQL 18 解析节点；`port_aux_sql.py` 将 `aux_mysql--*.sql` 转换为标准 PostgreSQL SQL，使原生 PostgreSQL 解析器保持零改动。
3. **原始解析树改写（`mys_rewrite.c`）**：openHalo 1.0 往内核节点塞入的 MySQL 专有分支，在 OpenHalo 18 中改为核外枚举值（`AT_ModifyColumn`、`CONSTR_AUTOINC`、`ONCONFLICT_REPLACE`），并在进入 `pg_analyze_and_rewrite()` 之前由 `mys_rewrite.c` 翻译成标准 PostgreSQL 解析树。
4. **工具钩子与 `mysql` schema 对象（`mys_utility.c`、`sql/aux_mysql.sql`）**：由 `ProcessUtility_hook` 处理多步 `ALTER TABLE` 与 `SHOW` 命令；用 `mysql` schema 下的 ICU 排序规则（`mysql.case_insensitive`）、域类型（`uint8`、`tinyint`）、触发器（`AUTO_INCREMENT`、`ON UPDATE CURRENT_TIMESTAMP`）和自定义运算符替代了原先散布在内置类型函数中的 `if (MySQL)` 分支。
