---
title: "用 SQL 操作对象"
description: "用 silo_api 在 PostgreSQL 事务里读写对象。"
weight: 10
icon: fa-solid fa-database
---

> [!NOTE]
> SQL 事务接口（`silo_api`）与 PostgreSQL 原生授权（`silo_bucket`）在 MVP 范围内属于**预览**功能。

本教程在同一个 PostgreSQL 事务中写入发票业务行与附件对象，分别从 SQL 和 S3 验证结果，演示事务回滚，并执行分页列举与分段读取。开始前请先完成[快速上手](/docs/s3/quickstart/)，确保 `silo` 数据库与明文桶 `attachments` 已就绪。

## 创建应用 SQL 角色 {#create-sql-role}

以数据库管理员身份连接 `silo`，创建非特权登录角色 `app_sql` 与业务 schema `app_demo`：

```sql
CREATE ROLE app_sql LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
\password app_sql
CREATE SCHEMA app_demo AUTHORIZATION app_sql;
```

应用角色不需要超级用户权限、不需要加入 `silo_owner`，也不需要直接访问私有 `silo` schema。

随后以安装所有者 `silo_owner` 连接 `silo`，为 `app_sql` 授予所需 `silo_api` 函数的 `EXECUTE` 权限，以及 `attachments` 桶 ACL 关系上的 `SELECT` 和 `INSERT` 权限：

```sql
GRANT USAGE ON SCHEMA silo_api, silo_bucket TO app_sql;
GRANT EXECUTE ON FUNCTION
  silo_api.put_object(text,text,bytea,text,jsonb,boolean,text),
  silo_api.get_object(text,text,uuid),
  silo_api.stat_object(text,text,uuid),
  silo_api.read_object(text,text,bigint,bigint,uuid,bigint),
  silo_api.list_objects(text,text,text,integer)
TO app_sql;
SELECT format('GRANT SELECT, INSERT ON TABLE %I.%I TO %I',
              n.nspname, c.relname, 'app_sql')
FROM silo.bucket_acl AS a
JOIN silo.buckets AS b ON b.id = a.bucket_id
JOIN pg_catalog.pg_class AS c ON c.oid = a.relation_oid
JOIN pg_catalog.pg_namespace AS n ON n.oid = c.relnamespace
WHERE b.name = 'attachments' AND n.nspname = 'silo_bucket' \gexec
```

`psql` 的 `\gexec` 会执行查询生成的 `GRANT` 语句。由于桶在 `silo_bucket` 中的 ACL 关系名与桶名解耦，需由 `silo_owner` 查询 `silo.bucket_acl` 获取。完整的权限映射规则见[授权](/docs/s3/reference/authorization/)。

以 `app_sql` 角色重新登录并创建业务表：

```bash
psql 'host=pg.example.net port=5432 dbname=silo user=app_sql sslmode=verify-full sslrootcert=/path/to/pg-ca.crt' -W
```

```sql
\set ON_ERROR_STOP on
SELECT session_user, current_user;
CREATE TABLE app_demo.invoices (
    invoice_id bigint PRIMARY KEY,
    object_key text NOT NULL,
    object_id bigint NOT NULL,
    object_version uuid,
    amount numeric(12,2) NOT NULL
);
```

`silo_api` 依据登录时的 `session_user` 检查权限，拒绝通过 `SET ROLE` 切换身份。

## 共同提交业务行与对象 {#commit-together}

在 `app_sql` 会话中，在同一个 Read Committed 事务里写入对象并插入关联的发票记录：

```sql
BEGIN ISOLATION LEVEL READ COMMITTED;
WITH written AS (
  SELECT * FROM silo_api.put_object(
    'attachments', 'invoices/1001.txt',
    convert_to('invoice 1001 amount 199.00', 'UTF8'),
    'text/plain', '{"invoice_id":"1001"}'::jsonb
  )
)
INSERT INTO app_demo.invoices
  (invoice_id, object_key, object_id, object_version, amount)
SELECT 1001, 'invoices/1001.txt', object_id, version_id, 199.00
FROM written;
COMMIT;
```

从 SQL 读取已提交的对象正文与元数据：

```sql
SELECT convert_from(
  silo_api.get_object('attachments', 'invoices/1001.txt'), 'UTF8'
);
SELECT i.invoice_id, i.amount, o.object_id, o.version_id, o.size, o.etag
FROM app_demo.invoices AS i
CROSS JOIN LATERAL silo_api.stat_object('attachments', i.object_key) AS o
WHERE i.invoice_id = 1001;
```

再通过 S3 客户端读取同一个对象：

```bash
mcli_pg cat pg-app/attachments/invoices/1001.txt
```

`get_object` 返回 `bytea`；仅在确认内容为合法 UTF-8 文本时才使用 `convert_from`。

## 共同回滚业务行与对象 {#rollback-together}

开启第二个事务，写入对象与发票行后执行 `ROLLBACK`：

```sql
BEGIN ISOLATION LEVEL READ COMMITTED;
WITH written AS (
  SELECT * FROM silo_api.put_object(
    'attachments', 'invoices/1002.txt',
    convert_to('this invoice will be rolled back', 'UTF8'), 'text/plain'
  )
)
INSERT INTO app_demo.invoices
  (invoice_id, object_key, object_id, object_version, amount)
SELECT 1002, 'invoices/1002.txt', object_id, version_id, 299.00
FROM written;
ROLLBACK;
SELECT count(*) FROM app_demo.invoices WHERE invoice_id = 1002;
SELECT count(*) FROM silo_api.list_objects('attachments', 'invoices/1002.txt');
```

两次查询计数均为 `0`，业务行与 S3 对象都会一起回滚。

如果业务需要长期引用不可变的对象正文，请先[开启桶版本控制](/docs/s3/tutorial/versioning/)，并在后续调用 `get_object`、`stat_object` 或 `read_object` 时传入保存的 `version_id`。未开启版本控制的对象在覆盖写入后会直接替换旧正文。

## 分页列举与分段读取 {#paginate-and-stream}

列举 `invoices/` 前缀下的第一页对象：

```sql
SELECT key, size, etag FROM silo_api.list_objects(
  'attachments', 'invoices/', NULL, 100
);
```

读取下一页时，将上一页最后一条记录的 `key` 作为第三个参数（`start_after`）传入。每次调用按 `C` 字节序返回最多 1,000 个当前非删除标记对象。

如需按有界分块读取较大对象、避免单次调用将完整正文读入内存，可开启只读 Repeatable Read 事务并调用 `read_object`：

```sql
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SELECT object_id, version_id, offset_bytes, octet_length(data)
FROM silo_api.read_object('attachments', 'invoices/1001.txt', 0, 8388608);
-- 在同一事务内递增 offset_bytes 继续读取后续分段。
COMMIT;
```

`read_object` 单次调用最多返回 8 MiB（`8388608` 字节）。`REPEATABLE READ` 仅可用于只读事务；通过 `silo_api` 执行写入必须使用 `READ COMMITTED`。

直接 SQL 写入不会触发 S3 桶通知。若需在 SQL 写对象的同时原子发布业务事件，请在同一事务中写入业务 outbox 表，详见[分片上传、对象锁定与 STS](/docs/s3/tutorial/workflows/#sql-outbox) 及 [SQL 接口参考](/docs/s3/reference/sql-api/)。
