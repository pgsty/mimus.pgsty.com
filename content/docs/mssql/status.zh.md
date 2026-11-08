---
title: "研究结果"
description: "研究底座上 Babelfish 6.2 的逐模式与组合测试结果，以及尚未运行的测试。"
weight: 40
icon: fa-solid fa-flask-vial
---

2026-11-07，Mimus 统一底座研究在 EL9 aarch64（GCC 11.5，`--enable-debug --enable-cassert`）环境下编译并测试了 Babelfish 6.2。本页所有数字仅代表该研究构建的实测结果。

## 测试环境与源码版本 {#environment}

研究底座在官方 PostgreSQL 18.6 上合并了 Percona Server for PostgreSQL、OrioleDB 与 Babelfish 三家内核补丁，外加 3 个跨分支内核修正（5 个文件 +30/−10 行）和面向 MySQL 的 2 文件（+36/−5 行）Babelfish 协议小补丁：

| 组件 | 仓库与提交 | 测试中的角色 |
| --- | --- | --- |
| 官方基线 | `postgres/postgres` `REL_18_6`（`724edf9b`，2026-08-11） | 基础服务端 |
| Babelfish 内核 | `babelfish-for-postgresql/postgresql_modified_for_babelfish` `BABEL_6_2_STABLE__PG_18_6`（`6ba0d062`，2026-09-29） | `src/` 下 263 个代码文件 + 5 个构建文件（+14,000/−721 行）、143 个钩子、`ProtocolExtensionConfig` |
| Babelfish 扩展 | `babelfish_extensions` `BABEL_6_2_STABLE`（Babelfish 6.2.0）+ `patches/babelfish-extensions-unified.patch`（+17/−10 行） | `babelfishpg_common`、`babelfishpg_money`、`babelfishpg_tds`、`babelfishpg_tsql`（依赖 `uuid-ossp`） |
| 同实例共存组件 | Percona `release-18.6.1`（`19c3033d`）+ `pg_tde` `2.2.1`；OrioleDB `patches18`（`cc8c1483`）+ 扩展 `b4f9683`；OpenHalo 18 扩展（`e939f3c`） | 分别做单模式测试与四家同时预加载测试 |
{.wide}

在 PostgreSQL 18 上从源码构建 Babelfish 6.2 扩展时，处理了 2 个与合并无关的上游构建问题，以及 2 个跨分支兼容修正：

