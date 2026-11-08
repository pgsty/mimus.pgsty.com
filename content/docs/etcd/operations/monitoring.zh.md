---
title: "监控"
description: "诊断端点、指标与告警建议。"
weight: 10
icon: fa-solid fa-chart-line
---

本页说明单主租户网关的健康探针、Prometheus 指标、Watch 客户端管理、平滑停机以及主从切换边界。当 `pgetcd` 作为 Kubernetes 的存储后端时，PostgreSQL 与网关必须能够在不依赖该 Kubernetes API 的情况下独立启动。

## 诊断端点 {#health}

诊断监听端口（`diagnostics_listen`，示例中为 `2381`）要求与 gRPC 端口完全相同的租户客户端 mTLS 证书（`spiffe://pgetcd/tenant/<tenant>`）。所有接口仅接受 `GET` 请求，并禁用响应缓存。

| 端点 | 返回结果 |
| --- | --- |
| `/livez` | 网关进程存活且可响应时返回 `ok`（HTTP 200） |
| `/readyz`、`/health` | 就绪时返回 `{"health":true}`（HTTP 200）；未就绪时返回 `{"health":false}`（HTTP 503） |
| `/version` | 返回产品版本（`0.1.0`）、对外声明的 etcd 兼容版本（`3.6.0`）、SQL ABI（`1`）及资源配置标识 |
| `/metrics` | Prometheus 文本格式指标，指标名固定，不含任何客户端可控标签 |
{.wide}

使用 `curl` 检查就绪状态：

```bash
curl --cacert /path/to/server-ca.crt \
  --cert /path/to/tenant-client.crt \
  --key /path/to/tenant-client.key \
  https://127.0.0.1:2381/readyz
```

`/livez` 仅检查网关 HTTP 处理器能否响应。`/readyz` 与 `/health` 还会在新事务中校验请求准入、主库连接、持久化身份以及 Lease 后台进程就绪状态，并等待同步 `COMMIT` 在 1 秒内完成。

> [!WARNING]
> 从 `v0.1.0-rc2`（提交 `81691bc`）起，`etcdctl endpoint health` 显示 healthy；就绪检查改走专用槽位，客户端负载占满 `pool_size` 也不会撤销就绪状态。网关在每次变化时记录 `tenant readiness withdrawn: <原因>` 和 `tenant readiness granted`，可以对 withdrawn 这一行告警。`v0.1.0-rc1` 中 `endpoint health` 会失败，就绪检查也与客户端共用槽位。

## Prometheus 指标 {#metrics}

`/metrics` 导出的所有指标均为 gauge，不包含任何租户键名、键值或凭据：

| 指标名 | 含义 |
| --- | --- |
| `pgetcd_ready` | 运行时就绪标记（就绪为 `1`，撤销为 `0`） |
| `pgetcd_publication_inflight` | 当前正在占用发布槽位的请求数 |
| `pgetcd_publication_capacity` | 配置的发布槽位总容量（`pool_size`） |
| `pgetcd_pool_connections`、`pgetcd_pool_idle_connections` | PostgreSQL 连接池的总连接数与空闲连接数 |
| `pgetcd_watch_streams` | 当前已准入的 gRPC Watch 流数量 |
| `pgetcd_watch_senders`、`pgetcd_watch_receivers` | 活动的 Watch 发送与接收 goroutine 数 |
| `pgetcd_watch_tail_inflight` | 正在执行的 `_tail_v2` 轮询事务数 |
| `pgetcd_watch_serialized_reserved_bytes` | Watch 在 `watch_max_tenant_bytes` 预算内已预留的序列化字节数 |
{.wide}

监控与告警建议：

- **`pgetcd_ready == 0`**：立即告警。在 PostgreSQL 中执行 `diag.status` 查看 `not_ready_reasons`，或检查 `pgetcd_publication_inflight` 是否打满 `pgetcd_publication_capacity`。
- **`pgetcd_publication_inflight` 接近 `pgetcd_publication_capacity`**：说明存在慢 SQL、`etcd.meta` 锁排队，或 `COMMIT` 正在等待同步备库确认。在 `COMMIT` 结果确定前槽位不会释放。
- **`pgetcd_watch_serialized_reserved_bytes` 接近 `watch_max_tenant_bytes`**：说明存在消费过慢的 Watch 客户端或突发大写入；超出单流或租户缓冲预算的请求会收到 `ResourceExhausted`。

## Watch 客户端管理 {#watch}

- Watch 消费端应仅在完整处理完某个修订号的全部事件后，再持久化续读修订号。
- Watch 的 `Create` 响应只确认流注册成功，不代表事件进度已推进。
- 当 Watch 流因 `Unavailable` 中断时，应从 `最后完整处理的修订号 + 1` 重新连接。
- 若请求的起始修订号已被逻辑压缩（返回 `CompactRevision > 0`），应重新执行一次 `Range` 快照读取，并从新快照的 `header.revision + 1` 重建 Watch（见[使用 etcdctl](/docs/etcd/tutorial/etcdctl/#watch)）。

## 平滑停机 {#shutdown}

收到 `SIGINT` 或 `SIGTERM` 后，网关立即撤销就绪状态、停止接收新请求、关闭 Watch 流，并在共用的 10 秒期限内等待正在执行的发布事务与 gRPC 传输排空。10 秒期限到达后，网关强制停止 gRPC 与 HTTP 服务。

尚未返回的 `COMMIT` 在结束前会继续持有发布槽位。网关停机超时并不代表所有 PostgreSQL 后端事务都已经回滚；网关会对结果未知的 `COMMIT` 抑制响应，且绝不自动重放。

## 主库切换、备份与恢复 {#recovery}

所有 KV 数据、事件历史、修订清单、历史锚点、租约与发布屏障都保存在 PostgreSQL 的 `etcd` schema 表中。

- **手工主库切换**：要保证已向客户端确认的写入在主库故障后零丢失，PostgreSQL 主库必须开启 `synchronous_commit = on` 并配置同步备库。提升同步备库为新主库后，将 `PGETCD_DSN` 指向新主库并重启 `pgetcd`。在 `v0.1.0-rc2` 主库切换冒烟测试中（提交 `81691bc`，2026-11-08），提升备库后重启网关耗时 `1.03 s`，已确认的 `52/52` 次写入全部保留。该测试只验证运维步骤，不提供 fencing。
- **数据库恢复**：网关启动与周期性元数据检查会核对 `database_name`、`database_oid`、`cluster_id`、`member_id` 与 `restore_generation`。核对这些持久化身份前，恢复出的数据库实例应保持网络隔离。自动切换 fencing 与离线 PITR 协议恢复工具（`pgetcd-restore`）属于 MVP 之后的路线图（见[高可用路线图](/docs/etcd/design/ha-roadmap/)与[离线协议恢复](/docs/etcd/design/recovery/)）。
