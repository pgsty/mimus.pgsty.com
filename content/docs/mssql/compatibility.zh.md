---
title: "兼容性"
description: "Babelfish 的 T-SQL 与 TDS 兼容模型、逃生舱配置、PostgreSQL 互操作规则，以及 Mimus 研究构建确认的边界。"
weight: 20
icon: fa-solid fa-list-check
---

Babelfish 在 PostgreSQL 内实现了 SQL Server 数据库引擎的线协议（TDS `7.0`–`7.4`）与 T-SQL 语言。本页不重复罗列上游的逐条语法清单，而是概括其兼容范围、与 Microsoft SQL Server 的核心行为差异、逃生舱（escape hatches）与双协议互操作规则，以及 Mimus 研究构建实测确认的边界。

## Babelfish 兼容范围 {#scope}

- **支持范围（SQL Server 数据库引擎）**：TDS 连接（`sqlcmd`、SSMS、各类 TDS 驱动）、T-SQL DDL 与 DML、`pltsql` 存储过程与函数、`AFTER` 与 `INSTEAD OF` 触发器、`IDENTITY` 自增列、`@table` 表变量与 `#temp` 临时表、游标、SQL Server 数据类型（`sys.*`）、系统目录视图（`sys.tables`、`sys.columns`、`sys.objects`、`sys.databases`、`sys.indexes`、`sys.server_principals` 等）以及固定服务器/数据库角色（`sysadmin`、`dbcreator`、`securityadmin`、`db_owner`、`db_datareader`、`db_datawriter`、`db_accessadmin`、`db_securityadmin`）。
- **不在范围内**：数据库引擎之外的 SQL Server 组件（SSIS、SSRS、SSAS）、公共语言运行时（`CREATE ASSEMBLY` 与 CLR 例程）、`bcp` 与 `BULK INSERT` 批量页写入接口、包含数据库（contained databases）、登录触发器与 DDL 触发器、SQL Server 原生加密语法（`CREATE DATABASE ENCRYPTION KEY` / `ENCRYPTBYKEY`）以及 SQL Server `.bak` 物理备份格式。

