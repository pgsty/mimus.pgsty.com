---
title: "运行时边界"
description: "为什么 etcd、S3、Redis 各自保留网关，而不是共用一个运行时。"
weight: 40
icon: fa-solid fa-border-all
---

> [!NOTE]
> 提炼自**设计 0004**（2026-10-08 接受）。

## 决策 {#decision}

在 Mimus 体系中，`pgetcd` 提供 etcd v3 gRPC 网关与 `pg_etcd` C 扩展，与面向 S3 对象存储的 `pgsilo` / `pgs3` 以及面向 Redis 的 `pgredis` 并列。尽管早期规划（内部代号“WOK”）曾设想将 etcd、S3 和 Redis 的 Go 网关合并为单一多协议守护进程，设计 0004 决定在共享运行时完成专项设计与验证前，保留独立的 `pgetcd` 二进制与模块名、`pg_etcd` 扩展以及内部 `pg_kvcore` 边界。

## 为什么保持网关独立 {#reason}

不同协议网关具有截然不同的网络帧格式、并发模型与 PostgreSQL 故障语义：

- **etcd（`pgetcd`）**：要求基于 HTTP/2 的 gRPC 与租户 mTLS、按请求锁定 `etcd.meta` 串行化、读请求写认证屏障、同步 `COMMIT` 后发布响应，以及通过预加载 C 后台工作进程管理租约到期。
- **S3（`pgsilo`）**：在 HTTP/1.1 上通过 SigV4 认证流式传输大尺寸二进制对象与分块编码数据。
- **Redis（`pgredis`）**：在长连接 TCP 上处理高并发 RESP2/RESP3 命令、发布订阅与阻塞列表操作。

在缺乏统一资源准入控制的情况下将它们合入同一进程，任何一个协议出现大对象内存抖动或慢连接积压，都可能饿死 `pgetcd` 的租约续租（KeepAlive）或 Watch 事件推送。

## 未来统一运行时的集成要求 {#integration}

在未来引入任何共享网关运行时或跨协议公共扩展层之前，必须明确设计并验证：

- 统一的进程生命周期、配置加载与按协议隔离的内存/连接准入上限。
- 跨协议的租户隔离与凭据映射规则。
- 各协议是否共享数据库、schema 或事务边界的明确契约。

在当前实现中，各协议安装各自的 schema，并分别维护独立的验收与发布回归证据。etcd 回归测试通过不代表其他协议或跨协议访问已通过验证。另见[架构](/docs/etcd/architecture/)与[项目状态](/docs/etcd/status/)。
