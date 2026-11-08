---
title: "配置"
description: "环境变量、连接池、限制与启动选项。"
weight: 10
icon: fa-solid fa-sliders
---

设置 `SILO_PG_DSN` 即可启用 PostgreSQL 存储后端。在 PostgreSQL 模式下，`silo server` 不接收本地磁盘目录参数。也可以在命令行只传入一个 `postgres://` 或 `postgresql://` URI，但两种方式不能混用，也不能附加磁盘路径。生产服务建议将 `SILO_PG_DSN` 写入受保护的环境文件，避免密码暴露在进程命令行中。

## PostgreSQL 后端变量 {#pg-settings}

| 变量 | 默认值 | 取值范围与语义 |
| --- | --- | --- |
| `SILO_PG_DSN` | 无 | 直接连接 PostgreSQL 16+；网关使用可信的普通数据库所有者身份 |
| `SILO_PG_READ_ONLY` | `off` | `on` 强制网关只读；跳过初始化、schema 迁移与后台维护 |
| `SILO_PG_MAX_CONNS` | `32` | 单个网关的总数据库连接预算（`5`–`1024`） |
| `SILO_PG_CONTROL_CONNS` | `4` | 控制面连接池大小（`1`–`64`） |
| `SILO_PG_COORD_CONNS` | `2` | 协调连接池大小（`2`–`64`），含专用 revision `LISTEN` 连接 |
| `SILO_PG_SEGMENT_SIZE` | `8MiB` | 分段大小（`1MiB`–`64MiB`），首次初始化时持久化写入数据库 |
| `SILO_PG_MAX_OBJECT_SIZE` | `256MiB` | 最大对象大小（`1MiB`–`1GiB`），首次初始化时持久化；同时约束单次 PUT、复制与完成后的分段上传对象 |
| `SILO_PG_ACQUIRE_TIMEOUT` | `5s` | 连接池获取连接超时（`1ms`–`1m`） |
| `SILO_PG_REQUEST_TIMEOUT` | `15m` | 存储请求超时（`1ms`–`24h`） |
| `SILO_PG_QUEUE_TIMEOUT` | `5s` | 并发请求名额已满时的最长排队时间（`0s`–`1m`；`0s` 关闭排队），自 `1d387725c`（2026-11-08）起提供 |
{.wide}

数据池连接数等于 `SILO_PG_MAX_CONNS - SILO_PG_CONTROL_CONNS - SILO_PG_COORD_CONNS`，结果必须至少为 `2`（默认配置下为 `26`）。启动时三个参数共同校验：例如保留默认 `4+2` 预留连接时，将 `SILO_PG_MAX_CONNS` 设为 `5` 会拒绝启动。

容量使用 `MiB`、`GiB` 等明确单位，超时使用 Go duration 格式（如 `500ms`、`5s`、`15m`）。未设置或空字符串使用默认值；非法值直接报错退出，不会静默回退。

### 并发请求上限与排队 {#concurrency}

每个网关同时执行的 S3 请求数上限取以下三项中的最小值：

- `SILO_PG_MAX_CONNS`
- 网关内存上限除以两个分段缓冲区：`内存上限 / (2 * SILO_PG_SEGMENT_SIZE)`（内存上限取 `--memlimit` 或系统可用内存）
- 已配置的 `api requests_max`（若设置）

自 `feat/pg-backend` 的 `1d387725c`（2026-11-08）起，超出并发上限的请求会进入准入队列等待空闲名额，最长等待 `SILO_PG_QUEUE_TIMEOUT`（默认 `5s`）。排队中的请求不占用数据库连接；客户端断开时立即取消等待。等待超时后网关返回 HTTP 503 `SlowDown`，AWS SDK for Go v2 与 `boto3` 默认会自动重试。将 `SILO_PG_QUEUE_TIMEOUT` 设为 `0s` 可关闭排队，超限请求将立即收到 HTTP 503 `SlowDown`。

> [!NOTE]
> `1d387725c` 之前的构建（包括 `299378b` 和已冻结的 2026-10-08 本地 schema 14 检查点 `3c7fdc03`）不排队：超限请求会立即收到 HTTP 429 `TooManyRequests`，而 AWS SDK for Go v2 与 `boto3` 默认不会重试该 429 响应。

排队仅能平滑短时突发流量。若需长期承载更高并发客户端：

1. 将 `SILO_PG_MAX_CONNS` 调高至不低于预期并发数（例如 64 并发客户端可设为 `72`，扣除默认 4 个控制连接与 2 个协调连接后余 66 个数据连接）。
2. 确保网关内存可容纳每个并发槽位 `2 * SILO_PG_SEGMENT_SIZE` 的缓冲（`8MiB` 分段下 72 个槽位约需 1.1 GiB）。
3. 确保 PostgreSQL `max_connections` 大于所有网关的 `SILO_PG_MAX_CONNS` 之和加上业务 SQL 连接、复制连接、维护连接及 `superuser_reserved_connections`。
4. 重启网关使配置生效。