各版本的详细 T-SQL 语法与系统视图支持列表请查阅上游 [Babelfish GitHub Wiki](https://github.com/babelfish-for-postgresql/babelfish-for-postgresql/wiki) 与[发行说明](https://github.com/babelfish-for-postgresql/babelfish-for-postgresql/releases)。

## 与 SQL Server 的主要行为差异 {#differences}

由于 Babelfish 底层直接运行在 PostgreSQL 的存储与事务引擎之上，以下行为与 SQL Server 存在机制性差异：

| 领域 | SQL Server 标准行为 | PostgreSQL 上的 Babelfish 行为 |
| --- | --- | --- |
| 并发控制与隔离级别 | 默认 `READ COMMITTED` 基于锁（除非开启 `READ_COMMITTED_SNAPSHOT`）；`READ UNCOMMITTED` 允许脏读 | 始终使用 PostgreSQL MVCC（读不阻塞写）；`READ UNCOMMITTED` 映射为 `READ COMMITTED`，SQL Server 的 `SNAPSHOT` 映射为 PostgreSQL 的 `REPEATABLE READ` |
| 聚簇索引与文件组 | `CLUSTERED` 决定表的物理存储顺序；`ON <filegroup>`、`TEXTIMAGE_ON`、`FILLFACTOR`、`SPARSE` 控制物理布局 | 表默认使用 PostgreSQL 堆表（heap）存储；当对应逃生舱设为 `ignore` 时，`CLUSTERED`、`NONCLUSTERED`、`FILLFACTOR`、`SPARSE` 与文件组子句被接受并忽略 |
| 标识符长度上限 | 最长 128 个字符 | PostgreSQL 标识符上限为 63 字节；Babelfish 对超长名称及索引名截断并拼接 32 字符 MD5 哈希（T-SQL 侧透明，PostgreSQL 侧可见哈希名） |
| 标识符大小写敏感性 | 随排序规则可配（默认大小写不敏感） | 标识符始终大小写不敏感（`MyTable` 与 `MYTABLE` 指向同一对象） |
| `IDENTITY` 与 `SEQUENCE` 的 `NUMERIC` / `DECIMAL` 精度 | 最高 38 位精度 | 底层使用 PostgreSQL `bigint` 序列，最高支持 19 位精度 |
| 存储过程与函数参数个数 | 最多 2,100 个参数 | 最多 100 个参数（PostgreSQL 限制） |
| `datetime` 小数秒舍入 | 按 `.000`、`.003`、`.007` 的 3 毫秒步长舍入 | 支持 6 位微秒精度，不做 3 毫秒步长舍入 |
| `NEWSEQUENTIALID()` | 生成单调递增的 GUID | 与 `NEWID()` 一样生成随机 UUID，不保证递增顺序 |
{.wide}

## 逃生舱（Escape hatches） {#escape-hatches}

迁移脚本中常包含在 PostgreSQL 下无实际对应功能的 SQL Server 子句（如文件组、聚簇索引关键字、查询提示）。Babelfish 提供**逃生舱**参数（`babelfishpg_tsql.escape_hatch_*`）来控制遇到此类语法时是报错（`strict`）还是忽略并继续执行（`ignore`）。

可在 TDS 端口调用 `sp_babelfish_configure` 查看或修改逃生舱配置（加 `'server'` 参数可持久化到整个集群）：

```sql
-- 在当前会话中忽略所有支持逃生舱的未实现语法错误
EXEC sp_babelfish_configure '%', 'ignore';

-- 在集群级别持久化某一项逃生舱设置
EXEC sp_babelfish_configure 'escape_hatch_nocheck_existing_constraint', 'ignore', 'server';
```

常用逃生舱参数及其默认值：

| 逃生舱参数 | 默认值 | 控制的语法范围 |
| --- | --- | --- |
| `babelfishpg_tsql.escape_hatch_storage_options` | `ignore` | DDL 中的 `ON <filegroup>`、`TEXTIMAGE_ON`、`FILESTREAM_ON`、`SORT_IN_TEMPDB`、`DROP_EXISTING`、`ONLINE` |
| `babelfishpg_tsql.escape_hatch_index_clustering` | `ignore` | 索引及 `PRIMARY KEY` / `UNIQUE` 约束上的 `CLUSTERED` 与 `NONCLUSTERED` 关键字 |
| `babelfishpg_tsql.escape_hatch_index_columnstore` | `strict` | `COLUMNSTORE` 列存索引子句（设为 `ignore` 时改为创建普通 B-tree 索引） |
| `babelfishpg_tsql.escape_hatch_table_hints` | `ignore` | `WITH (...)` 表提示 |
| `babelfishpg_tsql.escape_hatch_join_hints` | `ignore` | `LOOP`、`HASH`、`MERGE`、`REMOTE` 等连接提示 |
| `babelfishpg_tsql.escape_hatch_query_hints` | `ignore` | `OPTION (...)` 查询提示 |
| `babelfishpg_tsql.escape_hatch_schemabinding_*` | `ignore` | 函数、存储过程、触发器与视图上的 `WITH SCHEMABINDING` 子句 |
| `babelfishpg_tsql.escape_hatch_nocheck_add_constraint` | `strict` | 新增约束时的 `WITH CHECK` / `WITH NOCHECK` 子句 |
| `babelfishpg_tsql.escape_hatch_nocheck_existing_constraint` | `strict` | 启用或禁用已有 `FOREIGN KEY` 与 `CHECK` 约束 |
| `babelfishpg_tsql.escape_hatch_rowversion` | `strict` | `ROWVERSION` 与 `TIMESTAMP` 数据类型列 |
{.wide}

## T-SQL 与 PostgreSQL 互操作规则 {#interoperability}

由于 Babelfish 库本身就是一个 PostgreSQL 数据库，应用既可以从 TDS 端口（`1433`）访问，也可以从 PostgreSQL 端口（`5432`）访问。混用两种方言时需遵守以下规则：

- **需要跨协议访问的对象统一在 T-SQL 中创建**：通过 TDS 连接建出的表和对象，用同一账号从 PostgreSQL 端口连接时会自动具备一致的访问权限；反过来在 PostgreSQL 会话中直接创建的对象，不保证在 T-SQL 下可见或具备正确的权限元数据。
- **注意 `multi-db` 下的 Schema 名称与哈希标识符**：在 `multi-db` 模式下，T-SQL 表 `sales.dbo.orders` 在 PostgreSQL 侧位于 `sales_dbo` Schema 下（`sales_dbo.orders`）。索引名及超过 63 字节的标识符在 PostgreSQL 侧带有 32 字符的 MD5 哈希后缀。
- **严禁从 PostgreSQL 侧修改 Babelfish 角色或权限**：Babelfish 会创建并托管一系列 PostgreSQL 角色（`sysadmin`、`master_dbo`、`<db>_db_owner`、`<db>_dbo`、`bbf_role_admin` 等）来实现 SQL Server 权限模型。从 PostgreSQL 会话对这些角色或 Babelfish 对象执行 `ALTER ROLE`、`GRANT` 或 `REVOKE` 会破坏权限一致性并导致后续升级失败。
- **事务错误处理取决于连接端口**：在 TDS 连接上，约束冲突等运行时错误默认只回滚出错的单条语句并保持事务开启；而在 PostgreSQL 连接上（即使调用的是 T-SQL 存储过程），始终遵循 PostgreSQL 事务语义，出错后整个事务块进入中止状态。
- **多结果集与默认排序规则**：T-SQL 存储过程可通过 TDS 返回多个结果集，而 PostgreSQL 协议只返回第一个结果集。T-SQL 字符串比较默认采用大小写不敏感的服务器排序规则（`sql_latin1_general_cp1_ci_as`），而在原生 PostgreSQL 会话中默认区分大小写。

## Mimus 研究构建确认的结论 {#mimus-research}

2026-11-07，Mimus 统一底座研究在 PostgreSQL 18.6（EL9 aarch64，`--enable-debug --enable-cassert`）上实测了 Babelfish 6.2（完整数据见[研究结果](/docs/mssql/status/)）：

- **已验证通过**：TDS `PRELOGIN` 与 `LOGIN7` 登录；`heap`、`tde_heap`（`pg_tde`）与 `orioledb` 三种引擎上的 T-SQL `AFTER` 及 `INSTEAD OF` 触发器；`tde_heap` 上的 T-SQL 加密建表（`CREATE TABLE`、`SELECT … INTO`、`TRUNCATE`）；默认 AM 为 `heap` 时的 `IDENTITY`、`@table` 表变量与 `#temp` 临时表；以及在同一实例中同时开启 TDS（`1433`）与 MySQL（`3306`）两个协议端口（需分库并为 Babelfish 库单配 `md5` HBA 规则）。
- **已确认的限制**：
  - `babelfishpg_tds` 拒绝 `scram-sha-256` HBA 规则，`pg_hba.conf` 中必须为 Babelfish 库配置 `md5` 规则。
  - Babelfish 库的 `default_table_access_method` 必须保持 `heap`，否则 `@table` 表变量与 `#temp` 临时表所在的内存目录 `ENR` 会因不支持非 heap 访问方法而报错（`OID 2601 in ENR`，**R5**）。
  - 预加载和初始化 Babelfish 分别会使集群的 2 项和 9 项官方 PostgreSQL 角色管理回归用例出现差异（`privileges`、`create_role` 等）。
  - 在一个 `TRY … CATCH` 用例中，向 `IDENTITY` 列显式插入值触发的错误未被 `CATCH` 捕获（单模式与共存模式下表现一致，尚未与官方未合并的 Babelfish 内核比对）。
- **尚未测试**：Babelfish 上游的 1,973 项 JDBC 套件、.NET 与 Python TDS 驱动，以及从 TDS 客户端跨协议访问 PostgreSQL 扩展（PostGIS、`pgvector`、VectorChord、Citus、TimescaleDB）**均未运行**。

## 来源与署名 {#source}

本页中的 SQL Server 行为差异表、逃生舱参数表及 PostgreSQL 互操作指南整理并改编自 Babelfish 项目网站文档（`babelfish-for-postgresql/babelfish_project_website`，提交 `f468c5ed`），© Babelfish for PostgreSQL contributors，采用 Apache-2.0 许可证（上游网站 README 致谢章节另记有 BSD-3-Clause 声明）。研究验证结论来自 2026 年 11 月的 Mimus 统一底座研究（CC BY 4.0）。
