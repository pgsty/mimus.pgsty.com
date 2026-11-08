---
title: "同一个语义核心"
description: "为什么 RESP 与 SQL 共用一套 C 实现的 Redis 语义。"
weight: 10
icon: fa-solid fa-circle-dot
---

## 决策 {#decision}

在 PostgreSQL 18 的 `pg_redis` C 扩展中统一实现 Redis 7.2.4 命令语义，而 `pgredis` Go 网关仅负责线协议解析、TLS、认证、会话队列与连接池管理。RESP 客户端与 SQL 调用方（`redis.command`、`redis.command_bin`）调用同一个 C 命令核心，以 PostgreSQL 表与 WAL 作为唯一持久层。

## 原因 {#reason}

如果在 Go 网关中另行实现一套数据语义，就必须跨两个进程重复实现 PostgreSQL 的事务隔离、保存点回滚、MVCC 可见性、过期清理与角色权限检查。将语义核心放在 PostgreSQL 扩展内，可以让业务 SQL 表修改与 Redis 键值写入共享同一个原子提交边界。

Go 网关仍然承担关键的传输与会话职责：

- 终结 TLS，并在严格的内存配额下解析 RESP2 / RESP3 协议帧。
- 在 `EXEC` 提交前于内存中维护 `MULTI` 命令队列。
- 在池化后端连接之上驱动阻塞等待、Pub/Sub 订阅、客户端缓存推送与 `MONITOR` 观察流。
- 核对事务提交确认（`ReadyForQuery`），并在归还连接池前执行 `redis._pool_reset()`。

## 影响与不变量 {#consequences}

- **需要超级用户与预加载：** 由于 `pg_redis` 是需要分配共享内存并通过 `shared_preload_libraries` 启动后台过期清理进程的 C 扩展，无法仅靠外部网关挂载到无超级用户权限的托管 PostgreSQL 服务上。
- **库级写锁开销：** 为在 SQL 事务内保护跨键与跨库语义，`0.1.0` 对普通 `GET`/`SET` 之外的写命令采用数据库级排他锁，以单库写并发换取严格的事务一致性。
- **不可破坏的不变量：** 任何性能优化都必须保持完整二进制字节身份、加锁顺序、PostgreSQL 角色权限检查、默认开启 `synchronous_commit = on`，以及提交结果未知时绝不重放的规则。
