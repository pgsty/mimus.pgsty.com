---
title: "通过 TDS 创建加密持久表"
description: "由 PG 管理员准备密钥，部署登录用 T-SQL 建密表，再核对主表、索引和大字段的实际存储。"
weight: 42
---

SQL Server 客户端可以用普通 `CREATE TABLE` 在 Mimus 建立加密持久表。数据库管理员先配置密钥和建表默认值，应用随后照常 `INSERT`、`UPDATE` 和 `SELECT`。也可以只在一次部署事务中选择加密。下文的测量来自较早的 Debian 13 amd64 组件镜像 `a3b80a5a99a1` 和 TDS 7.4。相关建表与索引修正均已进入 r4。[核对构建与补丁](/zh/docs/reference/patches/mssql/#tde-increments)

## 在物理库准备密钥 {#prepare}

以下示例使用已初始化的 Babelfish 实例。PG 管理员用 `psql` 连接 **5432 上的物理库 `mimus`**。TDS 客户端连接 **1433 上的逻辑库 `vault`**。假设部署登录 `lab_deploy` 已映射为 `vault` 中有建表权限的用户。实例应预加载 `pg_tde` 和 `babelfishpg_tds`，在物理库的 `public` 模式安装 `pg_tde`。[实例初始化](/zh/docs/mssql/install/) · [登录与模式映射](/zh/docs/mssql/mapping/)

在新实验库中，通过 PG 执行以下语句。先在服务器的 `PGDATA` 外准备 `/var/lib/mimus-keys`，属主为数据库服务账号，权限为 0700。已配好主密钥的库直接使用现有密钥。生产和恢复环境应能取得同一套密钥。[密钥托管与恢复](/zh/docs/tde/keys/#providers)

```sql
CREATE EXTENSION IF NOT EXISTS pg_tde WITH SCHEMA public;
SELECT public.pg_tde_add_database_key_provider_file(
    'lab_file', '/var/lib/mimus-keys/vault.per');
SELECT public.pg_tde_create_key_using_database_key_provider('vault_key', 'lab_file');
SELECT public.pg_tde_set_key_using_database_key_provider('vault_key', 'lab_file');
```

## 用普通 T-SQL 默认建密表 {#defaults}

若业务还用临时表，PG 管理员可让运行连接默认使用 `heap`，只给部署登录指定 `tde_heap` 并强制加密。这些设置在**新物理连接**上生效，使用连接池时需要重建相应连接。

```sql
ALTER DATABASE mimus SET default_table_access_method = heap;
ALTER DATABASE mimus SET pg_tde.enforce_encryption = off;
ALTER ROLE lab_deploy IN DATABASE mimus SET default_table_access_method = tde_heap;
ALTER ROLE lab_deploy IN DATABASE mimus SET pg_tde.enforce_encryption = on;
```

用 `lab_deploy` 重新登录 `vault`，在 TDS 客户端执行以下批次。第一行可核对逻辑库和当前登录的建表默认值。应用登录获得该表的 DML 权限后即可读写，自己的建表默认值可以是 `heap`。

```sql
SELECT DB_NAME(), pg_catalog.current_setting('default_table_access_method');
CREATE TABLE dbo.invoice (id int PRIMARY KEY, ref varchar(100) NOT NULL, body varchar(max));
CREATE UNIQUE INDEX ix_invoice_ref ON dbo.invoice(ref);
INSERT INTO dbo.invoice VALUES (1, 'A001', 'open');
UPDATE dbo.invoice SET body = 'paid' WHERE id = 1;
SELECT body FROM dbo.invoice WHERE ref = 'A001';
```

预期依次读到 `vault`、`tde_heap` 和最终的 `paid`。若要求所有业务持久表都经加密流程创建，把持久表 DDL 权限留给部署登录，只给运行登录所需的 DML 权限。单设 AM 默认值时，有建表权限的登录仍可改选 `heap`。

若整个物理库只需加密建表，PG 管理员可在**数据库级**配置以下两项。新建表默认加密，显式选择 `heap` 会被拒绝。此设置作用于进入该物理库的逻辑库，已有明文表需单独重写。依赖 T-SQL 临时对象的连接需用上面的混合配置。[已有表的转换](/zh/docs/tde/tables/#table) · [临时对象的配置](/zh/docs/mssql/temporary-storage/#settings)

```sql
ALTER DATABASE mimus SET default_table_access_method = tde_heap;
ALTER DATABASE mimus SET pg_tde.enforce_encryption = on;
```

## 在混合库只给一张表选加密 {#per-table}

在默认 `heap`、强制加密关闭的部署连接上，用一个独立事务建立 `dbo.chosen`。在客户端关闭隐式事务，确认没有未结束的事务，把完整脚本作为**一个 TDS 批次**执行。镜像中的同一文件位于 `/usr/mimus-19/share/mimus/examples/tds-encrypted-table.sql`。[下载已验收的建表脚本](/docs/mssql/examples/tds-encrypted-table.sql)

脚本在 `BEGIN TRANSACTION` 之后执行以下一行，通过 TDS 调用 PostgreSQL 配置函数。`'true'` 让选择在本事务内有效，同一事务的其他建表也会继承它。提交或回滚后恢复连接原有默认值。

```sql
SELECT pg_catalog.set_config('default_table_access_method', 'tde_heap', 'true');
```

脚本用 `sys.tables`、`sys.schemas` 定位目标，核对主表、主键索引、唯一索引、TOAST 表及其索引，五项齐全且均已加密才提交。已有事务或隐式事务开启时，入口报 `50000`，调用方仍管理自己的事务。缺少预期成员或发现明文时，脚本回滚并报 `51001`。用于其他表时，要一并调整表名和预期索引。

## 从 PG 核验实际存储 {#verify}

部署完成后，PG 管理员在 `mimus` 中执行下列查询。示例使用 `single-db` 映射，`vault.dbo` 的物理模式为 `dbo`。核验上例的角色默认建表时，把 `dbo.chosen` 换成 `dbo.invoice`。其他映射应先查出物理模式。[查询模式映射](/zh/docs/mssql/mapping/#lookup)

```sql
WITH root AS (
    SELECT oid, reltoastrelid FROM pg_class WHERE oid = 'dbo.chosen'::regclass
), members(kind, oid) AS (
    SELECT 'table', oid FROM root
    UNION ALL SELECT 'toast', reltoastrelid FROM root WHERE reltoastrelid <> 0
    UNION ALL
    SELECT CASE WHEN i.indrelid = r.reltoastrelid THEN 'toast_index'
                WHEN i.indisprimary THEN 'primary_key' ELSE 'index' END, i.indexrelid
    FROM root r JOIN pg_index i ON i.indrelid IN (r.oid, r.reltoastrelid)
)
SELECT m.kind, c.oid::regclass AS relation, a.amname,
       public.pg_tde_is_encrypted(c.oid) AS encrypted
FROM members m JOIN pg_class c ON c.oid = m.oid JOIN pg_am a ON a.oid = c.relam
ORDER BY m.kind;
```

两张示例表都应返回五行，`encrypted` 全为真。主表和 TOAST 的 AM 为 `tde_heap`，三个索引的 AM 为 `btree`。验收时，`dbo.chosen` 中一个 32,018 字节的 `varchar(max)` 实际用了 17 个 TOAST 分块。重启后，新 TDS 连接读回相同摘要，提交的更新也能从下一条连接读到。

## 迁移 SQL Server 的 TDE 脚本 {#sql-server}

SQL Server 用证书或非对称密钥保护数据库加密密钥（DEK），通过 `ALTER DATABASE … SET ENCRYPTION ON` 启用数据库 TDE。迁移到 Mimus 时，改由 PG 管理提供者和主密钥，按物理对象检查加密状态，WAL 加密另行配置。TDS 建表写 `WITH (ENCRYPTION=ON)` 或 `OFF` 会在创建前报错。SQL Server 的证书、DEK 管理命令和 `sys.dm_database_encryption_keys` 均不能用来管理或核验这里的 pg_tde。[Microsoft 的 TDE 说明](https://learn.microsoft.com/en-us/sql/relational-databases/security/encryption/transparent-data-encryption?view=sql-server-ver17) · [Mimus 的 WAL 加密](/zh/docs/tde/keys/#wal)
