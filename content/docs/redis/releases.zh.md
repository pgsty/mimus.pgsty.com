---
title: "版本"
description: "候选版本，以及之前的开发检查点。"
weight: 90
icon: fa-solid fa-tag
---

`pgredis` 目前尚无公开发布的正式版本。首个候选版本为 `v0.1.0-rc1`（2026-11-08，提交 `11411411d72ab45456904cc602cefbb13b68ff25`），针对 PostgreSQL 18.6 封装了产品版本 `0.1.0`、扩展 schema `0.54` 与 C ABI `3`。更早的编号（`0.1` 至 `0.54`）代表扩展 schema 迁移步骤与开发源码检查点，而非公开发行版。

## 候选版本 v0.1.0-rc1 {#v0-1-0-rc1}

- **状态：** 候选版本（在提交 `11411411d72ab45456904cc602cefbb13b68ff25`、2026-11-08 时点未打 Git 标签、未公开发布）
- **产品 / Schema / ABI：** `0.1.0` / 扩展 `0.54` / ABI `3`
- **目标数据库：** Debian 13（trixie）上的 PostgreSQL `18.6`（`18.6-1.pgdg13+1`）

### 候选归档包 {#rc1-packages}

{.wide}
| 文件名 | 平台 | 大小（字节） | SHA-256 |
| --- | --- | --- | --- |
| `pgredis-0.1.0-pg18.6-debian13-amd64.tar.gz` | Debian 13 `x86_64`，glibc 2.41 | `9,321,730` | `d72fdcb4f40d429e5b650d0671105c923db7ceb4425b50f68d45eea0d61e2ba8` |
| `pgredis-0.1.0-pg18.6-debian13-arm64.tar.gz` | Debian 13 `aarch64`，glibc 2.41 | `8,574,419` | `4dcc546ef4c0562eb0b69500c0bbb43f664c3b955259ccde92900ef52e269cd7` |

### Schema 0.54 的主要变更 {#rc1-changes}

- **触发器维护的列表长度缓存（`redis._list_length`）：** `LLEN`、`LPUSH`、`RPUSH` 与插入间隔查询直接读取每个列表键缓存的单行长度记录，不再对 `redis._list` 执行 `SELECT count(*)`。`redis._list` 上的语句级触发器在所有写入路径中维护该缓存，`pg_restore` 导入数据时会自动重建。
- **`LINDEX` 与 `LINSERT` 索引快速路径：** 非负下标的 `LINDEX` 正向扫描 `(kid, pos)`，负下标使用 `DESC` 加正 `OFFSET` 反向扫描，`LINSERT` 在读取相邻位置前先通过 `EXISTS` 判定目标元素是否存在。
- **诊断跟踪 GUC 默认关闭：** `pg_redis.object_heat_tracking` 与 `pg_redis.list_layout_tracking` 默认设为 `off`，使常规读取与列表写入跳过额外的元数据更新；需要 `OBJECT FREQ`、`OBJECT IDLETIME` 或布局诊断时再显式开启。

### 性能基线 {#rc1-performance}

以下结果在提交 `11411411d72ab45456904cc602cefbb13b68ff25` 上实测（Linux `arm64`，Docker 4 CPU / 2 GiB 内存、无 swap，每项命令运行 60 秒，未特别注明时 `synchronous_commit=on`）：

{.wide}
| 测试配置 | 命令 | 吞吐（ops/s） | p50（ms） | p95（ms） | p99（ms） | 错误数 |
| --- | --- | --- | --- | --- | --- | --- |
| G5（`1` 客户端，pipeline `1`，`synchronous_commit=on`） | `SET` | `6,348.78` | `0.155` | `0.214` | `0.296` | `0` |
| G5（`1` 客户端，pipeline `1`，`synchronous_commit=on`） | `GET` | `8,997.96` | `0.107` | `0.146` | `0.211` | `0` |
| G5（`1` 客户端，pipeline `1`，`synchronous_commit=off`） | `SET` | `6,881.57` | `0.143` | `0.196` | `0.273` | `0` |
| G5（`1` 客户端，pipeline `1`，`synchronous_commit=off`） | `GET` | `8,935.75` | `0.108` | `0.147` | `0.211` | `0` |
| B1（`50` 客户端，pipeline `16`，`synchronous_commit=on`） | `SET` | `20,443.47` | `35.127` | `59.244` | `78.119` | `0` |
| B1（`50` 客户端，pipeline `16`，`synchronous_commit=on`） | `GET` | `141,284.72` | `4.817` | `11.010` | `15.991` | `0` |

### 回归测试与已知问题 {#rc1-known-issues}

在 `11411411d72ab45456904cc602cefbb13b68ff25` 发布说明快照中，`v0.1.0-rc1` 的回归汇总表尚未记录；早期提交（`aade9dfa0` 至 `307381847`）上带日期绑定的测试结果见[兼容性](/docs/redis/compatibility/)与[状态](/docs/redis/status/)。`v0.1.0-rc1` 的已知缺口包括：

