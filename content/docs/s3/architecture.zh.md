---
title: "架构"
description: "无状态网关、PostgreSQL ObjectLayer、schema，以及读写路径。"
weight: 40
icon: fa-solid fa-diagram-project
---

`pgsilo` 是 Silo 的 PostgreSQL 存储后端（位于 `internal/pgstore` 与 `cmd/pg-*`），以[服务型 API 协议](/docs/concepts/architecture/#protocol-classes)方式提供 S3。无状态的 Silo 网关负责处理 S3 线协议、SigV4 认证、IAM 策略求值、加密以及控制台前端；PostgreSQL 保存对象正文、版本、分片上传状态、桶配置、IAM 状态以及后台维护租约。

```mermaid
flowchart LR
    S3["S3 客户端与控制台"] --> GW["Silo 网关"]
    APP["业务应用"] --> SQL["silo_api 公开 SQL 函数"]
    GW --> PG[("PostgreSQL 主库")]
    SQL --> PG
    PG -->|"物理复制"| REPLICA[("PostgreSQL 备库")]
    RGW["只读 Silo 网关"] --> REPLICA
    GW --> KEYS["外部保管的 TLS 与加密密钥"]
```

## 持久化数据与 schema {#persistent-data}

网关不在本地磁盘保存持久化对象目录。PostgreSQL 默认以 8 MiB 的 `bytea` 分段（可在 1 MiB 至 64 MiB 之间配置）存储对象正文。单个对象默认上限为 256 MiB，初始化存储时最高可设为 1 GiB。对象元数据与正文分段在同一个数据库事务中发布；事务提交前，其他并发读取方看不到未完成的对象。

数据库使用三个职责分明的 schema：

| Schema | 职责 | 业务应用访问方式 |
| --- | --- | --- |
| `silo` | 私有对象正文、元数据、版本、IAM、协调与维护状态 | 不向业务角色授予权限 |
| `silo_api` | 11 个公开的对象与桶操作 SQL 函数 | 显式授予所需函数的 `EXECUTE` 权限 |
| `silo_bucket` | 每个桶对应一个独立的 ACL 权限关系 | 显式授予所需的 `SELECT`、`INSERT`、`DELETE` 等权限 |
{.wide}

桶名与其内部身份及 ACL 关系名不同。删除后再重建同名桶时，系统会生成新的桶身份和新的 `silo_bucket` ACL 关系；原有的权限授予、注解和进行中的请求不会自动继承到新桶。

## 两条访问路径 {#access-paths}

S3 HTTP 请求访问存储前，网关会校验 SigV4 签名、S3 IAM 权限与桶策略。如果启用了联合授权（`IAM AND PostgreSQL 原生授权`），网关还会检查映射角色在 `silo_bucket.<bucket>` 上的 PostgreSQL 权限。每个 S3 HTTP 请求都在独立的数据库事务中执行，不能加入业务应用已打开的 SQL 事务。

SQL 应用使用独立的 PostgreSQL 登录角色连接数据库并调用 `silo_api` 函数，可以在同一个 Read Committed 事务里将业务表修改与对象读写一起提交或回滚。SQL 接口通过 `session_user` 识别调用方，并拒绝 `SET ROLE` 身份切换。数据库所有者（`silo_owner`）及其角色成员不能调用 `silo_api`。

SQL 接口支持的操作范围小于 S3 HTTP：它不提供分片上传接口、注解增删改查、SSE 密文解密、对象锁定管理或治理保留绕过，直接通过 SQL 写入对象也不会触发 S3 桶通知。需要可靠事件投递的应用应在同一 SQL 事务中写入业务自有的 outbox 表。详见 [SQL 接口参考](/docs/s3/reference/sql-api/)。

## 请求、连接与内存 {#connections}

每个网关将 PostgreSQL 连接划分为三个连接池。在默认总连接数 32（`SILO_PG_MAX_CONNS=32`）下，控制池占 4 个、协调池占 2 个、数据池占 26 个：

- **数据池（26）**：处理对象读写、列举与 `CopyObject`（复制操作至少需要占用 2 个数据连接）。
- **控制池（4）**：处理桶配置与元数据查询，防止长时间的大对象传输占满控制操作所需的连接。
- **协调池（2）**：为 IAM 写入事务、`LISTEN`/`NOTIFY` 修订通知通道与租约心跳保留连接。

单个网关上的并发 S3 API 请求超过 32 个时，超出的请求会排队等待空闲名额，最长等待 `SILO_PG_QUEUE_TIMEOUT`（默认 5 秒），排队期间不占用数据库连接；超时后返回 **HTTP 503 `SlowDown`**，SDK 会自动重试。排队机制自 `1d387725c`（2026-11-08）起提供；更早的构建（包括 `299378b` 和冻结的 `3c7fdc03`）会立即返回 **HTTP 429 `TooManyRequests`**。分段 I/O 限制了单个缓冲区的内存占用，但每个并发流仍会占用连接、内存和数据库快照。连接池参数详见[配置](/docs/s3/reference/configuration/)。

## 多网关与权限新鲜度 {#multiple-gateways}

连接同一个 PostgreSQL 主库的多个可写网关共享所有桶、对象与 IAM 状态。每个网关在内存中缓存 IAM 授权状态，并通过 PostgreSQL `LISTEN`/`NOTIFY` 与定期轮询刷新。缓存的 IAM 状态租约上限为 **5 秒**；若网关在租约期限内无法确认最新的修订令牌（revision token），则会按故障关闭（fail-closed）原则拒绝请求。

只读网关（预览功能）可以连接 PostgreSQL 物理备库。备库读取可能存在复制延迟，也可能因恢复冲突而被取消。备库上的授权验证依赖主库可写网关持续写入的控制面心跳，且主备主机之间的时钟偏差不得超过 **500 毫秒**。

主库选举与旧主隔离（fencing）由外部 PostgreSQL 高可用系统（如 Patroni）负责。缓存刷新机制与故障切换步骤见[高可用](/docs/s3/operations/ha/)与 [IAM 控制面](/docs/s3/design/iam-control-plane/)。

## 维护与恢复 {#maintenance}

即使业务应用完全通过 SQL 访问对象，也必须保持至少一个连接 PostgreSQL 主库的可写 Silo 网关在线。可写网关负责维持控制面心跳，并在数据库租约保护下运行生命周期过期清理和无引用注解正文回收任务。只读备用网关无法执行这些后台维护任务。

系统的持久性与恢复依赖 PostgreSQL 的 WAL、物理备份与时间点恢复（PITR），以及在数据库外部妥善保管的 TLS 证书和静态加密密钥。详见[兼容性](/docs/s3/compatibility/)与[存储布局](/docs/s3/reference/storage/)。
