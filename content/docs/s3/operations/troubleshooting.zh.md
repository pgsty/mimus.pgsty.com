---
title: "排障"
description: "常见故障、HTTP 429 与 503，以及处理办法。"
weight: 60
icon: fa-solid fa-stethoscope
---

排查失败的 S3 或 SQL 请求时，请记录故障时间、网关主机名、二进制提交号、HTTP 状态码与 S3 错误码（或 `SQLSTATE`）、请求 ID、桶名、对象键及 `versionId`。对外贴出日志前，务必脱敏 `Authorization` 请求头、预签名 URL 参数、密码、完整 DSN 以及 KMS / SSE-C 密钥。

## 第一轮检查 {#first-checks}

在 Linux 网关节点检查服务状态与近期日志：

```bash
sudo systemctl status silo --no-pager
sudo journalctl -u silo --since '15 minutes ago' --no-pager
```

接着检查[数据库感知健康探针](/docs/s3/operations/monitoring/#health-endpoints)（`/minio/health/cluster/read` 与 `/minio/health/cluster`），并使用受保护的 `libpq` service 配置（`~/.pg_service.conf`，启用 `sslmode=verify-full`）直接核对 PostgreSQL 的主备恢复与只读状态：

```bash
PGSERVICE=silo-ops psql -X -v ON_ERROR_STOP=1 \
  -c 'SELECT current_database(), session_user, pg_is_in_recovery();' \
  -c 'SHOW transaction_read_only;'
```

## 常见症状、根因与处理办法 {#symptoms-and-actions}

| 症状 | 优先检查项 | 处理办法 |
| --- | --- | --- |
| TLS 证书或主机名校验失败 | `SILO_PG_DSN` 主机名、证书 SAN、`/etc/silo/postgres-ca.crt` 及文件属主（`root:silo`） | 修正证书 SAN 或文件权限；保持 `sslmode=verify-full` 开启 |
| 网关因存储参数不匹配拒绝启动 | `silo.meta` 中持久化的 `SILO_PG_SEGMENT_SIZE` 与 `SILO_PG_MAX_OBJECT_SIZE` | 将网关环境变量恢复为初始化时的持久化值；切勿手动篡改 `silo.meta` |
| 新增只读备库网关无法启动 | 物理备库上的 `schema_version` 与 WAL 重放延迟 | 先由主库可写网关完成 schema 迁移，等待备库重放完迁移 WAL 后再启动只读网关 |
| 并发压力下出现 HTTP 503 `SlowDown`（或 `1d387725c` 之前构建下的 HTTP 429 `TooManyRequests`） | 网关并发请求上限（`min(SILO_PG_MAX_CONNS, 内存上限 / (2 * 分段大小))`）与 `SILO_PG_QUEUE_TIMEOUT` | 调高 `SILO_PG_MAX_CONNS`（例如 64 并发客户端设为 `72`），确保网关内存与 PostgreSQL `max_connections` 充足，并使用支持 `SILO_PG_QUEUE_TIMEOUT`（默认 `5s`）的 `1d387725c` 或更新构建 |
| `/minio/health/live` 返回 `200`，但 `/minio/health/cluster` 返回 `503` | PostgreSQL 连通性、`pg_is_in_recovery()`、连接池耗尽或 `SILO_PG_READ_ONLY=on` | 检查 PostgreSQL 日志、`pg_stat_activity` 与 `minio_pg_*` 监控指标 |
| S3 返回 `AccessDenied` | IAM 策略 `Allow`/`Deny`、服务账号/STS 会话策略、`SILO_PG_READ_ONLY=on` 及 `iam_and_pg` 角色绑定 | 核对目标对象键与版本上的 IAM 权限；若启用了 `iam_and_pg`，检查 `silo.native_auth_principals` 绑定与 `silo_bucket` 授权 |
| SQL 返回 `SQLSTATE 42501` | `session_user`（是否执行了 `SET ROLE`）、`silo_api`/`silo_bucket` 的 `USAGE`、函数 `EXECUTE` 及桶 ACL 表权限 | 直接以应用 SQL 登录角色（`app_sql`）连接，并补齐公有函数与桶 ACL 关系授权 |
| SQL 返回 `SQLSTATE 0A000` | 事务隔离级别（`Repeatable Read` / `Serializable`）、对象已加密或桶策略尚未同步 | SQL 写操作使用 `Read Committed`；加密对象改用 S3 接口读写 |
| `CompleteMultipartUpload` 合并失败 | 合并后总大小是否超过 `SILO_PG_MAX_OBJECT_SIZE`、分片大小（除末片外 `>= 5 MiB`）、分片顺序与 ETag | 确认总大小未超过 `SILO_PG_MAX_OBJECT_SIZE`（默认 256 MiB，最大 1 GiB） |
| 主备故障切换后各网关 IAM 请求失败 | 旧主隔离、新主路由、`revision_token` 全量重载、备库复制心跳与主备时钟偏差（`<= 500 ms`） | 确认有可写网关连接到新主库并持续写入心跳，且主备节点 NTP 时钟误差不超过 500 ms |
| 执行 `DELETE` 后数据库磁盘空间未下降 | 保留的历史版本、未完成的分段上传、`minio_pg_annotation_garbage_bytes`、长事务与 `VACUUM` | 清理历史版本或中止未完成上传，确认 `minio_pg_lifecycle_leader == 1`，并在 `pg_stat_activity` 中排查阻塞 `VACUUM` 的长事务快照 |
{.wide}

## HTTP 503 `SlowDown` 与 HTTP 429 `TooManyRequests` 的区别 {#http-503-vs-429}

每个网关同时处理的 S3 请求数上限为 `min(SILO_PG_MAX_CONNS, 内存上限 / (2 * SILO_PG_SEGMENT_SIZE), api requests_max)`。在默认的 `SILO_PG_MAX_CONNS=32` 下，超过 32 并发的突发请求会触发准入控制：

- 自 **`feat/pg-backend` 的 `1d387725c`（2026-11-08）**起，超限请求会进入准入队列等待空闲槽位，最长等待 `SILO_PG_QUEUE_TIMEOUT`（默认 `5s`），排队期间不占用数据库连接。等待超时后网关返回 **HTTP 503 `SlowDown`**，`boto3` 与 AWS SDK for Go v2 默认会自动退避重试。
- 在**更早的构建（包括 `299378b` 和已冻结的 2026-10-08 本地检查点 `3c7fdc03`）**中，没有准入排队机制：超限请求会立即收到 **HTTP 429 `TooManyRequests`**，而标准 S3 SDK 默认不会重试该 429 响应。

并发扩容计算步骤见[配置：并发请求上限与排队](/docs/s3/reference/configuration/#concurrency)。

## 超时后的结果不明写入 {#uncertain-writes}

网络闪断或客户端超时可能发生在 PostgreSQL 事务已成功提交之后、客户端收到响应之前。如果在开启版本控制的桶上盲目重试无条件 `PutObject`，会产生重复的对象版本。

- 重试超时的写入前，应先查询目标键、`versionId`、ETag 或业务唯一键是否已落库。
- 当通过 `silo_api` 在同一 SQL 事务中同时写入业务表行与对象时，可在业务表中一并记录操作幂等 ID，事后只需查询该业务幂等 ID 即可确定事务是否已提交。