- `XAUTOCLAIM` 在队列排空后的起始游标格式与 Redis 7.2.4 参考测试存在 1 项断言差异（`unit/type/stream-cgroups` 通过 `99/101`）。
- `XINFO GROUPS` 的 `lag` 字段按流长度计算，未在 `XDEL` 删除条目后扣减计数。
- 官方 `unit/tracking` 套件（`54/58`）中，前序被拒绝的 `EVAL` 调用使一个 tracking 客户端在后续计数断言时仍保持启用状态。
- Lua 脚本（`EVAL`、`FUNCTION`、`SCRIPT`）、集群（`CLUSTER`）与哨兵（`SENTINEL`）仍未实现，调用时返回显式错误。

## Schema 与检查点历史 {#history}

{.wide}
| Schema 版本 | 主要变更摘要 |
| --- | --- |
| `0.1` | 初始 `redis._keyspace` 与 `redis._string` 表；提供 SQL `redis.command` 入口函数。 |
| `0.2` – `0.6` | 新增 `redis._hash`、`redis._list`（稀疏 `bigint` 位置编码）、`redis._set`、`redis._zset` 以及 `redis._stream` / `redis._stream_group` / `redis._stream_pel`。 |
| `0.7` – `0.11` | 新增 `redis._hll`（HyperLogLog）、`redis._bitmap`、`redis._pubsub_session` / `redis._pubsub_event`、`redis._blocked`（阻塞命令队列）以及 `redis._watch` / `redis._transaction_session`。 |
| `0.12` – `0.18` | 完善 Stream 消费者组元数据（`last_delivered_id`、`entries_read`、`stream_group_ready` 触发器）与阻塞唤醒触发器。 |
| `0.19` – `0.26` | 新增 `redis._slowlog` 与 `redis._slowlog_config`、`redis._stats` 命令统计表，以及用于确定性测试控制的 `redis._debug_control`。 |
| `0.27` – `0.33` | 新增二进制安全的 `redis.command_bin`、能力标记函数（`redis._read`、`redis._write`、`redis._admin`）与 C ABI `2`/`3` 二进制分发入口（`redis._dispatch`、`redis._dispatch_single`）。 |
| `0.34` – `0.39` | 新增对象元数据列（`updated_at`、`idle_offset_seconds`、`lfu_counter`、`encoding_override`）、会话表的 postmaster 纪元隔离，以及内部 `redis._*` 对象的严格权限收回。 |
| `0.40` | 新增持久化的 Redis ACL 表（带 SHA-256 名称摘要的 `redis._acl_user` 与 `redis._acl_log`），并注册至 `pg_extension_config_dump`。 |
| `0.41` | 新增显式绑定的 ACL 服务角色表（`redis._acl_service`）与带租约的 ACL 会话表（`redis._acl_session`），并与事务、Pub/Sub 和阻塞等待级联关联。 |
| `0.42` | 新增客户端缓存状态表（`redis._tracking_client`、`_tracking_key`、`_tracking_prefix`、`_tracking_pending`）与阻塞通知路由。 |
| `0.43` – `0.44` | 新增基于共享内存环的 `MONITOR` 游标表（`redis._monitor_client`），以及持久化的 `tracking-table-max-keys` 配置表（`redis._tracking_config`）。 |
| `0.45` – `0.47` | 在 `redis._slowlog_config` 中新增 `latency-tracking-info-percentiles`，为 ACL 日志增加单调递增 `position` 序列与 `redis._acl_config`（`acllog-max-len`），并持久化 `client-output-buffer-limit`（`redis._output_config`）。 |
| `0.48` – `0.49` | 在 `redis._acl_config` 中新增持久化的 `requirepass`（针对 Redis `default` 用户）与 `acl-pubsub-default`（`pubsub_allchannels`）列。 |
| `0.50` | 将 `redis._acl_service` 主键改为可移植的 `regrole`（`role_identity`），支持跨集群 `pg_dump` / `pg_restore` 并在升级前执行角色一致性核对。 |
| `0.51` | 为 `redis._keyspace` 上的 `stream_group_ready` 触发器增加 `WHEN (OLD.kind='x')` 条件，使非 Stream 键的更新与删除跳过 PL/pgSQL 触发器执行。 |
| `0.52` | 在 `redis._blocked` 表中新增 `reply_before` 队列边界列与部分索引，确保阻塞命令（如 `BLMOVE`）恢复执行时的 tracking 通知顺序。 |
| `0.53` | 在 `redis._debug_control` 中新增 `pause_cron` 列以支持事务级 `DEBUG PAUSE-CRON` 周期维护暂停，并完善有限范围的通知排空。 |
| `0.54` | 新增由语句级触发器维护的 `redis._list_length` 列表长度缓存表，实现 $O(1)$ 的 `LLEN` 与推入返回（`v0.1.0-rc1`）。 |
