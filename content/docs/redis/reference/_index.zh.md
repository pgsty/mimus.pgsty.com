---
title: "参考"
description: "命令、数据类型、SQL 接口、事务、Pub/Sub、Streams、配置与限制。"
weight: 50
icon: fa-solid fa-book-bookmark
---

本节汇总 `pgredis` 的线协议命令清单、PostgreSQL SQL 接口、事务与通知语义、网关启动参数、扩展 GUC 设置以及资源限额。

## 参考页面 {#pages}

{.cards}
- ### [命令清单](/docs/redis/reference/commands/)
  来自 `spec/commands.json` 的全部 392 个 Redis 7.2.4 命令与子命令条目，按命令族分类并标明实现状态。
- ### [数据类型](/docs/redis/reference/data-types/)
  字符串、哈希、列表、集合、有序集合、Stream、位图、HyperLogLog、地理位置（GEO）以及对象内省命令。
- ### [SQL 接口](/docs/redis/reference/sql/)
  `redis.command`、`redis.command_bin`、跨事务阻塞与 Pub/Sub 会话函数，以及 SQLSTATE 错误码。
- ### [事务与重试](/docs/redis/reference/transactions/)
  `MULTI`/`EXEC`、`WATCH`、SQL 事务协同，以及响应丢失后结果未知（`UNKNOWN`）的处理规则。
- ### [Pub/Sub 与键空间事件](/docs/redis/reference/pubsub/)
  频道、模式与分片订阅、`notify-keyspace-events` 键空间通知，以及慢客户端背压限制。
- ### [Streams 与消费者组](/docs/redis/reference/streams/)
  Stream ID、`XADD`/`XRANGE`/`XTRIM`、消费者组、待确认条目（`XPENDING`、`XCLAIM`、`XAUTOCLAIM`）与阻塞读取。
- ### [配置](/docs/redis/reference/configuration/)
  `pgredis` 网关命令行参数、连接池、`pg_redis` 扩展 GUC 设置，以及受支持的 `CONFIG GET/SET` 参数。
- ### [资源限制](/docs/redis/reference/limits/)
  请求、回复、共享缓冲区与后端工作区预算、变更计数压缩，以及已验证的 512 MiB 容量基线。
