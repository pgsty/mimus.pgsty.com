---
title: "兼容性"
description: "MySQL 协议下能用什么、已知差距，以及与 MySQL 5.7 的语义差异。"
weight: 20
icon: fa-solid fa-list-check
---

OpenHalo 18（`v18.6`，提交 `60e7a225`）在 PostgreSQL 18.6 上通过 `aux_mysql` 扩展实现 MySQL 5.7 / 8.0 线协议与 MySQL SQL 方言。本页按模块列出 `v18.6` 已支持的能力，注明审查后在本地提交中新增或修复的功能（`9dc937f..407f15f`，尚未推送至 `github.com/pgsty/openhalo`），并汇总已知差距与明确保留的 PostgreSQL 边界。

## 连接与认证 {#connections}

- **`caching_sha2_password`（默认）**：实现 MySQL 8 的快速认证路径（共享内存缓存 `SHA256(SHA256(password))`）与完整认证路径（TLS 通道上传输明文，或未加密 TCP 上使用 RSA-OAEP 公钥加密）。口令最终对照 PostgreSQL `pg_authid` 中的 `scram-sha-256` 或 `md5` 凭据完成校验，一套密码同时用于两种协议。缓存条目同时记录 `rolpassword` 摘要，`ALTER ROLE ... PASSWORD` 会自动使旧缓存失效。
- **`mysql_clear_password`**：客户端主动请求或通过 `mysql.default_authentication_plugin` 指定时可用。
- **TLS 与主机访问控制**：直接复用 PostgreSQL 的 `secure_open_server()`。`ssl_*` 参数、`pg_hba.conf` 中的 `hostssl` 规则以及 `pg_stat_ssl` 视图在 3306 端口与 5432 端口同样生效。
- **数据库切换**：`USE <db>` 与 `COM_INIT_DB` 切换的是 `mysql.database`（默认 `postgres`）内部的当前 schema（`search_path`）。

## 预编译语句 {#prepared-statements}

- **二进制协议**：支持 `COM_STMT_PREPARE`、`COM_STMT_EXECUTE`、`COM_STMT_CLOSE`、`COM_STMT_RESET` 与 `COM_STMT_SEND_LONG_DATA`，返回 MySQL 二进制结果集。
- **参数改写**：MySQL 扫描器定位 `?` 占位符，将绑定参数渲染为带类型的字面量后走标准 MySQL 解析树改写路径，保证 MySQL 语义规则在预编译语句中同样生效；返回列名与 MySQL 一致（如 `? + 1`）。
- **连接重置与 SQL 级 `PREPARE`**：在 `v18.6` 中，`COM_RESET_CONNECTION` 仅关闭预编译语句句柄，且 `DATETIME(3)` / `DATETIME(6)` 在二进制结果集元数据中会丢失小数秒精度（`F13`、`N01`）。本地未推送提交 `9dc937f` 已修复这两项，本地提交 `b30e931` 另行补齐了 SQL 级 `PREPARE stmt FROM ...`、`EXECUTE stmt [USING @var, ...]` 与 `DEALLOCATE PREPARE`。

## 事务 {#transactions}

- **自动提交与隐式提交**：`autocommit=0` 会隐式开启事务块。`BEGIN`、DDL 语句和 `SET autocommit=1` 之前会触发隐式提交；DDL 自身在执行后提交；`autocommit=1` 下的多语句 `COM_QUERY` 按语句逐条提交。
- **语句级回滚**：当 `mysql.statement_rollback = on`（默认）时，事务块内的每条语句都在隐藏的保存点（savepoint）下运行。单条语句失败（含语法错误）只回滚该语句自身，外层事务保持开启，与 InnoDB 行为一致。
- **已中止事务**：若 PostgreSQL 事务已处于中止状态（例如关闭了 `mysql.statement_rollback`），执行 `COMMIT` 会明确报错，而不是静默回滚并返回 `OK`。
- **隔离级别与只读模式**：在本地未推送提交（`510d65f`、`27963ec`）中，`SET [GLOBAL | SESSION] TRANSACTION`、`transaction_isolation` / `tx_isolation`、`transaction_read_only` / `tx_read_only`、`START TRANSACTION WITH CONSISTENT SNAPSHOT` 以及 `SET GLOBAL read_only` / `super_read_only` 均已实际生效。

## 语义 {#semantics}

