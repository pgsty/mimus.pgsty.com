---
title: "Pub/Sub 与键空间事件"
description: "频道、模式订阅、分片 Pub/Sub 与键空间通知。"
weight: 50
icon: fa-solid fa-tower-broadcast
---

`pgredis` 实现了 Redis 频道发布订阅（`SUBSCRIBE`、`UNSUBSCRIBE`、`PUBLISH`）、模式订阅（`PSUBSCRIBE`、`PUNSUBSCRIBE`）、单机范围的分片发布订阅（`SSUBSCRIBE`、`SUNSUBSCRIBE`、`SPUBLISH`）、状态内省（`PUBSUB CHANNELS`、`PUBSUB NUMSUB`、`PUBSUB NUMPAT`、`PUBSUB SHARDCHANNELS`、`PUBSUB SHARDNUMSUB`）以及键空间事件通知（`notify-keyspace-events`）。

## 订阅生命周期与事务投递 {#lifecycle}

- **按提交顺序生效：** 只有在 PostgreSQL 提交了 `redis._pubsub_session` 中的订阅登记后，网关才会向客户端确认 `SUBSCRIBE`、`PSUBSCRIBE` 或 `SSUBSCRIBE` 成功；此后提交的 `PUBLISH` 或 `SPUBLISH` 均可投递至该订阅者。
- **事务内发布：** `PUBLISH` 会在发布方所在的 PostgreSQL 事务内向 `redis._pubsub_event` 插入事件行，因此回滚 SQL 事务或中止 `EXEC` 会一并丢弃事务内发布的消息。在已提交事务中连续发布两次相同载荷会产生两条独立消息。
- **分片 Pub/Sub 范围：** `SSUBSCRIBE`、`SUNSUBSCRIBE` 与 `SPUBLISH` 在当前单机 PostgreSQL 数据库内工作，不会跨 Redis Cluster 节点路由消息。
- **SQL 会话接口：** SQL 应用可通过 [`redis.pubsub_open`、`redis.pubsub_change`、`redis.pubsub_poll` 与 `redis.pubsub_cancel`](/docs/redis/reference/sql/#sessions) 管理订阅。从其他连接发布消息前须先提交订阅事务；`pubsub_poll` 会在当前事务内删除已取出的消息，若事务回滚则消息恢复入队。

## 键空间事件 {#events}

`CONFIG SET notify-keyspace-events <flags>` 用于开启当前 PostgreSQL 数据库内全部 16 个逻辑 Redis 库的键空间通知（`__keyspace@<db>__:<key>`）与键事件通知（`__keyevent@<db>__:<event>`），修改该配置需要 `redis._admin()` 权限：

- `notify-keyspace-events` 配置变更与产生的事件均跟随 SQL 事务或 `MULTI`/`EXEC` 一起提交或回滚。
- 事件仅表示变更已在数据库内提交，不代表订阅端套接字已接收完毕。
- 当带 TTL 的键到期时，读取查询会在 `expires_at <= clock_timestamp()` 时立即隐藏该键，而 `expired` 通知则在前台命令或后台维护 worker 物理删除过期行时发出。详见[过期与会话生命周期](/docs/redis/architecture/lifecycle/#expiry)。

## 慢客户端背压与会话限制 {#backpressure}

`redis._pubsub_session` 与 `redis._pubsub_event` 中的会话及排队消息受以下默认准入上限约束：

{.wide}
| 资源项 | 默认上限 |
| --- | ---: |
| 会话租约有效期 | `120` 秒 |
| 单客户端排队消息字节数 | `1 MiB` |
| 单客户端排队消息帧数 | `1,024` |
| 全部会话保留的 Pub/Sub 消息总量 | `64 MiB` |
| 活跃 Pub/Sub 会话总数 | `4,096` |
| 订阅登记总条目数 | `16,384` |

此外，`CONFIG SET client-output-buffer-limit` 还对订阅连接施加 `pubsub` 类别的软硬输出缓冲限额（默认硬限额 `32 MiB`、软限额 `8 MiB` 持续 `60` 秒；见[配置](/docs/redis/reference/configuration/#client-output)）。当慢客户端或停滞连接的排队数据超过上述任一阈值时，`pg_redis` 会将该路由标记为失效，向 PostgreSQL 服务端日志写入 `pg_redis Pub/Sub route failure decision`，并由网关主动关闭连接。断连或重启后客户端须重新建连并订阅；Pub/Sub 会话与未读队列属于瞬态状态，不会随实例重启或 `pg_dump` 逻辑备份恢复。
