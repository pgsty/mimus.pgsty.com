---
title: "数据库、模式与角色"
description: "查明 T-SQL 逻辑名对应的 PostgreSQL 对象，并从正确的端点管理登录名与用户。"
weight: 30
aliases: [/docs/mssql/architecture/]
---

## 初始化前选择映射模式 {#modes}

一个 PostgreSQL 集群初始化一个 Babelfish 物理库，由 `babelfishpg_tsql.database_name` 指定。所有 TDS 连接都进入这个物理库，登录报文与 T-SQL 的 `USE` 决定当前逻辑库。因此 HBA 和 `psql -d` 填 `wire`，驱动填 `master` 或 `sales` 等用户逻辑库。

| TDS 端名称 | `single-db` 下的 PG 模式 | `multi-db` 下的 PG 模式 |
| --- | --- | --- |
| `master.dbo` | `master_dbo` | `master_dbo` |
| `tempdb.dbo` / `msdb.dbo` | `tempdb_dbo` / `msdb_dbo` | `tempdb_dbo` / `msdb_dbo` |
| `sales.dbo` | `dbo` | `sales_dbo` |
| `sales.billing` | `billing` | `sales_billing` |

`single-db` 除内置库外允许一个用户逻辑库。如果多个用户逻辑库要在一个物理库内各自保有命名空间，选 `multi-db`。两种模式均已在各自的空实例中初始化，FreeTDS 在两边都能建立 `sales.dbo.orders` 并读回一行。初始化后修改参数，已有名称与元数据仍按旧布局组织。要换布局，应初始化新目标，再迁入应用对象和数据。

## 从 PostgreSQL 查找物理名称 {#lookup}

在 TDS 端，`dbo.mimus_probe` 是相对于当前逻辑库的两段名，`master.dbo.mimus_probe` 则指定了库、模式和对象。在 PG 原生端应连接 `wire`，并限定物理模式名。共享模式有特殊规则，例如 T-SQL 的 `INFORMATION_SCHEMA` 映射到 `information_schema_tsql`。过长的物理标识符可能被截短并附加散列。编写原生报表或授权语句时，可先查映射目录。[上游模式与用户映射实现](https://github.com/babelfish-for-postgresql/babelfish_extensions/blob/a6e79da1b28c72e4801abbc9b58f946c10fcb6f9/contrib/babelfishpg_tsql/src/multidb.c)

在原生 `psql` 中，以 `postgres` 连接已初始化的 `wire`，以下查询返回 `master | dbo | master_dbo`。替换过滤条件即可查用户模式。

```sql
SELECT d.name AS logical_db, n.orig_name AS logical_schema, n.nspname AS pg_schema
FROM sys.babelfish_namespace_ext AS n JOIN sys.babelfish_sysdatabases AS d USING (dbid)
WHERE n.orig_name = 'dbo' AND d.name = 'master';
```

## 区分登录名和数据库用户 {#roles}

服务器登录名用于认证连接，逻辑数据库用户决定可以在库内获得哪些权限。通过 TDS 执行 `CREATE LOGIN`、`CREATE USER … FOR LOGIN`、角色授权和 `ALTER LOGIN` 或 `DROP LOGIN`。按业务需要向库内用户授予模式和对象权限。`sys.server_principals` 与 `sys.database_principals` 可分别查看这两层身份。原生 PG 角色用 PG 工具管理。

初始化过程检查物理库属主，并占用若干集群级角色，包括 `sysadmin`、`bbf_role_admin` 及内置逻辑库的 guest 角色。采用同一 TDS 扩展的前序 PG19 集成构建已验证，初始化前后均可正常管理原生超级用户，在业务物理库和 `postgres` 库均可操作。从这两个库用 PG 原生 `DROP ROLE` 删除真正的 TDS 登录都会被拒绝。Mimus 按实际 guest 成员关系识别登录角色，原生超级用户的隐含权限不会导致误判。独立应用可以另建 PG 数据库，但角色仍是集群共享对象。[上游角色及属主目录](https://github.com/babelfish-for-postgresql/babelfish_extensions/blob/a6e79da1b28c72e4801abbc9b58f946c10fcb6f9/contrib/babelfishpg_tsql/sql/ownership.sql)