- **除法**：`/` 返回 `DECIMAL`（`5 / 2 = 2.5000`，`5.0 / 2 = 2.50000`），`DIV` 执行整除。除零或模零返回 `NULL` 并记入警告；当严格 `sql_mode` 与 `ERROR_FOR_DIVISION_BY_ZERO` 同时开启时，`INSERT` / `UPDATE` 报 1365 错误（`ER_DIVISION_BY_ZERO`）。
- **大小写不敏感字符串**：未显式指定 `COLLATE` 的字符串列默认使用 `mysql.case_insensitive`（ICU 非确定性排序规则）。`=`、`LIKE`、`REGEXP`、`LOCATE`、唯一约束与 `GROUP BY` 默认大小写不敏感；显式 `*_bin` 排序规则及表级非 `_ci` 的 `COLLATE=` 保持大小写敏感。
- **宽松类型转换**：非严格 `sql_mode` 下，非法数字字符串和越界值会按 MySQL 规则截断或收敛（`'12abc'` → `12`、`TINYINT` 的 `300` → `127`、`VARCHAR` 按字符长度截断）并记录警告。
- **`ON UPDATE CURRENT_TIMESTAMP` 与 `AUTO_INCREMENT`**：通过触发器与 PostgreSQL 标识列（identity column）实现。显式插入或更新会推进自增序列，`ALTER TABLE ... AUTO_INCREMENT = n` 可调整起点，`ALTER TABLE ... MODIFY / CHANGE` 支持保留、新增或移除自增属性。`v18.6` 的自增实现存在若干已知缺陷（`F01`–`F03`、`F05`、`F07`、`F08`，见[状态](/docs/mysql/status/)）。

## SQL 方言与存储映射 {#dialect}

- **MySQL 语法**：移植自 openHalo（`mys_gram.y`，约 2.95 万行）。支持反引号标识符、`"双引号"` 字符串、`LIMIT offset, count`、`UPDATE ... JOIN`、表内 `KEY` / `INDEX` 定义、列与表 `COMMENT`、`ALTER TABLE ... MODIFY / CHANGE / ADD INDEX / DROP PRIMARY KEY`、`INSERT ... ON DUPLICATE KEY UPDATE`、`REPLACE INTO`、`INSERT IGNORE`、`CREATE USER ... IDENTIFIED BY`、`LAST_INSERT_ID()`、`ROW_COUNT()`、`@user` 与 `@@system` 变量，以及 `SHOW DATABASES / TABLES / COLUMNS / INDEX / CREATE TABLE / CHARACTER SET`。
- **函数与运算符库**：openHalo 的 `aux_mysql` SQL 层（约 3.5 万行 SQL 与 `mysm` C 库，含约 1,800 个函数和 500 个运算符）提供常用 MySQL 日期时间、字符串、数学与 JSON 函数。
- **存储引擎映射**：`ENGINE=<name>` 映射为同名的 PostgreSQL 表访问方法（`InnoDB` 和 `MyISAM` 保持默认 `heap`；在 OrioleDB 内核上 `ENGINE=OrioleDB` 映射为 `orioledb`）。安装 `pg_tde` 时 `ENCRYPTION='Y'` 映射为 `tde_heap`；未安装 `pg_tde` 时直接报错拒绝，不会把声明加密的表静默存成明文。
- **未推送的方言扩展（本地 `main` 分支，`9dc937f..407f15f`）**：可执行注释 `/*! ... */`、`#` 与 `-- ` 注释规则、`DO expr`、`FOREIGN_KEY_CHECKS=0` 约束开关、前缀索引 `KEY (col(n))`、按表作用域隔离的索引名、MySQL 5.7 用户级锁（`GET_LOCK`、`RELEASE_LOCK`、`IS_FREE_LOCK`、`IS_USED_LOCK`、`RELEASE_ALL_LOCKS`）、二进制安全字面量与 `HEX()` / `UNHEX()`，以及 `VIRTUAL` / `STORED` 生成列。

## 已测客户端与工具 {#clients}

以下客户端结果均于 2026-11-07 在 Enterprise Linux 9 aarch64（debug + cassert 构建）上针对 `v18.6`（`60e7a225`）实测，并列出本地修复提交 `9dc937f`（未推送）的对照数字：

| 客户端 / 测试套件 | `v18.6`（`60e7a225`） | 本地修复（`9dc937f`，未推送） | 说明 |
| --- | --- | --- | --- |
| `mysql` / MariaDB CLI、`mysqlslap` | 通过 | 通过 | 交互式 DDL/DML、TLS 与 RSA 密码登录 |
| MySQL Connector/J 8.4.0 | 自带冒烟通过 | 自带冒烟通过 | 默认 URL 走 TLS；覆盖 `useServerPrepStmts=true` 与 `setAutoCommit(false)` |
| Go `go-sql-driver/mysql` 1.9.3 | 服务端 49 / 72（21 失败、2 跳过） | 服务端 51 / 72（19 失败、2 跳过） | 含 91 个纯客户端单元测试时总计为 140 / 163（`v18.6`）与 142 / 163（`9dc937f`） |
| Python `PyMySQL` 1.1.1 | 123 / 175（39 失败、12 跳过、1 xfail） | 132 / 175（30 失败、12 跳过、1 xfail） | 上游 `pytest` 套件，运行于独立测试 schema |
| `sysbench` 1.0.20 | 4 / 4 完成；2 / 4 零错误 | 4 / 4 完成；2 / 4 零错误 | 只读场景零错误；读写与纯写场景在并发写入下有被忽略的错误 |

