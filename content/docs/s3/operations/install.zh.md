---
title: "安装"
description: "数据库准备，以及在 Linux 与 macOS 上安装。"
weight: 10
icon: fa-solid fa-download
---

> [!IMPORTANT]
> `pgsilo` PostgreSQL 后端的安装包**尚未公开发布**（`MVP 开发中`），目前不提供公开下载链接。随 Silo 正式版本发布时，MVP 目标交付形态为 `linux/amd64` 与 `linux/arm64` 的 DEB 及 RPM 安装包（`darwin/arm64` 用于本地验证）。已冻结的 2026-10-08 本地检查点（`3c7fdc03`）仅构建了 `linux/arm64` DEB 与 `darwin/arm64` 制品。

本指南介绍如何准备 PostgreSQL 数据库，并在 Linux（systemd）或 macOS 上配置启动 `silo server`。若需对已有数据库执行 schema 升级，请参见[升级](/docs/s3/operations/upgrade/)。

## 1. 准备 PostgreSQL 数据库 {#prepare-database}

准备一套开启 TLS 的 PostgreSQL 16 或更高版本主库（例如 `pg.example.net:5432`）。网关必须直连 PostgreSQL 或连接保留完整会话语义的代理；**严禁**将 `SILO_PG_DSN` 指向事务级连接池模式（transaction-pooling）的 PgBouncer。

在 PostgreSQL 主库上创建非超级用户的普通数据库所有者（`silo_owner`）及专用数据库（`silo`）：

```sql
CREATE ROLE silo_owner LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
\password silo_owner
CREATE DATABASE silo OWNER silo_owner;
```

在 `pg_hba.conf` 中限制网关网段使用 TLS 与 SCRAM 认证：

```text
hostssl silo silo_owner 192.0.2.0/24 scram-sha-256
```

从网关主机验证 TLS 证书校验（`sslmode=verify-full`）以及主库可写状态（`pg_is_in_recovery() = false`）：

```bash
psql 'host=pg.example.net port=5432 dbname=silo user=silo_owner sslmode=verify-full sslrootcert=/path/to/pg-ca.crt' \
  -W -c 'SELECT current_user, current_database(), pg_is_in_recovery();'
```

## 2. 在 Linux（systemd）上安装部署 {#install-linux}

{.steps}
### 安装软件包并校验二进制 {#linux-package}

从源码构建或获取目标架构（`amd64` 或 `arm64`）的 DEB/RPM 软件包后，先校验 SHA-256 摘要再执行安装：

```bash
sha256sum -c SHA256SUMS
sudo dpkg -i ./silo_<version>_<arch>.deb
sha256sum /usr/bin/silo
```

安装包会自动创建 `silo` 系统用户与组。请先完成以下证书与环境配置，再启动服务。

### 安装 TLS 证书与 `/etc/default/silo` {#linux-config}

创建 `/etc/silo` 与 `/etc/silo/certs` 目录，安装 PostgreSQL CA 证书及 S3 服务端 TLS 证书与私钥（`public.crt` 与 `private.key`）：

```bash
sudo install -d -o root -g silo -m 0750 /etc/silo /etc/silo/certs
sudo install -o root -g silo -m 0640 /path/to/pg-ca.crt /etc/silo/postgres-ca.crt
sudo install -o root -g silo -m 0640 /path/to/s3-server.crt /etc/silo/certs/public.crt
sudo install -o root -g silo -m 0640 /path/to/s3-server.key /etc/silo/certs/private.key
```

按以下模板（对应 `silo-pg.env.example`）编写 `/etc/default/silo`（权限 `0640`，属主 `root:silo`），并替换所有占位符：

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

`SILO_PG_QUEUE_TIMEOUT` 自 `1d387725c`（2026-11-08）起生效，更早的构建会忽略它。

URI DSN 中的密码需对特殊字符进行百分号编码。该文件由 systemd `EnvironmentFile` 加载，切勿用 `source` 直接执行。

### 配置 systemd 覆盖单元并启动服务 {#linux-systemd}

安装 systemd 覆盖配置 `/etc/systemd/system/silo.service.d/postgresql.conf`（对应 `silo-pg.conf`），清空默认的磁盘模式参数并以 PostgreSQL 模式启动 `silo server`：

```ini
[Service]
EnvironmentFile=
EnvironmentFile=/etc/default/silo
ExecStart=
ExecStart=/usr/bin/silo server --address :9000 --console-address :9001 --certs-dir /etc/silo/certs
```

重载 systemd 并启动首个可写网关：

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now silo
sudo systemctl status silo --no-pager
sudo journalctl -u silo -n 100 --no-pager
```

首个可写网关连接空数据库时，会在单个事务内执行 schema 14 初始化（迁移 `0001` 至 `0014`）并持久化 `SILO_PG_SEGMENT_SIZE` 与 `SILO_PG_MAX_OBJECT_SIZE`。请确认首个网关初始化成功后再启动其余网关。

## 3. 在 macOS（Apple Silicon）上运行 {#install-macos}

在 Apple Silicon（`darwin/arm64`）上进行本地验证时，将 `public.crt` 与 `private.key` 放入证书目录，并通过交互式输入传入敏感环境变量，避免密码留在命令历史中：

```bash
chmod +x ./silo-darwin-arm64
read -r -s -p 'PostgreSQL DSN: ' SILO_PG_DSN; printf '\n'
read -r -p 'Root access key: ' MINIO_ROOT_USER
read -r -s -p 'Root secret key: ' MINIO_ROOT_PASSWORD; printf '\n'
export SILO_PG_DSN MINIO_ROOT_USER MINIO_ROOT_PASSWORD
export SILO_PG_READ_ONLY=off MINIO_REGION=us-east-1
./silo-darwin-arm64 server --address :9000 --console-address :9001 --certs-dir /path/to/certs
```

## 4. 验证数据库感知健康检查 {#verify-health}

在信任 S3 TLS CA 的客户端上，依次验证只读与可写健康检查端点：

```bash
curl --fail --cacert /path/to/s3-ca.crt https://s3.example.net:9000/minio/health/cluster/read
curl --fail --cacert /path/to/s3-ca.crt https://s3.example.net:9000/minio/health/cluster
```

正常的可写网关在两个端点均返回 HTTP `200`。接下来可参考[快速上手](/docs/s3/quickstart/)或 [SDK 与 CLI 访问](/docs/s3/tutorial/sdk/)创建业务账号与存储桶。
