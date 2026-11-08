---
title: "授权"
description: "IAM 策略与 PostgreSQL 原生授权，以及二者如何组合。"
weight: 40
icon: fa-solid fa-user-lock
---

> [!NOTE]
> S3 IAM 用户、策略与服务账号属于 `pgsilo` 核心 MVP 范围；SQL 应用角色授权（`silo_api` / `silo_bucket`）与 S3 + PostgreSQL 联合授权（`iam_and_pg` 模式）在 MVP 版本中属于**预览（Preview）**功能。

`pgsilo` 严格区分三类身份：

1. **数据库所有者（`silo_owner`）**：`silo server` 网关通过 `SILO_PG_DSN` 连接使用的可信普通数据库所有者角色。
2. **SQL 应用登录角色（如 `app_sql`）**：调用 `silo_api` 公有函数的独立非特权数据库角色。
3. **S3 身份**：S3 根账号、IAM 用户、服务账号与 STS 临时会话。

切勿让业务应用或 S3 映射使用安装所有者（`silo_owner`）或 PostgreSQL 超级用户连接。

## SQL 应用权限 {#sql-privileges}

数据库管理员先为 SQL 调用方创建独立的非特权登录角色：

```sql
CREATE ROLE app_sql LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
  NOREPLICATION NOBYPASSRLS;
\password app_sql
```

随后由安装所有者（`silo_owner`）授予 schema `USAGE`、函数 `EXECUTE` 及 `silo_bucket` 中目标桶 ACL 关系的表权限：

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
FROM silo.bucket_acl a
JOIN silo.buckets b ON b.id = a.bucket_id
JOIN pg_catalog.pg_class c ON c.oid = a.relation_oid
JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
WHERE b.name = 'attachments' AND n.nspname = 'silo_bucket'
\gexec
```

| SQL 操作 | 所需桶 ACL 关系权限 |
| --- | --- |
| `stat_object`、`get_object`、`read_object`、`list_objects` | `SELECT` |
| `put_object`（含无条件覆盖） | `INSERT` |
| 带条件的 `put_object`、`copy_object`、`delete_object` | 原操作权限加 `SELECT` |
| `copy_object` | 源桶 `SELECT` 与目标桶 `INSERT` |
| `delete_object`、`drop_bucket` | `DELETE`（`drop_bucket` 还要求桶为空） |
| `bucket_info`、`list_buckets` | `SELECT`、`INSERT`、`DELETE` 中至少一项 |
| `create_bucket` | `silo_api.create_bucket(text, text)` 的 `EXECUTE` 权限 |
{.wide}

应用必须直接以 `app_sql` 建立连接（函数校验 `session_user`，拒绝 `SET ROLE`）。桶删除后重建同名桶会生成新的 `silo_bucket` ACL 关系，需重新执行 `GRANT`。

## 联合授权（`iam_and_pg`） {#joint-authorization}

默认的 `iam` 模式仅按 S3 IAM 与桶策略判定权限。可选的 `iam_and_pg` 模式要求 **S3 IAM 策略与所绑定 PostgreSQL 角色的 `silo_bucket` 权限同时通过**：

- IAM 显式 `Deny`、服务账号策略限制及 STS 会话策略限制始终生效；PostgreSQL 的 `GRANT` 授权绝不会覆盖 IAM 的拒绝结果。
- 授权模式保存在共享数据库中（通过 `silo.set_native_auth_mode` 设置），对连接该库的所有网关生效。
- 在 `iam_and_pg` 模式下，匿名 S3 请求没有可绑定的数据库角色，会被直接拒绝。

绑定的 PostgreSQL 角色必须是独立的普通角色（仅用于 S3 映射时建议使用 `NOLOGIN` 角色），且**禁止**具备以下属性或权限：

- `SUPERUSER`、`CREATEDB`、`CREATEROLE`、`REPLICATION` 或 `BYPASSRLS`
- 继承安装所有者（`silo_owner`）、schema 所有者、`pg_read_all_data` 或 `pg_write_all_data`
- 访问私有 `silo` schema
- 拥有 `silo_api` 函数的 `WITH GRANT OPTION` 或 `silo_api` / `silo_bucket` 的 `CREATE` 权限

## 启用 `iam_and_pg` 模式 {#enabling-joint-auth}

创建普通 IAM 用户 `app-s3` 并完成上述 `app_sql` 桶授权后，先为 S3 根账号创建独立的 `NOLOGIN` 角色，再由 `silo_owner` 在同一事务中完成绑定并切换模式：

```sql
CREATE ROLE silo_native_root NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
  NOREPLICATION NOBYPASSRLS;
```

```sql
BEGIN;
GRANT USAGE ON SCHEMA silo_bucket TO silo_native_root;

SELECT format('GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE %I.%I TO %I',
              n.nspname, c.relname, 'silo_native_root')
FROM silo.bucket_acl a
JOIN silo.buckets b ON b.id = a.bucket_id
JOIN pg_catalog.pg_class c ON c.oid = a.relation_oid
JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
WHERE b.name = 'attachments' AND n.nspname = 'silo_bucket'
\gexec

SELECT silo.bind_native_root('silo_native_root'::regrole);
SELECT silo.bind_native_principal('iam:app-s3', 'app_sql'::regrole);
SELECT silo.set_native_auth_mode('iam_and_pg');
COMMIT;
```

切换生产系统前，请确认所有需要访问的根账号、IAM 用户及目标桶均已完成角色绑定与表授权。

## S3 操作到 PostgreSQL 权限的映射 {#privilege-mapping}

| S3 操作类别 | `iam_and_pg` 模式下所需的 PostgreSQL 权限 |
| --- | --- |
| 对象 `GET`/`HEAD`、版本读取、列表、标签/保留期/桶配置读取 | 桶 ACL 关系的 `SELECT` |
| 对象 `PUT`、标签写入、保留期/法务保留设置、注解 `PUT` | 桶 ACL 关系的 `INSERT` |
| 对象/版本 `DELETE`、`AbortMultipartUpload`、注解 `DELETE` | 桶 ACL 关系的 `DELETE` |
| 桶配置变更、治理保留绕过（bypass） | 桶 ACL 关系的 `UPDATE`（外加具体操作自身所需权限） |
| `DeleteBucket`、`ForceDeleteBucket` | 桶 ACL 关系的 `DELETE` 与 `UPDATE` |
| `CreateBucket` | `silo_api.create_bucket(text, text)` 的 `EXECUTE` |
| 条件写入/删除及携带 `x-amz-object-if-match` 的注解写删 | 原操作权限加桶 ACL 关系的 `SELECT` |
| `CopyObject` | 源桶 `SELECT` 与目标桶 `INSERT`（复制注解时还需对应注解 IAM 动作） |
{.wide}

服务账号与 STS 临时凭据复用其父 IAM 用户的 PostgreSQL 角色绑定，同时继续受各自的 IAM 与会话策略限制。

## 撤销绑定与恢复默认模式 {#revocation}

安装所有者（`silo_owner`）可通过以下私有管理函数解绑身份或切回 `iam` 模式：

```sql
SELECT silo.unbind_native_principal('iam:app-s3');
-- 解绑根账号映射：
-- SELECT silo.unbind_native_principal('root:');

-- 恢复仅按 IAM 判定的默认 S3 授权模式：
SELECT silo.set_native_auth_mode('iam');
```

绑定记录同时保存 PostgreSQL 角色 OID 与 IAM 用户代际（generation）。删除并重建同名数据库角色或 IAM 用户后，必须重新执行 `silo.bind_native_principal`。将 S3 切回 `iam` 模式不会放宽 `silo_api` SQL 函数的权限检查。
