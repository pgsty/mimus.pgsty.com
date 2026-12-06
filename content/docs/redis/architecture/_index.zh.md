---
title: "架构"
description: "网关、扩展与存储：同一个语义核心如何同时服务 RESP 与 SQL。"
weight: 40
icon: fa-solid fa-diagram-project
---

pgredis 属于[服务型 API 协议](/docs/concepts/architecture/#protocol-classes)，由运行在原生 PostgreSQL 18 上的两个组件构成：

- **`pgredis`（Go 网关）：** 接收 TCP/TLS 上的 Redis 客户端连接，解析 RESP2 与 RESP3 协议帧，处理认证，维护 `MULTI` 队列与会话状态，并按身份管理 PostgreSQL 连接池。当前源码使用带本地读取预算补丁的 `pgx` v5.12.0；`v0.1.0-rc1` 安装包使用 v5.11.0。
- **`pg_redis`（PostgreSQL 18 C 扩展）：** 在 `redis` schema 中实现 Redis 7.2.4 单机命令语义，执行权限检查与加锁顺序控制，通过 `shared_preload_libraries` 运行后台过期清理进程，并将所有键保存在普通的 PostgreSQL WAL 表中。

SQL 调用方（`redis.command` 与 `redis.command_bin`）在自身 PostgreSQL 事务中直接调用同一个 C 核心。

```mermaid
flowchart LR
  Client["Redis 客户端 (RESP2 / RESP3)"] --> Gateway["pgredis Go 网关"]
  Gateway --> Core["pg_redis C 扩展"]
  SQL["SQL 事务 (redis.command)"] --> Core
  Core --> Tables["PostgreSQL 18 表与 WAL"]
```

## 组件职责 {#responsibilities}

| 组件 | 职责 |
| --- | --- |
| `pgredis` Go 网关 | RESP2/RESP3 协议解析、TLS 终结、认证（`native` 与 `redis-acl`）、`MULTI` 队列缓存、阻塞与 Pub/Sub 轮询、输出缓冲限额控制，以及池化连接复位 |
| `pg_redis` C 扩展 | 命令执行、能力权限校验、库级与键级加锁、二进制键与成员查找、惰性与后台过期清理、客户端缓存失效与 `MONITOR` 记录暂存 |
| PostgreSQL 18 | ACID 事务、预写日志（WAL）、崩溃恢复、物理与逻辑备份及流复制 |

## 本章内容 {#contents}

- [请求处理路径](/docs/redis/architecture/request-path/) — 一个 RESP 帧如何在 PostgreSQL 事务中执行、提交确认并复位池化连接。
- [存储](/docs/redis/architecture/storage/) — 键空间、集合、Streams、Pub/Sub、阻塞等待及元数据背后的 `redis.*` 表结构。
- [会话生命周期](/docs/redis/architecture/lifecycle/) — 阻塞操作、Pub/Sub 订阅、过期键与池化连接的生命周期及清理机制。
