---
title: "快速上手"
description: "构建网关与扩展，创建租户，启动 pgetcd 并检查就绪状态。"
weight: 10
icon: fa-solid fa-rocket
---

本流程从源码构建 `pgetcd` 网关与 `pg_etcd` 扩展，并在开启双向 TLS 的独立 PostgreSQL 18 主库上启动一个租户。支持的 RPC 与运行限制见[兼容性](/docs/etcd/compatibility/)。

## 前提条件 {#prerequisites}

准备 `pgetcd` 源码、Go `1.27.3`、C 编译器，以及带服务端头文件和 PGXS（`pg_config`）的 PostgreSQL `18.6`。此外还需要 `psql`、`curl`，以及向该 PostgreSQL 实例安装扩展的权限。

开始前完成 PostgreSQL 的 TLS 与认证配置：

- PostgreSQL 服务端证书必须匹配 `PGETCD_DSN` 中的主机名或 IP，且网关信任其根 CA。
- `pg_hba.conf` 必须允许角色 `pgetcd_demo_gateway` 通过 TLS 认证。
- 准备下列网关与客户端 mTLS 证书（SAN 指证书的 Subject Alternative Name 字段）：

| 文件 | 要求 | 使用位置 |
| --- | --- | --- |
| `server.crt`、`server.key` | 网关服务端证书与私钥；SAN 包含访问端点的 IP 或 DNS 名称 | 租户 JSON：`tls.certificate`、`tls.private_key` |
| `client-ca.crt` | 签发租户客户端证书的 CA | 租户 JSON：`tls.client_ca` |
| `tenant-client.crt`、`tenant-client.key` | 客户端证书与私钥；URI SAN 为 `spiffe://pgetcd/tenant/demo` | `curl` 与 etcd 客户端 |
| `server-ca.crt` | 签发网关服务端证书的 CA | `curl --cacert` 与客户端 CA 参数 |
{.wide}

私钥与生成的凭据不要放入版本控制。

## 构建网关与扩展 {#build}

在 `pgetcd` 源码目录中执行以下命令，将 `PG_CONFIG` 指向目标 PostgreSQL 18 安装路径：

```bash
export PG_CONFIG=/path/to/postgresql/bin/pg_config
"$PG_CONFIG" --version
go version
mkdir -p .cache/docs-dev
go build -o .cache/docs-dev/pgetcd ./cmd/pgetcd
make -C extension PG_CONFIG="$PG_CONFIG"
make -C extension PG_CONFIG="$PG_CONFIG" install
.cache/docs-dev/pgetcd --version
```

网关二进制生成在 `.cache/docs-dev/pgetcd`。扩展通过 PGXS 构建，将 `pg_etcd.so`、`pg_etcd.control` 与 `pg_etcd--0.1.0.sql` 安装到 `PG_CONFIG` 指定的目录。

## 配置 PostgreSQL {#postgresql}

在 `postgresql.conf` 中把 `pg_etcd` 加入 `shared_preload_libraries`，并登记租户数据库：

```ini
shared_preload_libraries = 'pg_etcd'
pg_etcd.databases = 'pgetcd_demo'
synchronous_commit = on
```

保持 `fsync` 与 `full_page_writes` 开启。重启 PostgreSQL，使 `pg_etcd` 预加载启动器生效。

## 创建租户数据库 {#database}

以管理员身份连接 PostgreSQL，创建属主角色和网关角色，安装扩展，并只授予四个公开 SQL ABI 函数的执行权限：

```sql
CREATE ROLE pgetcd_owner NOLOGIN NOSUPERUSER;
CREATE ROLE pgetcd_demo_gateway LOGIN NOSUPERUSER
  NOCREATEDB NOCREATEROLE NOREPLICATION;
CREATE DATABASE pgetcd_demo;
\connect pgetcd_demo
CREATE EXTENSION pg_etcd;
REVOKE ALL ON DATABASE pgetcd_demo FROM PUBLIC;
GRANT CONNECT ON DATABASE pgetcd_demo
  TO pgetcd_owner, pgetcd_demo_gateway;
GRANT USAGE ON SCHEMA etcd TO pgetcd_demo_gateway;
GRANT EXECUTE ON FUNCTION
  etcd._abi(), etcd._execute(jsonb),
  etcd._tail_v2(bigint, integer), etcd._publication_barrier()
  TO pgetcd_demo_gateway;
```

按实例策略为 `pgetcd_demo_gateway` 配置认证方式（例如客户端证书认证，或在 `psql` 中用 `\password pgetcd_demo_gateway` 设置密码）。

在同一个会话中读取数据库身份与就绪状态：

```sql
BEGIN ISOLATION LEVEL READ COMMITTED;
SET LOCAL synchronous_commit = on;
SELECT etcd._execute(
  '{"abi":"1","method":"diag.status","request":{}}'::jsonb
);
COMMIT;
```

按三步核对返回结果：

1. 确认 `COMMIT` 正常完成，没有报错，也没有取消同步复制等待的警告。
2. 确认 `response.ready`、`response.primary` 与 `response.lease_ready` 均为 `true`。
3. 记录 `header.cluster_id` 与 `header.member_id` 的十进制字符串值，用于租户配置文件。
{.steps}

若 `response.ready` 为 `false`，查看 `response.not_ready_reasons`。若提示租约后台进程正在重建，稍等后重新执行上述完整事务；其他原因见[故障排查](/docs/etcd/operations/troubleshooting/#readiness)。

## 启动网关 {#gateway}

参照[租户配置示例](/docs/etcd/reference/configuration/#tenant)创建 `.cache/docs-dev/tenant.json`。将 `cluster_id` 与 `member_id` 的占位值 `"1"` 替换为 `diag.status` 返回的十进制字符串，将 `database` 设为 `pgetcd_demo`、`role` 设为 `pgetcd_demo_gateway`，并填入实际证书路径。

设置开启 `verify-full` 的 `PGETCD_DSN` 并启动 `pgetcd`：

```bash
export PGETCD_DSN='host=127.0.0.1 port=5432 dbname=pgetcd_demo user=pgetcd_demo_gateway sslmode=verify-full sslrootcert=/path/to/postgres-ca.crt'
.cache/docs-dev/pgetcd --tenant-config .cache/docs-dev/tenant.json
```

若 PostgreSQL 要求客户端证书，在 `PGETCD_DSN` 中追加 `sslcert` 与 `sslkey`。网关在打开监听端口前，会依次校验 SQL ABI、持久化的集群与成员身份，以及 Lease 后台进程就绪状态。

在另一个终端使用租户客户端证书访问诊断端口的就绪接口：

```bash
curl --cacert /path/to/server-ca.crt \
  --cert /path/to/tenant-client.crt \
  --key /path/to/tenant-client.key \
  https://127.0.0.1:2381/readyz
```

就绪时返回 `{"health":true}`。接下来可继续阅读 [etcdctl 与 Go clientv3 教程](/docs/etcd/tutorial/)。

> [!NOTE]
> 本流程已在 `v0.1.0-rc1`（提交 `7e43446`）和 `v0.1.0-rc2`（提交 `81691bc`）的验证中，在 Linux amd64 与 PostgreSQL 18.6 上按客户端证书认证加同步备库的配置端到端跑通。
