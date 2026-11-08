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
- [MVP 目标（v0.1.0）](/docs/redis/design/mvp-goal/) — 2026-11-08 批准的当前目标：完成条件、范围、发布清单与推迟项，取代 P0–P6 完成条件。
- [2026-11-08 状态评审](/docs/redis/design/review-2026-11-08/) — 2026-11-08 之前为什么一直没有发布、做了哪些决定，以及 `v0.1.0-rc1` 的结果。

当前候选版本的结果见[状态](/docs/redis/status/)。
