---
title: "设计"
description: "pgredis 背后的设计决策。"
weight: 100
icon: fa-solid fa-compass-drafting
---

本节记录 pgredis 的核心架构取舍与范围边界：

- [同一个语义核心](/docs/redis/design/semantic-core/) — 为什么所有 Redis 命令语义都在 PostgreSQL 18 的 `pg_redis` C 扩展内实现，而由 Go 网关负责协议与会话传输。
- [持久化与复制的范围](/docs/redis/design/persistence-scope/) — 为什么由 PostgreSQL WAL、备份与复制取代 Redis AOF、RDB 与 `REPLICAOF`，以及如何处理上游测试中依赖 Redis 原生持久化与复制的 55 个混合用例。
- [MIGRATE 连接](/docs/redis/design/migrate/) — `MIGRATE` 如何通过平台 libc `getaddrinfo` 解析目标地址、区分连接阶段与写入阶段错误，以及如何处理库级锁与 SQL 回滚边界。

关于当前 `v0.1.0-rc1` 候选版本的范围与延后事项，见[状态](/docs/redis/status/#roadmap)。
