---
title: "Babelfish 工作原理"
description: "TDS 监听、T-SQL 解析器、库到 Schema 的映射，以及建立在补丁版 PostgreSQL 内核之上的四个 Babelfish 扩展。"
weight: 10
icon: fa-solid fa-diagram-project
---

Babelfish for PostgreSQL 让 PostgreSQL 服务端在 `1433` 端口接收 Microsoft SQL Server 的表格数据流（TDS）线协议连接，同时继续在 `5432` 端口服务原生 PostgreSQL 连接。它由打过补丁的 PostgreSQL 内核与四个可加载扩展组成。

## 内核补丁与四个扩展 {#components}

与运行在数据库进程外的服务型网关不同，Babelfish 属于**会话型数据库协议**：每条 TDS 客户端连接对应一个 PostgreSQL 后端进程，持有独立的会话状态、事务与 T-SQL 方言语义。其实现分为内核钩子与扩展两部分：

| 组件 | 仓库与范围 | 职责 |
| --- | --- | --- |
| 补丁版 PostgreSQL 内核 | `postgresql_modified_for_babelfish`（`BABEL_6_2_STABLE__PG_18_6`，提交 `6ba0d062`） | 修改 `src/` 下 263 个代码文件与 5 个构建文件（+14,000/−721 行，触及 93 个头文件）；新增 143 个解析/分析/执行/目录钩子、`ProtocolExtensionConfig`、2 个内核 GUC（`babelfishpg_tsql.sql_dialect`、`enable_domain_typmod`）以及用于临时对象的内存 `ENR` 目录 |
| `babelfishpg_tds` | `babelfish_extensions`（必须预加载） | 监听 TCP `1433` 端口，完成 TDS `PRELOGIN`、TLS 与 `LOGIN7` 握手，读取 TDS 报文并将结果集与错误令牌编码回传 |
| `babelfishpg_tsql` | `babelfish_extensions` | 提供基于 ANTLR4 的 `pltsql` 解析器与语言处理器、T-SQL 系统视图（`sys.*`）、目录元数据、系统存储过程及 T-SQL 执行语义 |
| `babelfishpg_common` | `babelfish_extensions` | 定义 SQL Server 数据类型（`sys.varchar`、`sys.nvarchar`、`sys.datetime`、`sys.datetime2`、`sys.datetimeoffset`、`sys.uniqueidentifier`、`sys.tinyint`、`sys.bit`、`sys.sql_variant`、`sys.varbinary` 等）、运算符及隐式类型转换规则 |
| `babelfishpg_money` | `babelfish_extensions` | 实现定点精度货币类型 `sys.money` 与 `sys.smallmoney` |
{.wide}

Babelfish 还依赖 PostgreSQL 标准 contrib 扩展 `uuid-ossp`。四个扩展中只有 `babelfishpg_tds` 需要写进 `shared_preload_libraries`。

## TDS 连接流程与查询处理 {#query-flow}

当 SQL Server 客户端连接 `1433` 端口时，请求按以下步骤处理：

1. **`PRELOGIN` 协商**：`babelfishpg_tds` 与客户端交换连接属性，包括 TDS 协议版本（支持 `TDSv7.0` 至 `TDSv7.4`，由 `babelfishpg_tds.tds_default_protocol_version` 控制）与包大小（`babelfishpg_tds.tds_default_packet_size`，默认 `4096`，范围 `512`–`32767`）。
2. **TLS / SSL 加密**：Babelfish 复用 PostgreSQL 原生 SSL 实现（`postgresql.conf` 中设置 `ssl = on`）。默认情况下（`babelfishpg_tds.tds_ssl_encrypt = false`），登录包始终加密，后续会话按客户端请求协商是否加密；若设 `babelfishpg_tds.tds_ssl_encrypt = true`，则强制全连接加密并拒绝不支持 TLS 的客户端（不支持 `ENCRYPT_CLIENT_CERT` 客户端证书模式）。
3. **`LOGIN7` 认证**：客户端以映射到 PostgreSQL 角色的 SQL Server 登录名完成认证，并固定落入 `babelfishpg_tsql.database_name` 指定的 PostgreSQL 数据库（默认 `babelfish_db`）。由于 `babelfishpg_tds` 不支持 `scram-sha-256` HBA 规则，`pg_hba.conf` 必须为该数据库配置 `md5`（或 `password`）规则。
4. **T-SQL 解析与执行**：TDS 会话将 `babelfishpg_tsql.sql_dialect` 设为 `'tsql'`。客户端发来的 T-SQL 批处理经 `raw_parser_hook` 交给 `babelfishpg_tsql` 中的 `pltsql` 解析器；分析阶段通过钩子接管标识符截断、排序规则查找、数据类型优先级（`determine_datatype_precedence_hook`）、隐式转换路径（`find_coercion_pathway_hook`）和函数重载解析（`func_select_candidate_hook`），随后交由 PostgreSQL 优化器与执行器运行，最后由 `babelfishpg_tds` 将元组序列化为 TDS 令牌流。

