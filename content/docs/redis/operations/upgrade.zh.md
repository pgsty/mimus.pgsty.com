---
title: "升级与恢复"
description: "扩展升级，以及用 PostgreSQL 工具备份与恢复。"
weight: 40
icon: fa-solid fa-arrow-up-right-dots
---

`pgredis` 将目录 schema 与持久化数据全部存储在 PostgreSQL 18 内部。扩展升级通过 `ALTER EXTENSION` 完成，后台过期清理运行在 PostgreSQL 后台 worker 中，备份与恢复则直接使用标准的 PostgreSQL 物理或逻辑备份工具。

## 扩展升级 {#upgrade}

扩展内置从 `0.1` 到 `0.54` 的顺序 SQL 迁移脚本（`extension/pg_redis--*.sql`）。将现有数据库升级到当前 `0.54` schema（ABI `3`）的步骤如下：

{.steps}
1. ### 安装更新后的二进制与扩展文件

   在 PostgreSQL 主机上安装配套的 `pgredis` 网关二进制、`pg_redis.so` 动态库、`pg_redis.control` 以及 `pg_redis--*.sql` 脚本。替换已加载的 `pg_redis.so` 之前先停止 PostgreSQL 实例，替换完成后重启 PostgreSQL 与新版网关。

2. ### 在 PostgreSQL 中执行目录升级

   连接每个安装了 `pg_redis` 的数据库，以扩展管理员身份执行升级：

   ```sql
   ALTER EXTENSION pg_redis UPDATE TO '0.54';
   SELECT extversion FROM pg_extension WHERE extname = 'pg_redis';
   SELECT redis._abi_version();
   ```

   确认 `extversion` 为 `0.54`，且 `redis._abi_version()` 返回 `3`。

3. ### 从早期版本升级时的前置核对

   有两个迁移步骤不会自动覆盖存在歧义的目录状态：
   - **`0.49 → 0.50`（`redis._acl_service`）：** 若已绑定的 ACL 服务角色在 `pg_roles` 中已被删除或重命名，导致旧表的 `role_oid` 与 `role_name` 不一致，迁移会抛出 SQLSTATE `55000`（`ACL service bindings require explicit reconciliation before update to 0.50`）。需由管理员清理或修正旧绑定后再重试。
   - **`0.50 → 0.51`（`stream_group_ready` 触发器）：** 迁移在补充 `WHEN (OLD.kind='x')` 过滤条件前会校验 `redis._stream_group_ready()` 函数体的 SHA-256 哈希；若触发器或函数曾被手工改动，同样会返回 `55000` 以避免静默覆盖。

## 后台维护 worker {#maintenance}

虽然读取路径会即时过滤已过期键（`expires_at <= clock_timestamp()`），但物理删除过期键行与回收失效会话租约由 `pg_redis` 后台 worker 周期性执行。在 `postgresql.conf` 中启用该 worker：

```ini
shared_preload_libraries = 'pg_redis'
pg_redis.maintenance_database = 'postgres'
pg_redis.maintenance_role = 'postgres'
```

修改 `shared_preload_libraries` 后需重启 PostgreSQL。后台 worker 会定期清理 `redis._keyspace` 中的已过期行，回收 `_pubsub_session`、`_blocked`、`_transaction_session` 与 `_acl_session` 中的过期租约，并整理 tracking 与变更计数表。`DEBUG SET-ACTIVE-EXPIRE 0` 与 `DEBUG PAUSE-CRON 1` 可在当前数据库内暂停周期性维护以便执行确定性测试；当 postmaster 重启进入新纪元时，这两项控制会自动重置。

## 备份与恢复 {#backup}

- **物理备份与时间点恢复（PITR）：** `pg_basebackup`、WAL 归档与时间点恢复会连同普通 SQL 业务表一起，完整保留所有键空间表、类型子表、Streams 元数据与扩展配置表。
- **逻辑备份（`pg_dump` / `pg_restore`）：** 推荐使用 custom 格式（`pg_dump -Fc`）或纯文本 SQL 导出。跨集群迁移包含 `redis._acl_service` 绑定的逻辑备份时，导出与恢复期间应保持 PostgreSQL 角色 DDL 静止。

逻辑备份包含与排除的表分类如下：

{.wide}
| 类别 | 涉及内部表 | 逻辑导出与恢复行为 |
| --- | --- | --- |
| 键空间与值表 | `_keyspace`、`_string`、`_hash`、`_list`、`_set`、`_zset`、`_stream_*`、`_hll`、`_bitmap` | 完整导出与恢复；`expires_at` 保留其绝对 `timestamptz` 到期时间。 |
| 扩展配置表 | `_acl_user`、`_acl_config`、`_acl_service`、`_slowlog_config`、`_tracking_config`、`_output_config` | 已通过 `pg_extension_config_dump` 注册，支持跨集群导出与恢复。 |
| 派生缓存表 | `_list_length` | 不写入备份文件；在 `pg_restore` 导回 `redis._list` 数据行时，由语句级触发器自动重建长度缓存。 |
| 瞬态会话状态表 | `_pubsub_session`、`_pubsub_event`、`_blocked`、`_transaction_session`、`_watch`、`_acl_session`、`_tracking_*`、`_monitor_client` | 不写入备份文件；客户端重连后会建立新的会话状态。 |
{.wide .expand}

## 故障处理与超时配置 {#timeouts}

- **命令与语句超时：** 在网关侧配置 `-command-timeout`，并在 PostgreSQL 角色上配置 `statement_timeout` 与 `lock_timeout`，以限制最坏情况下的单次执行时长。
- **排查活跃后端：** 诊断锁等待或慢命令时，可在 `pg_stat_activity` 中查询正在执行 `redis._dispatch` 或 `redis.command` 的后端会话。
- **处理结果未知（`UNKNOWN`）的写入：** 如果网络中断或网关超时发生在 SQL 语句已发往 PostgreSQL 之后，该事务可能已提交也可能已回滚。非幂等写入方在重试前应先查询目标键或业务发件箱表核实状态。