1. **OpenSSL 宏检查**：当 PostgreSQL 18 带 `--with-openssl` 编译时，`babelfishpg_tds` 引用了 PostgreSQL 18 的 `configure` 已不再定义的 `HAVE_OPENSSL_INIT_SSL` 等宏（Babelfish 上游 CI 编译内核时不带 OpenSSL）。
2. **PGXS 重复引入**：扩展 Makefile 两次引入 PGXS 导致 `srcdir` 变量递归展开。
3. **跨分支修正**：修正 `trigger.c` 中触发器 `tupleid` 参数类型（**C1**，`ItemPointer` 改为 `Datum`）、重命名 `forjson.c` 中与 OrioleDB `tableam.h` 撞名的局部宏 `TABLE_SIZE`（**C2**），以及将 Babelfish 删表前的提前回调改挂到专用钩子 `pre_drop_relation_hook`（**R3**，见[统一底座研究](/docs/kernel/unified-base/#runtime-conflicts)）。

## PostgreSQL 回归与角色管理影响 {#pg-regression}

2026-11-07，在全新实例上测试了合入 Babelfish 内核补丁及预加载 `babelfishpg_tds` 对 PostgreSQL 官方回归与隔离测试的影响：

| 测试套件 | 实例配置 | 结果 | 说明 |
| --- | --- | --- | --- |
| 合并内核 `make check` | 合并源码树（含 Babelfish 新增的 2 项测试） | **233/233** | 编译 0 警告 |
| 隔离测试 `make check` | 合并源码树 | **123/123** | 含 OrioleDB 新增的 `eval-plan-qual-2` |
| 上游原版 18.6 回归套件 | 不预加载任何扩展 | **229/231** | `publication.out` 有 2 条语法错误提示多了 `at or near`（来自 Babelfish 的 `gram.y`）；`stats.out` 的 `pg_stat_io` 多 8 行（来自 OrioleDB） |
| 预加载 `babelfishpg_tds` 跑 `installcheck` | `shared_preload_libraries = 'babelfishpg_tds'`（以及三家同时预加载） | **231/233** | `privileges` 与 `create_role` 2 项不同：原生 PG 的 `GRANT 角色` 会查找 Babelfish 的 `bbf_role_admin` 角色 |
| 初始化 Babelfish 后跑 `installcheck` | 同上预加载，且在任一库执行 `CALL sys.initialize_babelfish(...)` | **224/233** | 9 项不同：Babelfish 禁止在非 Babelfish 会话中修改它创建的登录角色，波及集群内其他数据库的原生角色管理 |
{.wide}

> [!IMPORTANT] Babelfish 模式建议使用专用实例
> 预加载并初始化 Babelfish 会改变整个集群中原生 PostgreSQL 的 `GRANT` 与角色管理行为，因此开启 Babelfish 模式的实例不宜同时充当承载无关业务的普通 PostgreSQL 实例。

## T-SQL 与跨引擎验证 {#tsql-tests}

T-SQL 路径通过仅依赖 Python 标准库的最小 TDS 7.4 客户端（覆盖 `PRELOGIN`、`LOGIN7` 与 SQL 批处理）完成了单模式及与 `orioledb`、`pg_tde` 共存的冒烟测试：

| 测试场景 | 存储引擎（表访问方法） | 结果 | 详情 |
| --- | --- | --- | --- |
| TDS 登录与 `@@VERSION` | — | 通过 | 返回 PostgreSQL 18.6 与 Babelfish 6.2.0 版本串 |
| `AFTER` 触发器（`inserted` / `deleted`）与视图 `INSTEAD OF` 触发器 | `heap`、`tde_heap`、`orioledb` | 通过 | 三种表访问方法上的输出结果逐行一致 |
| `CREATE TABLE`、`SELECT … INTO`、`TRUNCATE` 后重写 | `tde_heap`（`pg_tde`） | 通过 | `pg_tde_is_encrypted = t`，表数据文件中无明文 |
| 显式指定 `orioledb` 建表与 `DROP TABLE` | `orioledb` | 通过 | 修正共享失效消息 ID `-7`（**R2**）与 `pre_drop_relation_hook`（**R3**）后全部正常 |
| `IDENTITY`、`@table` 表变量与 `#temp` 临时表 | `heap`（默认 AM） | 通过 | `default_table_access_method = heap` 时正常 |
| 默认 AM 非 `heap` 时的 `@table` 表变量与 `#temp` 临时表 | `tde_heap` 或 `orioledb`（设为默认 AM） | **报错（R5）** | 报 `Unexpected catalog OID 2601 referenced in ENR`，见下文 |
{.wide}

T-SQL 错误路径测试中有两项结论需要注意：

- **内存临时目录（`ENR`）只支持 `heap`（R5，未修）**：Babelfish 用内存目录（Ephemeral Named Relation，`ENR`）管理 `@table` 表变量与 `#temp` 临时表，且只支持 `heap` 访问方法。当 `default_table_access_method` 设为 `tde_heap` 或 `orioledb` 时，创建临时对象会因无法处理对 `pg_am`（`OID 2601`）的依赖而报错。Babelfish 数据库必须保持 `default_table_access_method = heap`，需要加密或使用 OrioleDB 的持久表应在建表时显式指定 `USING`。这也意味着在 Babelfish 让临时对象固定使用 `heap` 之前，无法通过修改默认表访问方法把整个 T-SQL 库设为透明加密。
- **`TRY … CATCH` 下给 `IDENTITY` 列显式赋值**：在一个错误路径用例中，向 `IDENTITY` 列显式插入值触发的错误未被 `TRY … CATCH` 捕获。该现象在单独加载 Babelfish 与四家同时加载时完全一致；由于**尚未与官方未合并的 Babelfish 内核比对**，此处仅如实记录现象，不将其定性为 Babelfish 缺陷或合并引入的回归。

## 与 MySQL 同实例共存 {#coexistence}

在合并研究内核上，`babelfishpg_tds` 与 OpenHalo 18 的 MySQL 扩展在同一个实例中同时运行（`shared_preload_libraries = 'orioledb, pg_tde, babelfishpg_tds, halo_mysql'`）：

- **三端口同时监听**：PostgreSQL（`5432`）、TDS（`1433`）与 MySQL（`3306`）并存运行，T-SQL 测试用例与 MySQL 全套测试（TLS / RSA 下的 `caching_sha2_password` 认证、`COM_STMT_*` 预编译语句、事务语义、PyMySQL、Go `go-sql-driver`、Connector/J 及 `mysqlslap`）全部通过，无新增失败。
- **共用协议扩展框架**：在含 Babelfish 的内核上，MySQL 扩展直接对接 Babelfish 的 `ProtocolExtensionConfig` 外加 2 文件（+36/−5 行）小补丁（追加 `fn_parse_query` 与 `PROTOCOL_EXTENSION_FALLTHROUGH`，见[Babelfish 工作原理](/docs/mssql/architecture/#protocol-interface)），因此 Mimus 2 内核不需要叠加那 12 个文件的协议钩子补丁。
- **TDS 与 MySQL 同实例运行的三条规则**：
  1. **分库隔离**：将 `babelfishpg_tsql.database_name`（如 `mssql`）与 MySQL 目标库设在不同的 PostgreSQL 数据库中。两者都会创建库级 `CREATE CAST`（Babelfish 229 个，MySQL 47 个），且 Babelfish 占用其库内的 `sys` schema（MySQL 的 `sys` 已映射为 `mys_sys`）。
  2. **给 Babelfish 库单配 `md5` HBA 规则（R8）**：`babelfishpg_tds` 不支持 `scram-sha-256` 的 HBA 认证方式，遇到即报 `pg_hba.conf entry specifies unsupported TDS authentication`。需在 `pg_hba.conf` 中为 Babelfish 数据库单独加一条 `md5` 规则；`md5` HBA 规则同样能够校验以 SCRAM 格式存储的口令。
  3. **在 Babelfish 库安装其他扩展时显式写 `SCHEMA public`（R6）**：Babelfish 库的 `search_path` 首位是 `information_schema_tsql`，安装其他扩展时应执行 `CREATE EXTENSION <name> SCHEMA public`。

## 尚未测试的范围 {#unverified}

- **Babelfish JDBC 兼容套件**：上游 1,973 项 JDBC 测试套件**尚未运行**。
- **客户端 TDS 驱动与工具**：.NET（`Microsoft.Data.SqlClient`）、Python（`pytds`、`pyodbc`）、C/C++ ODBC 驱动以及 SQL Server Management Studio（SSMS）**尚未在研究构建上测试**。
- **跨协议调用扩展能力**：从 TDS 客户端通过 T-SQL 语法访问 PostGIS 几何列、`pgvector` / VectorChord 向量索引、Citus 分布式表或 TimescaleDB 超表**尚未测试**。
- **全量扩展重编矩阵**：在 Babelfish 6.2 上仅抽样测试了 11 个扩展（见 [ABI 影响](/docs/mssql/abi/)与[扩展兼容矩阵](/docs/kernel/extensions/)）；`pg_search` 针对 Babelfish 头文件的重编尚未验证。
- **发布构建、高可用与性能**：所有测试均在 EL9 aarch64 的 `--enable-debug --enable-cassert` 构建下完成，尚未测试发布构建吞吐及 Patroni 主备切换时活跃 TDS 连接的表现。
