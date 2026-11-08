---
title: "SQL 接口设计"
description: "为什么对象能从 SQL 访问，以及每桶 ACL 关系如何工作。"
weight: 40
icon: fa-solid fa-database
---

> [!NOTE]
> `silo_api` 公有 SQL 接口与 `silo_bucket` 桶级 ACL 关系在 MVP 版本中属于**预览（Preview）**功能。

将对象存储在 PostgreSQL 中的一大独特价值，是业务应用可以在同一个 `Read Committed` SQL 事务里同时读写关系表行与 S3 对象。本页说明 `pgsilo` 如何在不破坏底层版本状态机与租户隔离边界的前提下设计这套 SQL 接口。

## 三层 Schema 隔离（`silo`、`silo_api`、`silo_bucket`） {#schema-separation}

早期设计草案曾考虑直接在 `silo` schema 下暴露公有函数。经安全审查后，数据库对象被严格划分为三个 schema：

| Schema | 职责 | 访问控制策略 |
| --- | --- | --- |
| `silo` | 私有存储基表（`buckets`、`objects`、`object_segments`、`sys_files`、`bucket_acl`）与内部 `SECURITY INVOKER` 状态机函数（`commit_version`、`delete_version`、`lock_key`） | 归安装所有者 `silo_owner` 所有；`REVOKE ALL FROM PUBLIC`；严禁向任何业务角色授权 |
| `silo_api` | 11 个公有 `SECURITY DEFINER` 函数（`put_object`、`get_object`、`read_object`、`stat_object`、`list_objects`、`delete_object`、`copy_object`、`create_bucket`、`bucket_info`、`list_buckets`、`drop_bucket`） | 创建时在同一事务内撤销 `PUBLIC` 权限；由管理员按最小权限向业务 SQL 登录角色显式授予 `USAGE` 与具体函数的 `EXECUTE` |
| `silo_bucket` | 随建桶自动生成的每桶 ACL 权限承载关系（`silo_bucket.b_<bucket_id>`） | 不可直接更新的 `security_barrier` 安全屏障视图，承载 `SELECT`、`INSERT`、`UPDATE` 与 `DELETE` 表级授权 |
{.wide}

`silo_api` 公有函数统一返回扁平的 `RETURNS TABLE (...)` 列或 `bytea`，不返回 `silo.*` 内部表的复合类型，因此业务角色完全不需要 `silo` schema 的 `USAGE` 权限。

## 每桶 ACL 关系（`silo_bucket.b_<bucket_id>`） {#per-bucket-acl}

为什么采用 `silo_bucket.b_<bucket_id>` 视图来承载每桶的 SQL 权限？

1. **避免标识符截断与命名冲突**：S3 桶名最长可达 63 字节（内部列最高可容纳 255 字节）且包含 `.` 与 `-`，而 PostgreSQL 标识符上限为 63 字节（`NAMEDATALEN - 1`）。使用不可变的数值主键命名为 `silo_bucket.b_<bucket_id>`，并在受保护的 `silo.bucket_acl` 表中记录 `bucket_id` 到 `relation_oid`（`regclass`）的精确映射，可彻底避免名称截断冲突。
2. **不可更新的 `security_barrier` 视图**：每个 `silo_bucket.b_<bucket_id>` 都是基于 `silo.objects` 与 `silo.buckets` 的连接视图（开启 `security_barrier = true`），且不挂载任何 `INSTEAD OF` 触发器。在视图上授予 `INSERT` 或 `DELETE` 仅作为公有函数内部调用 `has_table_privilege(session_user_oid, relation_oid, priv) IS TRUE` 的权限判据；如果业务角色试图直接对该视图执行 `INSERT`、`UPDATE` 或 `DELETE` 语句，PostgreSQL 会直接报错拒绝，从而无法绕过版本状态机。
3. **删桶重建不残留旧权限**：删除桶时在同一事务内级联删除对应的 `silo_bucket.b_<bucket_id>` 视图与 `silo.bucket_acl` 映射；此后即使重建同名桶，也会分配全新的 `bucket_id` 与全新的空权限视图，不会意外继承旧桶授权。

## 调用者身份（`session_user`）与 `SECURITY DEFINER` 安全硬化 {#security-hardening}

在 `SECURITY DEFINER` 函数内部，`current_user` 与 `current_role` 会变为函数所有者（`silo_owner`）。若用 `current_user` 校验桶权限，任何调用者都会获得所有者全权。

为彻底封堵提权路径，`silo_api` 实施了四重硬化：

- **固定校验 `session_user`**：每个公有函数入口将连接登录者 `session_user` 解析为角色 OID，并显式校验 `has_function_privilege(session_user_oid, '<函数完整签名>'::regprocedure, 'EXECUTE') IS TRUE`。
- **拒绝 `SET ROLE` 与安装所有者调用**：入口检查 `current_setting('role')`，若不为 `'none'`（即处于 `SET ROLE` 状态），或 `session_user` 是安装所有者 `silo_owner` 及其成员角色，一律返回 `SQLSTATE 42501`。普通用户即便自建外层 `SECURITY DEFINER` 包装函数调用 `silo_api`，鉴权主体也依然是最初的 `session_user`。
- **锁定 `search_path`**：所有 `silo_api` 函数固定声明 `SET search_path = pg_catalog, pg_temp`，并对所有表、函数与操作符使用完整的 schema 限定名，防止恶意用户在 `pg_temp` 或 `public` 中创建同名对象劫持执行流。
- **确保 `REVOKE` 在下一条语句立即生效**：PL/pgSQL 缓存计划在单纯调用 `has_table_privilege` 时可能尚未消费 PostgreSQL 系统表缓存失效消息（syscache invalidation）。因此每个 `silo_api` 入口会先动态执行一条 `EXECUTE 'SELECT 1 FROM silo.meta LIMIT 0'`，强制触发当前会话接收最新的权限失效广播，使已提交的 `REVOKE` 在紧接着的下一条语句立即生效。

## 事务隔离约束与桶策略同步 {#transactions-and-policies}

- **写函数强制要求 `Read Committed`**：`put_object`、`delete_object`、`copy_object`、`create_bucket` 与 `drop_bucket` 要求外层事务处于 `Read Committed` 隔离级别。在 `Repeatable Read` 或 `Serializable` 下，等待 `silo.lock_key` 的事务在获锁后仍只能看到加锁前的旧快照，无法感知刚刚提交的最新版本；因此写函数在更高隔离级别下直接返回 `SQLSTATE 0A000`。
- **无死锁风险的 `copy_object`**：`silo_api.copy_object` 先按 `bucket_id` 升序对源桶和目标桶加 `FOR SHARE` 锁，避免交叉复制（`A -> B` 与 `B -> A`）产生桶锁死锁；随后在单个快照中读取源对象正文、元数据与注解，再进入目标键锁原子发布新版本，不在等待目标键锁期间持有源键锁。
- **桶策略同步标志（`policy_ready`）**：S3 前端将桶配置保存在 `.minio.sys/buckets/<bucket>/.metadata.bin` 中，而 SQL 函数读取 `silo.buckets` 上的结构化列（`versioning`、`object_lock`、`default_sse`、`policy_ready`）。每当网关更新 `.metadata.bin` 时，都会在同一个持桶 `FOR UPDATE` 的事务内解码并同步这些结构化列。SQL 写函数仅在 `policy_ready = true` 时放行，严格执行桶默认对象锁定保留期与桶硬配额，并拒绝向启用了默认 SSE 加密的桶写入明文。
