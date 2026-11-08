---
title: "兼容性"
description: "支持的 S3 API、功能分级、不支持的功能与已知差异。"
weight: 30
icon: fa-solid fa-list-check
---

本页汇总 schema 14 的 MVP 支持分级、协议边界，以及 S3 HTTP 与 `silo_api` SQL 接口之间的行为差异。构建版本与测试结果见[状态](/docs/s3/status/)。

## MVP 支持分级 {#support-tiers}

PostgreSQL 后端计划作为**实验性存储后端**并入 Silo 发布，功能分为“受支持”“预览”和“不支持”三档：

| 分级 | 范围 |
| --- | --- |
| 受支持 | 单个 PostgreSQL 主库（16–18），搭配一个或多个可写网关（`linux/amd64` 与 `linux/arm64`） |
| 受支持 | 桶与对象增删改查、`ListObjects` V1/V2、对象版本与删除标记（delete marker） |
| 受支持 | 条件请求、`Range`、`CopyObject`、`UploadPartCopy`、对象与桶标签、分片上传、校验和 |
| 受支持 | 预签名 URL、POST policy 上传与 CORS |
| 受支持 | IAM 用户、组、策略与服务账号 |
| 受支持 | SSE-C，以及使用内置静态 KMS 的 AES256 SSE-S3 |
| 受支持 | 通过 PostgreSQL 物理备份与 PITR 统一备份关系数据与对象 |
| 预览 | SQL 事务接口（`silo_api`）、PostgreSQL 原生授权（`silo_bucket`）与 Basic AssumeRole STS |
| 预览 | 生命周期过期与未完成分片清理、对象锁定（保留期与法律保留）与桶硬配额 |
| 预览 | 对象注解（`?annotation`）、ZIP 成员提取（`x-minio-extract`）与热备只读网关 |
| 不支持 | SSE-KMS 与外部 KMS；桶复制与站点复制；远端存储分层迁移与恢复 |
| 不支持 | 纠删码磁盘管理、磁盘修复、S2 对象压缩与外部 etcd IAM 存储 |
| 不支持 | 超过 1 GiB 的对象（默认上限 256 MiB）、高吞吐工作负载，以及自动高可用切换下的 RPO 承诺 |

预览功能随版本一起提供，但后续版本可能在不保证兼容的情况下调整。MVP 使用通用 Silo 控制台（2.6.0），不包含注解管理界面。

## 数据与协议边界 {#boundaries}

| 领域 | PostgreSQL 后端行为 |
| --- | --- |
| PostgreSQL | 16 或更高版本；直接连接；网关使用非超级用户的普通数据库所有者；不支持事务池模式的 PgBouncer |
| S3 对象大小 | 默认上限 256 MiB，初始化存储时最高可设为 1 GiB；同样适用于合并后的分片上传对象 |
| 流式传输 | 分段 `bytea` I/O；默认段大小 8 MiB，可在 1 MiB 至 64 MiB 之间配置 |
| SQL 正文 | 内联读写与复制上限为 `min(存储上限, 256 MiB)`；有界读取 `read_object` 每次调用最多返回 8 MiB |
| 强制删桶 | 原子清理所有版本、删除标记与未完成分片；须同时具备 `s3:DeleteBucket` 与 `s3:ForceDeleteBucket`；对象锁定桶返回 HTTP 405 |
| S3 Select | 具备解析与执行路径并返回明确错误；未纳入 MVP 发布检查清单，使用前需自行核实所需 SQL 与序列化格式 |
| 加密 | 支持 SSE-C 与内置静态 KMS 的 AES256 SSE-S3；拒绝 SSE-KMS 与外部 KMS 请求 |
| IAM 与授权 | 持久化用户、组、策略、服务账号与 Basic AssumeRole STS；可选启用 `IAM AND PostgreSQL 原生授权` |
| 对象锁定 | S3 与 SQL 写入路径共用治理保留、合规保留与法律保留检查；SQL 接口不支持绕过治理保留 |
| 生命周期 | 在数据库租约下执行当前/非当前版本过期、过期删除标记清理与未完成分片终止；拒绝存储分层（transition）规则 |
| 桶配额 | 跨版本原子统计已提交对象正文与注解字节的硬配额；未完成分片在合并完成时计费 |
| 注解 | 自 schema 13 起提供；每个父版本最多 1,000 份 UTF-8 正文，每份 1 B–1 MiB；依赖尚未公开发布的 `silo-pkg` 策略动作 |
| ZIP 提取 | 自 schema 13 起提供；在同一父对象快照上对 ZIP 成员执行只读 `GET`/`HEAD` 与 `ListObjectsV2`，不持久化成员索引 |
| 桶通知 | S3 请求路径触发桶通知并由后台有界投递；直接通过 SQL 写入对象不产生 S3 桶通知 |

校验和算法与请求头见 [S3 接口参考](/docs/s3/reference/s3-api/)，表结构与分段细节见[存储布局](/docs/s3/reference/storage/)。