## 数据库、Schema 与迁移模式 {#migration-modes}

所有 TDS 连接都进入同一个 PostgreSQL 数据库（`babelfishpg_tsql.database_name`）。Babelfish 在该库内创建 `sys`、`information_schema_tsql` 以及模拟的 SQL Server 系统库 `master` 和 `tempdb`（与 SQL Server 不同，重启实例不会重建 `tempdb`）。

在执行 `CALL sys.initialize_babelfish('<owner>')` 初始化之前，通过 `babelfishpg_tsql.migration_mode` 选择 SQL Server 用户数据库到 PostgreSQL Schema 的映射方式（初始化后不可更改）：

| 迁移模式 | SQL Server 用户库数量 | 到 PostgreSQL Schema 的映射 | 适用场景 |
| --- | --- | --- | --- |
| `single-db`（上游默认） | 单个用户数据库 | T-SQL `<schema>` 直接映射为同名 PostgreSQL Schema（`dbo.t1` → `dbo.t1`） | 只迁移单个 SQL Server 库，或计划后续进一步迁移为原生 PostgreSQL 应用 |
| `multi-db`（Pigsty 模板默认） | 多个用户数据库（支持 `CREATE DATABASE`、`USE <db>` 与跨库关联） | T-SQL `<db>.<schema>` 映射为 PostgreSQL Schema `<db>_<schema>`（`mydb.dbo.t1` → `mydb_dbo.t1`） | 合并多个 SQL Server 数据库，或应用存在跨库查询 |
{.wide}

`postgresql.conf` 中的核心配置参数：

| 参数名 | 默认值 | 说明 |
| --- | --- | --- |
| `babelfishpg_tds.port` | `1433` | TDS 协议监听端口（`1`–`65535`） |
| `babelfishpg_tds.listen_addresses` | `localhost` / `*` | TDS 监听的 IP 地址或主机名 |
| `babelfishpg_tds.tds_ssl_encrypt` | `false` | 是否强制对整条 TDS 会话启用 TLS 加密 |
| `babelfishpg_tds.tds_default_packet_size` | `4096` | 默认 TDS 包字节数（`512`–`32767`） |
| `babelfishpg_tsql.database_name` | `babelfish_db` | 承载 Babelfish 环境的 PostgreSQL 数据库名 |
| `babelfishpg_tsql.migration_mode` | `single-db` | `single-db` 或 `multi-db`；`sys.initialize_babelfish` 后不可修改 |
| `babelfishpg_tsql.server_collation_name` | `sql_latin1_general_cp1_ci_as` | 实例默认排序规则；初始化后不可修改 |
| `babelfishpg_tsql.default_locale` | `en_US` | 新建排序规则时的默认区域设置；初始化后不可修改 |
{.wide}

## 在 Babelfish 协议接口上运行 MySQL {#protocol-interface}