## 已知差距与保留边界 {#gaps}

以下限制合并了 `aux_mysql` 已披露的功能缺口，以及 2026-11-07 审查定级中归为 D 类（明确保留边界）的项目：

- **`SHOW` 与 `information_schema` 覆盖度**：未实现 `SHOW STATUS` 与 `SHOW VARIABLES LIKE`。在 `v18.6` 中，`SHOW WARNINGS` 与 `SHOW ERRORS` 报语法错误（本地提交 `9dc937f` 已实现最多 64 条错误与警告缓存，但尚未把 PostgreSQL `NOTICE` 映射为 Note 1051）。`information_schema` 仅映射了部分视图（`TABLE_CONSTRAINTS` 为空、无 `KEY_COLUMN_USAGE`），会影响图形化管理工具和 ORM。
- **子事务缓存上限**：开启语句级回滚时，事务块内每条语句会占用一个子事务。单个事务内超过 64 条写语句会溢出 `PGPROC` 的 subxid 缓存；大批量导入请使用 `autocommit=1` 或设置 `SET mysql.statement_rollback = off`。
- **PostgreSQL MVCC 与 InnoDB 锁定读差异**：OpenHalo 18 保留 PostgreSQL 的 MVCC 与行锁/索引锁模型，不模拟 InnoDB 的间隙锁（gap lock）和 next-key lock。高并发下对同一键执行 `DELETE` 再 `INSERT` 时，PostgreSQL 可能报重复键或死锁错误（SQLSTATE `40P01` / MySQL 错误码 1213），而 InnoDB 会锁等待。
- **数据类型与字面量边界**：
  - `BIGINT UNSIGNED` 基于 `int8` 域实现，不能存储超过 `9223372036854775807`（$2^{63}-1$）的值。
  - 不支持零日期（`0000-00-00`）与零时间戳。
  - `v18.6` 不支持原生 `ENUM(...)`、`SET(...)` 类型，也不支持负值或超过 `24:00:00` 的 `TIME` 值（`F10`、`N02`）；迁移时需分别改写为带 `CHECK` 约束的 `TEXT` 列和 `INTERVAL` 列。
  - 两个纯字符串字面量直接比较（`SELECT 'a' = 'A'`）使用数据库默认排序规则，保持大小写敏感；科学计数法字面量（`1.5e0`）解析为 `numeric` 而非 `DOUBLE`。
- **未支持的 SQL 与协议特性**：不支持 MySQL 存储过程与自定义函数、`LOAD DATA INFILE`、MySQL 空间几何类型（`LINESTRING`、`GEOMETRY` 等）、`CAST(... AS JSON)`、`LONG BYTE`、`SET NAMES ... COLLATE`、`KILL [QUERY]`、`COM_CHANGE_USER`，也不提供 MySQL Unix 域套接字监听（3306 仅监听 TCP）。
- **引擎上限与查询顺序**：表列数和目标列受 PostgreSQL 1,664 列上限约束；不带 `ORDER BY` 的 `UNION` 查询按 PostgreSQL 执行器顺序返回结果。
- **`SHOW CREATE TABLE` 排序规则名称**：`SHOW CREATE TABLE` 输出的 `COLLATE` 子句显示 PostgreSQL 排序规则名（如 `COLLATE case_insensitive` 或 `COLLATE case_sensitive`），设计目标是供 `aux_mysql` 自身回放，不能原样回放到原生 MySQL。在 `v18.6` 中，`SHOW CREATE TABLE` 还存在输出字面 `\n` 和丢失 `AUTO_INCREMENT` 的问题（`F06`，已在本地提交 `9dc937f` 修复）。
- **已移除的 1.0 参数与升级边界**：openHalo 1.0 的 `database_compat_mode` 与 `mysql.ci_collation` 在 OpenHalo 18 中已移除（在 `postgresql.conf` 中保留 `database_compat_mode` 会导致 postmaster 启动失败）。不支持从 openHalo 1.0（PostgreSQL 14）直接执行 `pg_upgrade` 物理升级，需走逻辑导出与恢复。当 `mysql.auto_create_extension = on` 时，手工执行 `DROP EXTENSION aux_mysql` 后重启实例会自动重建该扩展，属主为初始超级用户。