## 地区与 CORS 行为 {#region-and-cors}

所有网关、客户端签名与 `CreateBucket` 的位置约束必须使用相同的有效地区（见[配置](/docs/s3/reference/configuration/#region-selection)）。桶通知 ARN 包含有效地区：设为 `us-east-1` 时格式为 `arn:minio:sqs:us-east-1:<target-id>:webhook`；地区为空时为 `arn:minio:sqs::<target-id>:webhook`。

当请求带有 `Origin` 时，显式传入的 `Access-Control-Request-Method` 仅用于选择桶 CORS 响应头，不会改变实际 HTTP 方法、签名验证、IAM 或原生授权。桶 CORS 响应的 `Vary` 始终包含 `Origin` 与 `Access-Control-Request-Method`（预检响应还包含 `Access-Control-Request-Headers`）。被拒绝的预检请求返回 HTTP 403 与 `AccessForbidden` 错误。

## 与纠删码模式的差异 {#ec-differences}

PostgreSQL 模式没有本地对象卷、纠删码集合、磁盘仲裁、奇偶校验参数、磁盘修复、存储池扩容或退役操作。持久性与复制由 PostgreSQL 负责，不能直接照搬纠删码模式的配置。

网关不独占物理磁盘容量。逻辑对象用量、数据库物理大小与集群级 WAL 是不同的指标。当物理容量不可用或无权限查询时，控制台与监控端点会将其显示为 `Unknown`，而不会显示为零，也不会把整个数据库磁盘标为 Silo 的独占容量。

连接主库的可写网关会运行后台维护协程，清理已解除关联的注解正文。解除关联会立即释放逻辑配额，物理删除则异步完成。只读备用网关不运行该维护协程。

## 一致性与可用性边界 {#consistency}

对象发布、分片合并、配额核算与保留期检查都在 PostgreSQL 事务中执行。独立的 S3 HTTP 请求彼此是独立事务。通过 `silo_api` 执行的直接 SQL 可以在单个 Read Committed 事务中原子修改业务表和 S3 对象。

每个网关默认最多打开 32 个 PostgreSQL 连接（控制面 4、协调 2、数据面 26）。自 `1d387725c`（2026-11-08）起，单个网关上的并发 S3 API 请求超过 32 个时，超出的请求会排队，最长等待 `SILO_PG_QUEUE_TIMEOUT`（默认 5 秒），超时后返回 **HTTP 503 `SlowDown`**。更早的构建（包括 `299378b` 和 `3c7fdc03`）会立即返回 **HTTP 429 `TooManyRequests`**。容量规划见[配置](/docs/s3/reference/configuration/#concurrency)。

只读备用网关可能读到复制延迟下的旧数据，也可能因 PostgreSQL 恢复冲突而被取消查询。如果客户端在提交阶段断开连接，应用需要自行核对写入结果。将 `pg_dump` 逻辑备份恢复到新集群时，基于角色 OID 的授权映射不会自动保留，详见[备份与恢复](/docs/s3/operations/backup/)。

## 选择 S3 还是 SQL {#s3-vs-sql}

| 需求 | S3 HTTP | 公开 SQL 接口（`silo_api`） |
| --- | --- | --- |
| 与业务表同事务 | 独立 HTTP 请求无法加入业务 SQL 事务 | 在同一个 Read Committed 事务中一起提交或回滚（预览） |
| 调用身份 | S3 IAM，可选与 PostgreSQL 桶权限取交集（`AND`） | PostgreSQL `session_user`、函数执行权限与 `silo_bucket` ACL（拒绝 `SET ROLE`） |
| 对象大小 | 分段流式读写，最高可达存储上限（默认 256 MiB，最大 1 GiB） | 内联正文上限为 `min(存储上限, 256 MiB)`；`read_object` 每次调用最多返回 8 MiB |
| 加密正文 | 支持 SSE-C 与静态密钥 AES256 SSE-S3 | 拒绝读取或复制密文对象；开启默认加密的桶拒绝 SQL 写入 |
| 保留期与法律保留 | 支持完整的 S3 管理接口与显式治理保留绕过 | 执行相同的保留期与法律保留约束，但不提供管理或绕过参数 |
| 对象注解 | 提供独立的 `?annotation` 增删改查与列举接口 | 无注解增删改接口；明文 `copy_object` 在具备权限时可保留源注解 |
| 桶通知 | 触发已配置的 S3 桶事件 | 不产生 S3 桶事件；可靠事件请使用 SQL 事务内的业务 outbox 表 |
| 强制删桶 | 具备 `s3:ForceDeleteBucket` 时支持（对象锁定桶除外） | `drop_bucket` 仅允许删除空桶 |
| 列举对象 | 支持完整的 `ListObjects` V1/V2 与 `ListObjectVersions` 参数 | `list_objects` 使用前缀与键名游标分页，单次最多返回 1,000 行 |
