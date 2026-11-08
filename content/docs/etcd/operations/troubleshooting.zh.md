---
title: "排障"
description: "常见故障的现象与处理，包括候选版本的已知问题。"
weight: 20
icon: fa-solid fa-stethoscope
---

排查问题时，先记录网关版本（`pgetcd --version`）、源码提交、命令行参数以及带时间戳的完整报错信息。公开问题报告中切勿包含数据库密码、私钥或租户原始业务数据。

## 启动失败 {#startup}

| 现象 | 原因与处理方式 |
| --- | --- |
| `select exactly one...` | 在 `--tenant-config`、`--p0-fixture`、`--qualification-config` 中只选一个模式参数，并删掉多余的位置参数 |
| `PGETCD_DSN required` | 为网关进程设置 `PGETCD_DSN` 环境变量 |
| `invalid tenant configuration` | 检查 JSON 语法、未知或重复字段、字段类型，以及 `65,536` 字节文件大小上限 |
| 监听地址被拒绝 | `listen` 与 `diagnostics_listen` 必须使用显式 `IP:端口` 且为两个不同的非零端口 |
| `tenant storage configuration rejected` | 确认 `PGETCD_DSN` 的数据库名、用户名与租户 JSON 一致，且所有连接地址均启用 `sslmode=verify-full` |
| 启动 ABI、身份或就绪检查失败 | 检查是否已执行 `CREATE EXTENSION pg_etcd`、表中 `cluster_id` / `member_id` 是否匹配、实例是否为主库，以及 `pg_etcd.databases` 配置 |
| 启动认证超时（deadline reached） | 10 秒启动校验在等待 `COMMIT` 时超时；排查 PostgreSQL 锁等待或同步复制备库阻塞 |
{.wide}

网关启动时为 SQL ABI、持久化身份与租约就绪校验预留 10 秒。只有当事务正常提交且返回 `ready = false`（例如 Lease 后台进程正在重建）时才会轮询重试；遇到 SQL 报错或未知 `COMMIT` 结果时不会自动重试。

## TLS 与认证失败 {#tls}

将客户端到网关、网关到 PostgreSQL 两条 TLS 链路分开排查：

1. **客户端到网关（`listen` 与 `diagnostics_listen`）**：
   - 确认客户端证书由 `tls.client_ca` 签发，且包含精确的 URI SAN `spiffe://pgetcd/tenant/<tenant>`。
   - 若设置了 `tls.server_name`，确认客户端访问的是该精确域名并发送匹配的 SNI；若 `tls.server_name` 为空，确认 `public_urls` 及服务端证书的 IP SAN 与客户端访问的 IP 一致。
2. **网关到 PostgreSQL（`PGETCD_DSN`）**：
   - 确认 `sslmode=verify-full`、`sslrootcert` 以及 PostgreSQL 服务端证书的主机名匹配。
   - 检查 `PGETCD_DSN` 中的每一个候选连接地址；只要存在明文或不验证主机名的回退项，网关就会拒绝启动。
   - 区分 SQL 客户端证书（用于 PostgreSQL `pg_hba.conf` 的 `sslcert` / `sslkey`）与 etcd 租户客户端证书，不要混用。

## 未就绪（503 / Unavailable） {#readiness}

当 `/livez` 返回 `200 OK`，但 `/readyz` 返回 `503`（`{"health":false}`）且 gRPC 请求返回 `Unavailable: tenant is not ready` 时，以数据库管理员身份执行 `diag.status` 查看具体原因：

```sql
BEGIN ISOLATION LEVEL READ COMMITTED;
SET LOCAL synchronous_commit = on;
SELECT etcd._execute(
  '{"abi":"1","method":"diag.status","request":{}}'::jsonb
);
COMMIT;
```

重点检查 `response.not_ready_reasons` 及相关状态字段：

- **`lease_rebuilding`**：`pg_etcd` 后台工作进程正在启动后重建完整租约 TTL。稍等重建完成后重新执行上述事务即可。
- **`worker_unavailable`**：检查 `shared_preload_libraries` 是否包含 `pg_etcd`、数据库名是否已列入 `pg_etcd.databases`（最多 8 个库），以及 `max_worker_processes` 是否有足够的空闲后台进程槽位。
- **`primary_required`**：所连接的 PostgreSQL 实例处于备库恢复状态（`pg_is_in_recovery()` 为 `true`）。将 `PGETCD_DSN` 指向新主库并重启网关。
- **`identity_mismatch`、`schema_mismatch` 或 `profile_mismatch`**：`etcd.meta` 表中的 `cluster_id`、`member_id` 或扩展版本与网关配置不一致。在数据库恢复或切换后，先核实连接的是否为目标数据库，不要为了绕过检查随意修改 `tenant.json` 中的 ID，否则会破坏客户端修订历史。

