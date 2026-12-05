---
title: "版本"
description: "候选版本，以及之前的开发检查点。"
weight: 90
icon: fa-solid fa-tag
---

`pgredis` 还没有发布版本。第一个候选版本是 `v0.1.0-rc1`：产品版本 `0.1.0`，扩展 schema `0.54`，ABI `3`，面向 PostgreSQL 18.6。更早的版本号（`0.1` 到 `0.53`）表示扩展 schema 迁移和源码检查点，不是发布版本。

## 候选版本 v0.1.0-rc1 {#v0-1-0-rc1}

- **状态：** 候选版本。本地 tag `v0.1.0-rc1` 指向提交 `2f8ee8d6a`（2026-11-08），尚未推送，也未发布。
- **安装包源码：** 提交 `11411411d72ab45456904cc602cefbb13b68ff25`。打 tag 的提交与它的产品文件相同，只增加了发布回归记录。
- **产品 / schema / ABI：** `0.1.0` / `0.54` / `3`
- **目标数据库：** Debian 13（trixie）上 PGDG 的 PostgreSQL 18.6

### 候选归档包 {#rc1-packages}

这些归档只存在于本地构建输出中，没有下载地址。

{.wide}
| 文件 | 平台 | 大小（字节） | SHA-256 |
| --- | --- | --- | --- |
| `pgredis-0.1.0-pg18.6-debian13-amd64.tar.gz` | Debian 13 `x86_64` | `9,321,730` | `d72fdcb4f40d429e5b650d0671105c923db7ceb4425b50f68d45eea0d61e2ba8` |
| `pgredis-0.1.0-pg18.6-debian13-arm64.tar.gz` | Debian 13 `aarch64` | `8,574,419` | `4dcc546ef4c0562eb0b69500c0bbb43f664c3b955259ccde92900ef52e269cd7` |
{.wide .expand}

### Schema 0.54 的主要变更 {#rc1-changes}

