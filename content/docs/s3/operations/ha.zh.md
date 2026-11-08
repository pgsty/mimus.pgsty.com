---
title: "高可用"
description: "多个无状态网关、备用网关与 PostgreSQL 故障切换。"
weight: 20
icon: fa-solid fa-server
---

> [!NOTE]
> 多个无状态读写网关共享同一 PostgreSQL 主库属于 `pgsilo` 核心 MVP 范围；连接 PostgreSQL 物理备库的只读热备网关（`SILO_PG_READ_ONLY=on`）属于**预览（Preview）**功能。`pgsilo` 本身不提供数据库自动故障切换、旧主隔离（fencing）或零 RPO 承诺；数据持久性、复制与主备切换由外部 PostgreSQL 高可用集群负责。

由于 `pgsilo` 网关不在本地磁盘保存对象文件，多个网关可同时连接同一个 PostgreSQL 主库，由 PostgreSQL 物理流复制保护底层数据。

## 水平扩展可写网关 {#add-a-writer}

1. 在新网关节点安装与现有部署完全一致的 `silo` 二进制版本。
2. 将 `SILO_PG_DSN` 指向同一 PostgreSQL 主库（`silo`）与数据库所有者（`silo_owner`），并保持相同的根凭据、有效地区、静态 SSE-S3 密钥、`SILO_PG_SEGMENT_SIZE` 和 `SILO_PG_MAX_OBJECT_SIZE`。
3. 安装 PostgreSQL CA 证书及覆盖该网关主机名（或负载均衡器域名）的 S3 TLS 证书。
4. 等待首个可写网关完成数据库 schema 初始化后再启动其余网关。确认新网关的 `/minio/health/cluster/read` 与 `/minio/health/cluster` 均返回 HTTP `200` 后，再将其加入负载均衡写池。

每个网关默认最多占用 `32` 个数据库连接（`SILO_PG_MAX_CONNS=32`：控制池 `4` 个、协调池 `2` 个、数据池 `26` 个）。两台默认配置的网关最多需要 64 个数据库连接，规划 `max_connections` 时还需额外预留业务 SQL、复制、监控与管理连接。负载均衡写池探针使用 `/minio/health/cluster`，只读池探针使用 `/minio/health/cluster/read`。

## 物理备库与只读热备网关（预览） {#standby-readers}

配置好 PostgreSQL 物理流复制并确认备库已重放 schema 14（迁移 `0001` 至 `0014`）后，可将只读网关指向备库地址：

```ini
SILO_PG_DSN="postgresql://silo_owner:URL_ENCODED_PASSWORD@pg-read.example.net:5432/silo?sslmode=verify-full&sslrootcert=/etc/silo/postgres-ca.crt"
SILO_PG_READ_ONLY="on"
```

只读网关在启动时校验 schema 版本兼容性，但绝不执行初始化、schema 迁移或后台维护任务。即使连接到可写主库，`SILO_PG_READ_ONLY=on` 也会拒绝所有 S3 写入与修改请求。

| 网关与数据库状态 | `/minio/health/cluster/read` | `/minio/health/cluster` | 写入与修改请求行为 |
| --- | --- | --- | --- |
| 连接正常主库的可写网关 | `200` | `200` | 按 IAM / 原生授权正常执行 |
| 健康的显式只读网关（`SILO_PG_READ_ONLY=on`） | `200` | `503` | 直接拒绝并返回 `AccessDenied` |
| 可写网关所连数据库动态变为只读/恢复中 | `200`（若可读） | `503` | 失败并返回可重试的服务不可用错误 |
| 数据库不可达 | `503` | `503` | 失败（进程存活探针 `/minio/health/live` 仍可能返回 `200`） |
{.wide}

备库读取存在异步复制延迟，也可能因 PostgreSQL 恢复冲突（recovery conflict）被取消。若业务要求写后即读（read-after-write）强一致，应从主库网关读取或按 PostgreSQL 复制位点协调读取。

## IAM 快照新鲜度与 5 秒租约 {#iam-lease}

网关使用内存中的完整 IAM 与桶配置快照执行授权检查，每次成功数据库观测获得的快照租约从观测查询发起时刻起算最长有效 **5 秒**：

- 网关每 **1 秒**轮询一次数据库，并通过 `LISTEN silo_control_rev` 接收即时唤醒。`NOTIFY` 仅作为加速提示，丢失通知不会导致永久漏检。
- schema 14 同时校验单调递增整数 `revision`、每次控制面变更在同一事务内更新的随机 UUID `revision_token` 以及数据库恢复状态（`pg_is_in_recovery()`）。故障切换后，即使整数 `revision` 恰巧相同，只要 `revision_token` 不同、主备角色变化或监听连接重连，网关就会强制执行全量控制面重载。
- 全量重载完成前，尚未过期的快照仅保留原截止时间且不可续租；本地缓存失效会立即吊销租约。一旦超过 5 秒租约仍未从数据库确认最新状态，依赖 IAM 的请求将安全关闭（返回 `503`），绝不使用过期权限放行。
- 物理备库上的只读网关依赖主库可写网关写入并通过物理复制同步的控制面心跳来确认新鲜度。**主备节点时钟偏差必须控制在 500 毫秒以内**，心跳已逝去的时间与 500 ms 时钟容差都会从 5 秒租约中扣减。因此即使业务全为只读流量，也必须保持至少一个连接主库的可写网关运行。

机制细节见 [IAM、控制面与缓存新鲜度设计](/docs/s3/design/iam-control-plane/)。

## PostgreSQL 故障切换顺序 {#failover-sequence}

1. **隔离旧主库（Fencing）**：通过 PostgreSQL 高可用系统（如 Patroni）可靠隔离旧主，确认旧主不再接受任何写入。
2. **提升备库**：按既定 RPO 策略选择目标备库执行提升（promote），并切换主库域名或 VIP。
3. **验证可写网关**：确认可写网关已连接到新主库、观测到 `pg_is_in_recovery() = false`，且 `/minio/health/cluster` 返回 HTTP `200`。
4. **验证授权与后台维护**：在所有网关上分别测试允许与拒绝的 S3 请求，检查主备时钟同步（`<= 500 ms`）与复制心跳，并通过监控指标（`minio_pg_lifecycle_leader`）确认某个主库可写网关已接管生命周期维护租约。
5. **恢复业务流量**。注意 `revision_token` 用于在故障切换后识别控制面分叉并强制刷新缓存，不能替代旧主隔离，也无法找回异步复制尚未同步的写入。