## 容量与 Watch 报错 {#capacity}

- **KV 或租约调用返回 `ResourceExhausted`**：对照[资源限制](/docs/etcd/compatibility/#limits)检查请求（gRPC 接收上限 `1.5 MiB`、写入键上限 `2,048` 字节、KV 响应树上限 `8 MiB`、单个完整修订上限 `4,096` 个事件与 `8 MiB`、单库 `1,024` 个租约、单租约 `4,096` 个键）。注意将键绑定到租约时，还会预检该租约未来整批撤销时生成的修订是否会超出 `8 MiB` / `4,096` 个事件的预算。
- **Watch 流返回 `ResourceExhausted` 或 `Unavailable`**：消费过慢的客户端可能耗尽单流队列或租户的 `watch_max_tenant_bytes` 字节预算。处理完已有事件后从 `最后完整处理的修订号 + 1` 重连；若历史已被压缩，则重新读取 `Range` 快照再建立新 Watch。另外，在同一条 gRPC 流上注册显式未来修订 `start_revision > R` 的 watcher 会阻塞整条流的进度通知，直到追上该修订或取消该 watcher。

## 未知 COMMIT 结果 {#unknown-commit}

如果网关与 PostgreSQL 之间的连接在 `COMMIT` 阶段断开、超时或被取消，该事务在 PostgreSQL 内部可能已经提交，也可能已回滚。

- 网关在未确认同步 `COMMIT` 成功前绝不发布缓冲响应，也绝不自动重放未知结果的事务。
- 客户端在重试非幂等写入前，必须先通过 `Range` 读取当前键值状态，或使用带 `version` / `mod_revision` 条件比较的 `Txn`（Compare-and-Swap）确认前一次写入是否已经生效。盲目重试会导致写入执行两次并额外消耗一个修订号。

## v0.1.0-rc2 已知问题规避 {#known-issues}

| `v0.1.0-rc2` 现象 | 原因与规避方法 |
| --- | --- |
| 持续高写入期间 Watch 事件到达较晚 | Watch 读取器每个 `_tail_v2` 事务只读一个修订，并与客户端请求共用发布槽位；接近吞吐上限（实测主机约 600 次/秒）时会落后。流不会断开，写入回落后会追上。若在意 Watch 延迟，请让持续写入速率低于这一水平。 |
| 请求返回 `ResourceExhausted: publication capacity exhausted` | 单个网关收到的并发请求超过 `pool_size`，部分请求排队超过 5 秒仍未拿到槽位。请调大 `pool_size`、增加网关或降低客户端并发；客户端应退避后重试。 |
| 加载 `pg_etcd.so` 报 `GLIBC_2.38 not found` | 预构建扩展包基于 Debian 13（`glibc` 2.38+）编译。在 EL8/EL9、Debian 12 或 Ubuntu 22.04 上请从源码编译扩展（`make -C extension`）。 |
| 启动日志打印 `"P1 incomplete"` | 过时的日志字符串；可通过 `/version` 与 `SELECT etcd._abi()` 核实实际版本。 |
{.wide}

`v0.1.0-rc2` 修复了 `rc1` 的两个问题：客户端请求占满 `pool_size` 时网关不再撤销就绪状态，`etcdctl endpoint health` 也会显示 healthy。如果 `/readyz` 仍返回 `503`，网关日志中的 `tenant readiness withdrawn: <原因>` 会给出原因。

## 构建与测试脚本问题 {#tests}

- 在 Linux 上，16 个需要 root 权限或 cgroup 挂载的 P3 测试已通过 `pgetcd_p3` 编译标签隔离，常规 `go test ./...` 不会误跑失败。
- 仓库内的历史 SQL 与 P2 测试脚本（`tests/sql/run-p1-native.py` 及 P2 存储脚本）仍写死了旧的 P1 2 MiB 输出上限、macOS `.dylib` 后缀或 Homebrew 路径；说明见[状态——已知问题](/docs/etcd/status/#known-issues)。
