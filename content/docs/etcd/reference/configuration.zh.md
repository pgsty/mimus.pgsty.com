---
title: "配置"
description: "租户配置、监听器、连接池与扩展设置。"
weight: 10
icon: fa-solid fa-sliders
---

通过 `pgetcd --tenant-config FILE` 与环境变量 `PGETCD_DSN` 启动租户网关。网关仅在启动时读取一次 JSON 配置文件；修改配置后需重启进程。

## 租户 JSON 文件 {#tenant}

以下示例配置一个开发租户。将持久化的 `cluster_id` 与 `member_id` 占位值替换为[创建租户数据库](/docs/etcd/quickstart/#database)时 `diag.status` 返回的十进制字符串，并填入实际证书路径与监听地址：

```json
{
  "tenant": "demo",
  "listen": "127.0.0.1:2379",
  "diagnostics_listen": "127.0.0.1:2381",
  "database": "pgetcd_demo",
  "role": "pgetcd_demo_gateway",
  "cluster_id": "1",
  "member_id": "1",
  "member_name": "demo-1",
  "public_urls": ["https://127.0.0.1:2379"],
  "tls": {
    "certificate": "/etc/pgetcd/server.crt",
    "private_key": "/etc/pgetcd/server.key",
    "client_ca": "/etc/pgetcd/client-ca.crt",
    "client_uri": "spiffe://pgetcd/tenant/demo",
    "server_name": ""
  },
  "pool_size": 32,
  "max_streams": 32,
  "max_rpc_connections": 64,
  "watch_max_tenant_bytes": 134217728,
  "watch_progress_notify_interval": "10m"
}
```

租户文件必须只包含一个 JSON 对象，大小不超过 `65,536` 字节。未知字段、重复键和尾随 JSON 值都会被拒绝。

| 字段 | 规则 |
| --- | --- |
| `tenant` | `1`–`63` 个字符；以小写 ASCII 字母开头，其余为小写字母、数字或 `-` |
| `listen`、`diagnostics_listen` | 两个不同的显式 `IP:端口` 地址（端口 `1`–`65535`）；均为必填项，无内置默认值 |
| `database`、`role`、`member_name` | 必填非空字符串 |
| `cluster_id`、`member_id` | 非零 `uint64` 的规范十进制字符串；启动时与数据库 `etcd.meta` 表核对 |
| `public_urls` | `1`–`16` 个不重复的 `https://` URL；不得包含凭据、查询参数或片段，路径为空或 `/` |
| `tls` | 服务端证书、私钥、客户端 CA、精确的租户 URI SAN 及可选的 SNI 主机名 |
{.wide}

每个网关进程将其监听端点固定绑定到配置的 `database` 与 `role`，请求中的键名或 gRPC 元数据无法切换到其他数据库。`cluster_id` 与 `member_id` 是数据库持久化身份，网关重启时切勿重新生成随机 ID。

## TLS 与数据库连接 {#tls}

- **客户端到网关**：网关要求 TLS 1.2 及以上版本，且客户端证书必须由 `tls.client_ca` 签发并包含精确的 URI SAN `spiffe://pgetcd/tenant/<tenant>`。其他租户的合法证书也会被拒绝。gRPC 端口（`listen`）与 HTTP/1.1 诊断端口（`diagnostics_listen`）执行完全相同的客户端证书校验。
- **SNI 与端点匹配**：使用 DNS 域名端点时，将 `tls.server_name` 设为该精确主机名，并在所有 `public_urls` 中使用同一主机名；客户端必须发送匹配的 SNI。使用显式 IP 端点时，将 `tls.server_name` 留空，并在 `public_urls` 中使用 IP。
- **网关到 PostgreSQL（`PGETCD_DSN`）**：`PGETCD_DSN` 连接的数据库名与角色必须同租户 JSON 的 `database`、`role` 完全一致。DSN 中的每个连接地址都必须启用带证书链和主机名校验的 TLS（如 `sslmode=verify-full sslrootcert=/path/to/ca.crt`）；若 PostgreSQL 要求客户端证书认证，还需附加 `sslcert` 与 `sslkey`。任何明文或不校验主机名的回退配置都会在启动时直接报错退出。

## 容量与时间参数 {#capacity}

| 字段 | 默认值（省略或为 `0` 时） | 允许范围 |
| --- | --- | --- |
| `pool_size` | `32` | `1`–`256` 个 PostgreSQL 连接 / 发布槽位 |
| `max_streams` | `32` | `1`–`1,024` 条并发 Watch 流 |
| `max_rpc_connections` | `64` | `1`–`4,096` 条 TCP 连接（在 TLS 握手前限制） |
| `watch_max_tenant_bytes` | `134,217,728`（128 MiB） | `68,681,728`–`1,073,741,824` 字节（默认流限制下） |
| `watch_progress_notify_interval` | `"10m"` | 不小于 `1ms` 的时间长度字符串 |
{.wide}

- **发布槽位（`pool_size`）**：每个活动请求在同步 `COMMIT` 结果确定前都会占用一个槽位。从 `v0.1.0-rc2` 起，槽位全忙时请求最多排队 5 秒，仍未轮到才返回 `ResourceExhausted`；就绪检查使用另一个专用槽位。请按单个网关的预期并发设置 `pool_size`。`v0.1.0-rc1` 中就绪检查与客户端共用这组槽位，请求会被立即拒绝。
- **Watch 字节预算（`watch_max_tenant_bytes`）**：最低预算包含 32 MiB 的 `_tail_v2` 读取预留、32 MiB 的流缓冲和 1.5 MiB 的请求信封预留。该值限制序列化后的事件数据量，不代表 Go 进程总 RSS。
- **HTTP/2 keepalive**：固定使用 5 秒最小 ping 间隔，且在没有活动流时禁止发送 ping。

## PostgreSQL 扩展参数 {#postgresql}

在 `postgresql.conf` 中加载 `pg_etcd`，并指定由扩展监控 Lease 后台工作进程的租户数据库：

```ini
shared_preload_libraries = 'pg_etcd'
pg_etcd.databases = 'pgetcd_demo'
synchronous_commit = on
```

| 参数 | 规则 |
| --- | --- |
| `shared_preload_libraries` | 必须包含 `pg_etcd`，以便随 postmaster 启动 Lease 守护启动器 |
| `pg_etcd.databases` | 逗号分隔的 `1`–`8` 个不同数据库名（每个 `1`–`63` 字节；加双引号可保留大小写） |
| `pg_etcd.database` | 单数据库别名，与 `pg_etcd.databases` 互斥 |
| `max_worker_processes` | 必须为 `pg_etcd` 启动器及每个受管数据库各 1 个 Lease 工作进程留出足够的后台进程槽位 |
| `synchronous_commit` | 必须设为 `on`（同时保持 `fsync = on`、`full_page_writes = on`） |
{.wide}

修改 `shared_preload_libraries`、`pg_etcd.databases` 或 `pg_etcd.database` 需要重启 PostgreSQL。执行 `CREATE EXTENSION pg_etcd` 前，需先创建 `pgetcd_owner NOLOGIN NOSUPERUSER` 角色，并只向网关登录角色授予 `USAGE ON SCHEMA etcd` 与四个公开 ABI 函数的 `EXECUTE` 权限（见 [SQL ABI](/docs/etcd/reference/sql/#boundary)）。

## 命令行参数 {#entry}

| 选项 | 用途 |
| --- | --- |
| `--tenant-config FILE` | 生产/MVP 模式：从 `FILE` 读取配置并启动双向 TLS 租户网关（需设置 `PGETCD_DSN`） |
| `--version` | 打印网关版本（`0.1.0`）并退出 |
| `--p0-fixture` | 内部测试模式：在回环地址启动历史明文 P0 测试夹具（需设置 `PGETCD_DSN`） |
| `--listen ADDRESS` | 内部测试选项：指定 `--p0-fixture` 的监听地址（默认 `127.0.0.1:12379`；不覆盖 `--tenant-config`） |
| `--qualification-config FILE` | 内部测试模式：运行开发期 Owner/watchdog 诊断 |
{.wide}

启动服务时必须在 `--tenant-config`、`--p0-fixture` 与 `--qualification-config` 中三选一，且不接受位置参数。