Babelfish 内核补丁自带一套协议扩展框架（`src/include/libpq/libpq-be.h` 中的 `ProtocolExtensionConfig`，通过 `listen_init_hook` 与 `listen_add_socket()` 注册）。由于它与 12 个文件的 [Mimus 协议钩子](/docs/kernel/protocol-hook/)解决的是同一个连接接管问题，直接合并两套补丁会在 6 个文件上产生 11 处冲突（包括同名头文件 `protocol_extension.h` 与同名结构体 `ProtocolExtensionConfig`）。

因此在包含 Babelfish 的内核（统一研究底座及规划中的 **Mimus 2**）上，Mimus 不再打那 12 个文件的补丁，而是通过一个 2 文件（+36/−5 行）的内核小补丁（`babelfish-6.2-mysql-delta.patch`）和约 300 行的编译期适配层（`HALO_BABELFISH_API`），让 MySQL 扩展（`aux_mysql`）直接运行在 Babelfish 的 `ProtocolExtensionConfig` 之上：

1. **按连接协议分派解析入口（`fn_parse_query`）**：Babelfish 原有的 `raw_parser_hook` 只在 `babelfishpg_tsql.sql_dialect = 'tsql'` 时生效，而该开关在内核 49 个文件的 198 处用于控制 T-SQL 行为，MySQL 会话不能借用。小补丁在 `ProtocolExtensionConfig` 结构体末尾追加 `fn_parse_query`（不影响 `babelfishpg_tds` 的按位置初始化），由 `pg_parse_client_query()` 将 `3306` 端口上的客户端顶层查询直接交给 MySQL 解析器。
2. **命令循环回落（`PROTOCOL_EXTENSION_FALLTHROUGH`）**：Babelfish 的 `fn_process_command` 一旦设置就会接管每条命令，而 `postgres.c` 的 `exec_simple_query` 是 `static` 函数。小补丁允许 `fn_process_command` 返回 `PROTOCOL_EXTENSION_FALLTHROUGH`，把 `COM_QUERY` 交回 PostgreSQL 主循环执行，其余 `COM_*` 命令仍由扩展处理。

借助这两处小改动，`babelfishpg_tds`（`1433` 端口）与 `aux_mysql`（`3306` 端口）即可在同一个实例中共用 `ProtocolExtensionConfig` 并存运行（见[研究结果](/docs/mssql/status/#coexistence)）。

## 用 Pigsty 试用 {#try-with-pigsty}

虽然 Babelfish 计划进入 **Mimus 2** 而非 Mimus 1（见 [ABI 影响](/docs/mssql/abi/)），[Pigsty](https://pigsty.cc/docs/pgsql/kernel/babelfish/) 已经为 EL 8/9/10、Debian 12/13 与 Ubuntu 22/24/26（`x86_64` 与 `aarch64`）打包了兼容 PostgreSQL 17 和 18 的 Babelfish 软件包，并提供开箱即用的 `mssql` 配置模板：

```bash
./configure -c mssql
./deploy.yml
sqlcmd -S <ip>,1433 -U <user> -P <password> -d mssql
```

`mssql` 模板默认使用 `pg_version: 17`，在 `mssql` 数据库中将 `babelfishpg_tsql.migration_mode` 设为 `'multi-db'` 并配置 `md5` HBA 规则；如需使用 PostgreSQL 18 内核，可在执行 `./deploy.yml` 前将清单中的 `pg_version` 改为 `18`。更详细的上游功能说明见 [Babelfish 官方网站](https://babelfishpg.org/)与 [Babelfish GitHub Wiki](https://github.com/babelfish-for-postgresql/babelfish-for-postgresql/wiki)。

## 来源与署名 {#source}

本页关于软件架构、TDS 协议与配置参数的说明整理并改编自 Babelfish 项目网站文档（`babelfish-for-postgresql/babelfish_project_website`，提交 `f468c5ed`），© Babelfish for PostgreSQL contributors，采用 Apache-2.0 许可证（上游网站 README 致谢章节另记有 BSD-3-Clause 声明）。协议接口合流与 Pigsty 部署章节来自 2026 年 11 月的 Mimus 统一底座研究及 Pigsty 文档（CC BY 4.0）。