## 持久参数与运行参数 {#persistent-vs-runtime}

首次初始化存储会将 `SILO_PG_SEGMENT_SIZE` 与 `SILO_PG_MAX_OBJECT_SIZE` 写入 `silo.meta`。此后无论启动读写网关还是只读网关，环境变量都必须与数据库持久化值一致，否则网关拒绝启动。切勿直接修改 `silo.meta` 表来变更已有存储的分段大小或对象上限。

连接池预算与超时参数属于网关运行期参数，重启网关即可生效。特定操作的内置上限可能早于 `SILO_PG_REQUEST_TIMEOUT` 终止请求（例如只读 ZIP 解压最长运行 1 分钟）。

显式设为只读的网关（`SILO_PG_READ_ONLY=on`）绝不会自动转为可写网关。连接至恢复中备库的可写网关同样无法执行写入，但返回的是数据库只读错误而非显式只读网关错误。

## 环境文件示例 {#env-example}

以下模板适用于 systemd `EnvironmentFile`（`/etc/silo/silo-pg.env`）。请替换所有占位符并将文件权限设为 `0600`。环境文件不是通用 shell 脚本，不要用 `source` 执行。

```ini
SILO_PG_DSN="postgresql://silo_owner:URL_ENCODED_PASSWORD@pg.example.net:5432/silo?sslmode=verify-full&sslrootcert=/etc/silo/postgres-ca.crt"
MINIO_ROOT_USER="REPLACE_WITH_ROOT_ACCESS_KEY"
MINIO_ROOT_PASSWORD="REPLACE_WITH_LONG_RANDOM_SECRET"
MINIO_REGION="us-east-1"
SILO_PG_READ_ONLY="off"
SILO_PG_MAX_CONNS="32"
SILO_PG_CONTROL_CONNS="4"
SILO_PG_COORD_CONNS="2"
SILO_PG_SEGMENT_SIZE="8MiB"
SILO_PG_MAX_OBJECT_SIZE="256MiB"
SILO_PG_ACQUIRE_TIMEOUT="5s"
SILO_PG_REQUEST_TIMEOUT="15m"
SILO_PG_QUEUE_TIMEOUT="5s"
```

URI DSN 中的密码需进行 URL 编码。`sslmode=verify-full` 会同时校验 PostgreSQL 证书链与主机名。数据库连接必须保留 `LISTEN/NOTIFY`、会话状态与事务语义，不能经过事务级连接池代理（transaction-pooling proxy）。

启动网关命令示例：

```bash
silo server --address :9000 --console-address :9001 --certs-dir /etc/silo/certs
```

在 `--certs-dir` 下放置 `public.crt` 与 `private.key` 以启用 S3 HTTPS。PostgreSQL 客户端 CA（`/etc/silo/postgres-ca.crt`）与网关服务端 TLS 证书（`/etc/silo/certs/public.crt`）分别保护不同链路。systemd 单元配置详见[安装部署](/docs/s3/operations/install/)。

## 地区选择 {#region-selection}

网关按以下优先级取第一个非空值作为有效 S3 地区（region）：

1. `MINIO_REGION`
2. 旧变量 `MINIO_REGION_NAME`
3. `MINIO_SITE_REGION`（未设置或为空字符串时回退至数据库持久化的 `site region`）
4. 数据库持久化的旧 `region name`

网关会去除环境变量首尾空白；仅包含空格的 `MINIO_SITE_REGION` 会跳过数据库中的 `site region`。未使用的变量应保持未设置，不要填入空格。若选中的非空值格式非法，网关直接拒绝启动，不再回退检查低优先级来源。共享同一数据库的所有网关必须使用一致的有效地区。

## 根凭据、加密与兼容变量名 {#credentials-and-encryption}

`MINIO_*` 环境变量名仅为兼容既有 S3 客户端与服务模板而保留；PGSTY 与 Silo 同 MinIO, Inc. 无关联。

- `MINIO_ROOT_USER` 与 `MINIO_ROOT_PASSWORD` 配置 S3 根身份。连接同一数据库的所有网关必须配置相同的根凭据、有效地区和静态 SSE-S3 密钥。
- 内置静态 SSE-S3（`AES256`）通过 `MINIO_KMS_SECRET_KEY`（格式 `key-name:base64-key`）或 `MINIO_KMS_SECRET_KEY_FILE` 配置。开启桶默认加密前必须生成并备份该密钥；丢失密钥后无法解密已有数据。详见[服务端加密教程](/docs/s3/tutorial/encryption/)。
- 纠删码磁盘参数、S2 对象压缩、外部 etcd IAM、SSE-KMS 及远端分层参数不适用于 PostgreSQL 后端，详见[兼容性](/docs/s3/compatibility/)。
