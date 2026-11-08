---
title: "监控"
description: "健康检查端点与 PostgreSQL 指标端点。"
weight: 50
icon: fa-solid fa-chart-line
---

运维中需分别监控 `pgsilo` 网关、PostgreSQL 数据库与备份存储。健康检查端点用于控制负载均衡流量分发，`/minio/metrics/v3/pg` 暴露网关与 PostgreSQL 的 Prometheus 指标，PostgreSQL 系统视图则用于跟踪物理空间占用与长事务。

## 健康检查端点 {#health-endpoints}

> [!NOTE]
> `/minio/health/*` 与 `/minio/metrics/*` 路径名称仅为兼容既有 S3 负载均衡器与 Prometheus 采集配置而保留。

| 端点 | 检查内容 | 负载均衡路由用途 |
| --- | --- | --- |
| `/minio/health/live` | 网关本地进程存活与请求队列 | 进程存活探针 |
| `/minio/health/ready` | 网关初始化状态与本地请求队列 | 通用就绪探针（不检查 PostgreSQL 可写状态） |
| `/minio/health/cluster/read` | PostgreSQL 数据库可读性 | 只读网关池路由探针 |
| `/minio/health/cluster` | PostgreSQL 数据库可写性（`pg_is_in_recovery() = false` 且 `SILO_PG_READ_ONLY=off`） | 读写网关池路由探针 |
{.wide}

```bash
curl --fail --silent --show-error \
  --cacert /path/to/s3-ca.crt \
  https://s3.example.net:9000/minio/health/cluster/read
curl --fail --silent --show-error \
  --cacert /path/to/s3-ca.crt \
  https://s3.example.net:9000/minio/health/cluster
```

正常的可写网关在两个端点均返回 HTTP `200`。正常的显式只读网关（`SILO_PG_READ_ONLY=on`）在 `/minio/health/cluster/read` 返回 `200`，在 `/minio/health/cluster` 返回 `503`。注意当 PostgreSQL 不可达时，`/minio/health/live` 仍可能返回 `200`。

## Prometheus 指标（`/minio/metrics/v3/pg`） {#prometheus-metrics}

PostgreSQL 后端在 `/minio/metrics/v3/pg` 端点暴露以 `minio_pg_` 为前缀的专用监控指标。若已配置管理员别名 `pg-admin`，可使用 `mcli` 生成 Prometheus 抓取配置：

```bash
umask 077
mkdir -p "$HOME/.config/pgsilo-monitoring"
mcli admin prometheus generate pg-admin --api-version v3 \
  > "$HOME/.config/pgsilo-monitoring/prometheus-generated.yml"
```

将生成配置中的抓取路径改为 `/minio/metrics/v3/pg`，并为采集器配置受信任的网关 TLS CA。生成的文件包含认证凭据，切勿提交到版本控制系统。

| 监控维度 | 指标名称 | 含义与解读 |
| --- | --- | --- |
| 连接池使用率 | `minio_pg_pool_acquired_connections`、`minio_pg_pool_max_connections` | 通过 `pool` 标签区分 `data`、`control`、`coord` 三个连接池的占用情况 |
| 准入排队与连接等待 | `minio_pg_data_permits_waiters`、`minio_pg_pool_canceled_acquires_total` | 等待数上升说明并发请求触及网关并发槽位上限 |
| 统计采集新鲜度 | `minio_pg_statistics_success`、`minio_pg_statistics_age_seconds` | 先确认 `statistics_success == 1`，再参考其余数据库采样值 |
| 数据库主备角色 | `minio_pg_in_recovery`、`minio_pg_writable` | 反映采样时刻所连 PostgreSQL 实例的恢复与可写状态 |
| 孤立注解回收积压 | `minio_pg_annotation_garbage_payloads`、`minio_pg_annotation_garbage_bytes` | 已解除关联、等待后台工作器分批物理删除的注解正文数量与字节数 |
| 生命周期维护租约 | `minio_pg_lifecycle_leader`、`minio_pg_lifecycle_errors_total` | 正常集群中应有且仅有一个主库可写网关的 `lifecycle_leader` 为 `1` |
| 数据库与 WAL 物理大小 | `minio_pg_database_bytes`、`minio_pg_cluster_wal_bytes_total` | 分别测量整个数据库物理大小与整个 PostgreSQL 集群的 WAL 字节数 |
| 备库重放积压 | `minio_pg_replay_pending_bytes` | 物理备库已接收但尚未重放的 WAL 字节数（不可用时省略该指标） |
| 容量声明标志 | `minio_pg_capacity_known` | PostgreSQL 模式下恒为 `0`，表示不声明独占磁盘总容量或剩余容量 |
{.wide}

## 逻辑配额与 PostgreSQL 物理存储 {#logical-vs-physical}

- **计费逻辑用量（`billableBytes`）**：汇总桶内所有已提交版本（不含删除标记）的明文对象正文字节（`size` / `objectsTotalSize`）与关联注解字节（`annotationBytes`）。未完成的分段上传在 `CompleteMultipartUpload` 前不计入逻辑配额，但已上传分片会占用数据库物理空间。
- **Console 容量显示 `Unknown`**：由于 `minio_pg_capacity_known=0`，Web Console 将磁盘总容量显示为 **Unknown**，切勿将其误解为剩余空间为 `0 B`。
- **数据库物理体积**：`minio_pg_database_bytes`（以及 `pg_database_size()`）包含同库业务表、B-tree 索引、TOAST 表以及等待 `VACUUM` 回收的旧 MVCC 行版本。删除对象或解除注解关联会立即释放逻辑配额，但物理数据页需经后台清理与 PostgreSQL `VACUUM` 后才可复用。

## PostgreSQL 数据库侧巡检查询 {#database-checks}

使用具备统计读取权限的运维角色在目标数据库执行以下查询，检查会话分布、阻塞 `VACUUM` 的长事务及数据库总大小：

```sql
SELECT pg_is_in_recovery() AS in_recovery;
SHOW transaction_read_only;

SELECT application_name, state, count(*)
FROM pg_stat_activity
WHERE datname = current_database()
GROUP BY application_name, state
ORDER BY application_name, state;

SELECT pid, application_name, state,
       clock_timestamp() - xact_start AS transaction_age
FROM pg_stat_activity
WHERE datname = current_database() AND xact_start IS NOT NULL
ORDER BY xact_start;

SELECT pg_size_pretty(pg_database_size(current_database())) AS database_size;
```
