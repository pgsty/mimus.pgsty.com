---
title: "安全"
description: "租户 mTLS、证书身份、数据库角色与授权。"
weight: 40
icon: fa-solid fa-user-shield
---

每个 pgetcd 网关进程通过 mTLS 认证单一租户主体，并使用受限的 SQL 角色连接该租户固定的 PostgreSQL 数据库。当前未实现 etcd `Auth` 服务、RBAC 角色或按键授权。

## 客户端到网关 {#client}

gRPC 监听器要求 TLS 1.2 或更高版本，并强制验证客户端证书（`RequireAndVerifyClientCert`）。使用 `tls.client_ca_file` 完成 X.509 证书链校验后，网关还要求客户端证书的 URI 主题备用名称（URI SAN）与租户配置的 `tls.client_uri` 完全一致。

标准 URI 格式为 `spiffe://pgetcd/tenant/<tenant_id>`。仅由同一 CA 签发并不足够：携带其他租户 URI SAN 的合法证书会在 TLS 握手阶段被拒绝。若配置了 `tls.server_name`，客户端还必须发送完全一致的 SNI 主机名；直接连接 IP 字面量则要求服务端证书包含匹配的 IP SAN。

运维 HTTP 监听器（`listen_http`）执行完全相同的租户 mTLS 策略。`/livez`、`/readyz`、`/health`、`metrics` 和 `/version` 都不是匿名探测端点。HTTP 诊断使用独立的 HTTP/1.1 监听器，而 etcd 应用 RPC 使用 `listen_grpc` 上基于 HTTP/2 的 gRPC。

内部 `-p0-fixture` 标志仅允许绑定显式指定的本地回环 IP（`127.0.0.1` 或 `::1`）并使用明文通信。它仅用于早期本地可行性测试夹具，不提供租户 mTLS 或生产 Watch 服务。

## 网关到 PostgreSQL {#postgres}

租户配置文件固定了 `db_name` 和 `role`，环境变量 `PGETCD_DSN` 必须解析为完全相同的数据库和角色。客户端请求、gRPC 元数据与键前缀都无法切换到其他数据库或角色。

在生产租户模式下，`PGETCD_DSN` 中的每一个 PostgreSQL 连接目标都必须使用 `sslmode=verify-full` 验证证书链与主机名。除非在本地开发测试时显式传入 `-allow-insecure-pg-tls`，否则明文或未验证主机名的连接配置（`disable`、`allow`、`prefer`、`require`、`verify-ca`）均会被拒绝。DSN 从环境变量读取，不会在公开诊断或错误消息中回显。

网关启动配置检查本身不授予 SQL 权限。运维人员必须在 PostgreSQL 中分别配置两个非超级用户角色：

- **`pgetcd_owner`（`NOLOGIN`）**：拥有 `etcd` schema、七张持久表及 `SECURITY DEFINER` 函数，不具备超级用户、流复制或登录权限。
- **网关运行角色（`LOGIN`）**：仅授予租户数据库的 `CONNECT` 权限、`etcd` schema 的 `USAGE` 权限，以及 `etcd._abi()`、`etcd._execute(jsonb)`、`etcd._tail_v2(bigint, integer)` 和 `etcd._publication_barrier()` 的 `EXECUTE` 权限。严禁拥有扩展、加入 `pgetcd_owner` 或直接读写底层表。

扩展安装脚本默认撤销 `PUBLIC` 权限。若向网关角色授予宽泛的 schema 权限或将其加入 `pgetcd_owner`，会破坏这一权限边界。

## 资源准入 {#resources}

网关进程限制并发 TCP 连接数、gRPC 消息大小（输入 `2 MiB`、输出 `8 MiB`）、响应发布槽位（`max_inflight = 64`）、Watch 队列容量（`queue_capacity = 128`）以及单连接最大流数（`max_streams_per_conn = 256`）。在 PostgreSQL 内部，`pg_etcd` 在提交变更前检查单次响应大小和完整修订字节预算。

这些检查作用于请求与流层；响应大小上限不能约束 PostgreSQL 查询总内存、临时磁盘溢写、WAL 增长或操作系统级进程总内存。尝试在实验性原生 P3 分支中对 Go 运行时冷启动与 Linux 内核内存实行逐字节记账的探索见[冻结的原生路线](/docs/etcd/design/native-line/)。

优雅关闭会保留进行中操作的资源所有权。客户端取消或超时绝不会释放 `COMMIT` 仍在执行中的 PostgreSQL 连接，Watch 发送协程占用的内存配额也必须等该协程实际退出后才会释放。

## 主库授权与隔离 {#authority}

双向 TLS 只能认证通信对端身份，不能证明目标 PostgreSQL 实例是当前唯一有效的主库。在网络分区场景下，SQL `pg_is_in_recovery()` 查询、可达的 TCP 地址或缓存的主库记录都无法替代主库隔离（fencing）。

多节点部署所需的主库授权核验、旧路由退役与脑裂隔离被归入 MVP 之后的 [HA 路线](/docs/etcd/design/ha-roadmap/)。

## 验证边界 {#evidence}

在 `v0.1.0-rc2`（提交 `81691bc`，Linux amd64，PostgreSQL 18.6，2026-11-08）上，`internal/transport` 的 mTLS 测试（包括拒绝其他租户的信任链与 SNI）全部通过，`etcdctl` 探针也确认其他租户的有效证书会被拒绝。冻结的 P1 单主候选（`e37e197`，2026-10-08）在集成测试中验证了租户 mTLS 强制校验、跨租户 URI SAN 拒绝、SNI 检查与受限数据库角色边界。

源码：`internal/transport/mtls.go`、`internal/tenant/config.go`、`internal/pgstore/tenant.go`、`cmd/pgetcd/main.go`、`extension/pg_etcd--0.1.0.sql`。
