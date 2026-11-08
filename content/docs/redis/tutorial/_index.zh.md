---
title: "教程"
description: "连接客户端、用 SQL 回滚 Redis 写入、存储二进制数据、构建事务性发件箱。"
weight: 20
icon: fa-solid fa-graduation-cap
---

本组教程基于[快速上手](/docs/redis/quickstart/)中创建的 `pgredis_demo` 数据库与 `pgredis_app` 角色，默认使用 `127.0.0.1:5432` 上的 PostgreSQL 与 `127.0.0.1:6379` 上的 `pgredis` 网关。

建议按顺序完成以下练习：

1. [连接 Redis 客户端](/docs/redis/tutorial/redis-client/) — 使用 RESP2 与 RESP3 完成认证，用 `SELECT` 切换逻辑库并读写键。
2. [一起回滚 SQL 与 Redis](/docs/redis/tutorial/sql-rollback/) — 在同一个 PostgreSQL 事务中修改 SQL 业务行与 Redis 键并一起回滚。
3. [二进制键与值](/docs/redis/tutorial/binary-data/) — 通过 `redis.command_bin` 按字节原样存取包含 `NUL`（`\x00`）字节的键和值。
4. [事务性发件箱](/docs/redis/tutorial/outbox/) — 在同一事务内提交业务行与 Redis Stream 事件，再用 `XREADGROUP` 与 `XACK` 幂等消费和确认。