- **List 长度缓存（`redis._list_length`）：** `LLEN`、`LPUSH`/`RPUSH` 的返回值和插入位置查找读取每个列表的一条缓存长度，不再逐个计数元素。`redis._list` 上的语句级触发器按实际插入和删除的行维护缓存。升级时为已有列表回填长度。缓存不参与转储：恢复 `redis._list` 的行时由触发器重建；缺少缓存行时回退为计数。
- **保真跟踪默认关闭：** `pg_redis.object_heat_tracking` 与 `pg_redis.list_layout_tracking` 默认为 `off`。普通 `GET` 不写 WAL，List 写入不再重写整份 listpack/quicklist 布局。见[对象元数据与 List 编码](/docs/redis/compatibility/#object-metadata)。
- **统一产品版本：** 网关日志、`HELLO`、`pgredis -version` 和 INFO 的 `pgredis_version` 都报告 `0.1.0`；INFO 新增 `pgredis_schema_version`。

### 性能基线 {#rc1-performance}

2026-11-08 用 `11411411d` 构建的 `amd64` 安装包测量：一台 AMD Ryzen AI MAX+ 395 主机上的容器，4 CPU、2 GiB 内存、无 swap；PostgreSQL 18.6；`fdatasync` 约 0.19 ms。负载为 Redis 7.2.4 的 `redis-benchmark`，50 个客户端，无 pipeline，10,000 个随机键，128 字节值，每项 50,000 次请求；网关连接池大小为 4。每项只跑一次。这些数字是基线，不是 SLA。

{.wide}
| 测试 | 命令 | `synchronous_commit=on` | `synchronous_commit=off` |
| --- | --- | --- | --- |
| G5 | `SET` | 8,423 次/秒，p50 5.215 ms | 20,056 次/秒，p50 1.527 ms |
| G5 | `GET` | 29,833 次/秒，p50 0.807 ms | 32,787 次/秒，p50 0.775 ms |
| B1（单个热键） | `INCR` | 2,469 次/秒，p50 19.2 ms | 6,207 次/秒，p50 7.0 ms |
| B1（单个热键，列表增长到 50,000） | `LPUSH` | 2,057 次/秒，p50 23.6 ms | 4,902 次/秒，p50 9.4 ms |
{.wide}

`off` 时 G5 达到原定指标（`GET` ≥ 10,000 次/秒、`SET` ≥ 5,000 次/秒、p50 ≤ 2 ms）。`on` 时 `GET` 达标，`SET` 不达标。schema `0.54` 之前，同一环境下单热键 `LPUSH` 为 64.6 次/秒（`on`）。

### 回归测试与已知问题 {#rc1-known-issues}

发布回归结果见[状态](/docs/redis/status/#verified)页。`v0.1.0-rc1` 的已知问题如下，都不阻断本候选版本：

- 除普通 `GET`/`SET` 外，写命令按数据库串行，直到提交和 WAL 刷盘完成，见[按数据库串行](/docs/redis/compatibility/#serialization)。
- `synchronous_commit=on` 时 `SET` 的 p50 约 5.2 ms。
- 不支持 Lua 与 Functions；Celery 和 Sidekiq 的默认配置无法运行。
- `OBJECT IDLETIME`/`FREQ` 与 List 精确编码需要打开对应的跟踪设置。
- 角色经 `NOLOGIN` 并改密码后，已认证的 native 会话需要重新执行 `AUTH`。
- 官方测试：6 项失败（无参数退订后的 `PUBLISH`、多段 `INFO`、`CLIENT LIST`/`CLIENT INFO` 字段），另有 4 个文件在 Lua 或 `OBJECT IDLETIME` 用例处中止。

## Schema 与检查点历史 {#history}

每个 schema 版本都有升级脚本 `extension/pg_redis--<from>--<to>.sql`。下表列出各步新增的表和列。

{.wide}
| Schema | 新增 |
| --- | --- |
| `0.1` – `0.5` | `redis._keyspace`，然后是 `redis._hash`、`redis._set`、`redis._list` 和 `redis._zset` |
| `0.6` – `0.11` | `WATCH` 与 `EXEC` 状态（`_watch`、`_exec_context`、`_auth_ticket`）、`_mutation_stats`、阻塞（`_blocked`、`_block_keys`、`_ready`）、Pub/Sub（`_pubsub_session`、`_pubsub_subscription`、`_pubsub_message`）、`_notify_config` |
| `0.12` – `0.16` | Streams：`_stream`、`_stream_entry`、`_stream_config`、`_stream_node`、`_stream_radix`、`_stream_group`、`_stream_consumer`、`_stream_pel` |
| `0.17` – `0.29` | `_runtime_identity`、对象元数据（`_object_heat`、`_object_config`、`_object_shared_heat`、`_object_reference`、`_object_encoding`、`_encoding_config`）、`_transaction_session`、`_debug_control`、`_auth_key_ticket`、`_hll_config` |
| `0.30` – `0.39` | `_client_pause_control`、`_slowlog_config`，以及已有表上的列 |
| `0.40` – `0.41` | Redis ACL：`_acl_user`、`_acl_log`、`_acl_service`、`_acl_session` |
| `0.42` – `0.44` | 客户端缓存（`_tracking_client`、`_tracking_key`、`_tracking_prefix`、`_tracking_pending`、`_tracking_config`）与 `_monitor_client` |
| `0.45` – `0.49` | `_acl_config`、`_output_config`，延迟百分位、`requirepass` 与 `acl-pubsub-default` 列 |
| `0.50` – `0.51` | 没有新增表或列 |
| `0.52` | `redis._blocked.reply_before` |
| `0.53` | `redis._debug_control.pause_cron`（`DEBUG PAUSE-CRON`） |
| `0.54` | `redis._list_length` 及其两个语句级触发器（`v0.1.0-rc1`） |
