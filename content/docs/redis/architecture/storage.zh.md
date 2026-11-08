---
title: "存储"
description: "各 Redis 数据类型背后的表，以及键、过期时间与 Stream 的存储方式。"
weight: 20
icon: fa-solid fa-hard-drive
---

所有持久化的 Redis 状态都保存在 `redis` schema 下的普通 PostgreSQL WAL 表中；Go 网关本身不保存任何持久数据。

## 键空间与二进制身份 {#keys}

每个 Redis 键在 `redis._keyspace` 表中占一行：

```sql
CREATE TABLE redis._keyspace (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    db integer NOT NULL CHECK (db BETWEEN 0 AND 15),
    digest bytea NOT NULL CHECK (octet_length(digest) = 32),
    key bytea NOT NULL,
    kind "char" NOT NULL DEFAULT 's',
    value bytea,
    expires bigint
) WITH (fillfactor = 85, autovacuum_vacuum_scale_factor = 0.02);

CREATE INDEX ON redis._keyspace (db, digest);
CREATE INDEX ON redis._keyspace (expires) WHERE expires IS NOT NULL;
```

- **基于摘要的索引查找：** 任意长度的二进制键（`bytea`，最大 512 MiB）不会直接放入 PostgreSQL B-tree 索引。`pg_redis` 使用 32 字节 SHA-256 摘要建立 `(db, digest)` 索引，查找时锁定摘要桶并比对完整 `key` 字节，从而安全处理哈希碰撞。
- **集合子表行：** Hash 字段（`redis._hash`）、Set 成员（`redis._set`）、ZSet 成员（`redis._zset`）、Stream 消费组（`redis._stream_group`）与消费者（`redis._stream_consumer`）遵循同样的 32 字节 `digest` + 完整 `bytea` 比对规则，并通过 `ON DELETE CASCADE` 外键引用 `redis._keyspace(id)`。
- **有序集合：** `redis._zset` 使用 `score double precision`（拒绝 `NaN`）按分数排序，同分时按完整成员字节序排序。
- **列表与长度缓存：** `redis._list` 按 `(kid, pos, id)` 建立索引，不将元素 `value` 字节放入 B-tree。Schema `0.54` 新增 `redis._list_length(kid, length)`，由 `redis._list` 上的语句级过渡表触发器自动维护，使 `LLEN`、`LPUSH` 与 `RPUSH` 只需读取一行即可获得列表长度。

## 存储表清单（schema 0.54） {#tables}

| 类别 | 表名 | 用途 |
| --- | --- | --- |
| 键空间与字符串 | `redis._keyspace` | 逻辑库号（`0`–`15`）、32 字节摘要、完整二进制键、类型标记（`s`、`h`、`l`、`S`、`z`、`x`）、内联值（String、Bitmap、HLL 使用 `value`）及毫秒级过期时间戳（`expires`） |
| 哈希（Hash） | `redis._hash` | 每个字段对应一行 `(kid, digest, field, value)` |
| 列表（List） | `redis._list`、`redis._list_length` | `(kid, pos, value)` 元素行，以及由语句触发器维护的列表长度缓存表 |
| 集合（Set） | `redis._set` | 每个成员对应一行 `(kid, digest, member)` |
| 有序集合（ZSet 与 Geo） | `redis._zset` | `(kid, digest, member, score)` 行；Geo 键将 52 位 geohash 整数存为 ZSet 分数 |
| 流（Streams） | `redis._stream`、`redis._stream_entry`、`redis._stream_node`、`redis._stream_radix`、`redis._stream_group`、`redis._stream_consumer`、`redis._stream_pel`、`redis._stream_config` | Stream 元数据（`last_id`、`max_deleted_id`、`entries_added`）、存活条目、listpack 节点、基数树前缀、消费者组、消费者及待确认列表（PEL） |
| 对象元数据 | `redis._object_encoding`、`redis._object_heat`、`redis._object_shared_heat`、`redis._object_reference`、`redis._object_config` | 对象编码状态、可选的 listpack/quicklist 布局（`pg_redis.list_layout_tracking`）、可选的 LRU/LFU 热度（`pg_redis.object_heat_tracking`）与共享整数引用 |
| 事务与并发观察 | `redis._transaction_session`、`redis._watch`、`redis._exec_context`、`redis._mutation_stats` | `WATCH` 监视键版本、`EXEC` 上下文与键变更计数 |
| 阻塞命令 | `redis._blocked`、`redis._block_keys`、`redis._ready` | 阻塞等待者登记、等待键映射及已提交的唤醒结果 |
| 发布与订阅 | `redis._pubsub_session`、`redis._pubsub_subscription`、`redis._pubsub_message`、`redis._notify_config` | 订阅会话、频道/模式/分片订阅关系、消息环页与键空间通知配置 |
| 客户端缓存 | `redis._tracking_client`、`redis._tracking_key`、`redis._tracking_prefix`、`redis._tracking_pending`、`redis._tracking_config` | 客户端缓存会话、已跟踪键摘要、`BCAST` 前缀与待发失效通知队列 |
| 认证与 Redis ACL | `redis._acl_user`、`redis._acl_session`、`redis._acl_log`、`redis._acl_config`、`redis._acl_service`、`redis._auth_ticket`、`redis._auth_key_ticket` | Redis ACL 用户、权限规则、安全日志与会话凭据 |
| 诊断与控制 | `redis._monitor_client`、`redis._client_pause_control`、`redis._debug_control`、`redis._output_config`、`redis._slowlog_config`、`redis._encoding_config`、`redis._hll_config`、`redis._runtime_identity` | `MONITOR` 观察者、`CLIENT PAUSE` 截止时间、`DEBUG PAUSE-CRON` / `SET-ACTIVE-EXPIRE` 控制状态、输出缓冲限额、`SLOWLOG` 设置与扩展安装身份 |
{.wide}

## 编码历史与 Streams 结构 {#encoding}

`redis._object_encoding` 保存键的编码元数据（`int`、`embstr`、`raw`、`listpack`、`hashtable`、`intset`、`skiplist`、`stream`），`COPY` 命令会将该表示状态随键一并复制。删除键会级联删除子表行与编码记录；事务回滚和保存点回滚会同时恢复业务值与编码状态。

Streams 同时持久化存活条目（`redis._stream_entry`）与物理 listpack/radix 节点（`redis._stream_node`、`redis._stream_radix`），使 `XTRIM` 近似裁剪与 `XINFO STREAM FULL` 能反映真实的内部结构。

## 运行时统计与持久状态 {#statistics}

键空间变更与逻辑 dirty 计数参与 PostgreSQL WAL 事务。运行时命令调用统计（`INFO commandstats`、`INFO stats`）保存在有界共享内存中，按数据库 OID 与扩展安装身份隔离：

- 回滚 SQL 事务会撤销所有表写入与排队通知，但共享内存中的命令调用计数仍保留该次调用的观测值。
- 阻塞命令的完成统计仅在确定阻塞结果的事务提交后才更新；重复调用 `blocking_poll` 不会重复累加完成计数。
