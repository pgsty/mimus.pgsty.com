---
title: "快速上手"
description: "安装 pgredis 0.1.0，配置 PostgreSQL，启动网关并执行 PING、SET、GET。"
weight: 10
icon: fa-solid fa-rocket
---

本指南在本地 PostgreSQL 18 实例上安装 **pgredis 0.1.0**（扩展 schema `0.54`，ABI `3`，候选版本 `v0.1.0-rc1`），并通过 `redis-cli` 与 SQL 执行 `PING`、`SET` 和 `GET`。开始前请先查阅[兼容性](/docs/redis/compatibility/#scope)，确认业务所需的命令均在支持范围内。

> [!NOTE]
> `v0.1.0-rc1`（2026-11-08，提交 `11411411d72ab45456904cc602cefbb13b68ff25`）尚未公开发布，目前没有公开下载。请使用本地构建的开发包，或直接从源码构建安装。

## 前提条件 {#prerequisites}

- 使用开发包安装时需 Debian 13（`amd64` 或 `arm64`）；从源码构建可使用 Linux 或 macOS 主机。
- PostgreSQL 18（已在 18.6 上测试）及 `pg_config`（Debian 下由 `postgresql-server-dev-18` 提供）。
- 一个可修改配置并重启的专用 PostgreSQL 实例，且具备超级用户权限（`pg_redis` 要求 `superuser = true` 与 `shared_preload_libraries`）。
- Python 3（用于运行开发包内的 `install.py`）与 `redis-cli`。

## 1. 安装网关与扩展 {#install}

如果已有 `v0.1.0-rc1` 开发归档包（`pgredis-0.1.0-pg18.6-debian13-amd64.tar.gz` 或 `pgredis-0.1.0-pg18.6-debian13-arm64.tar.gz`），先核对 SHA-256（`amd64` 为 `d72fdcb4f40d429e5b650d0671105c923db7ceb4425b50f68d45eea0d61e2ba8`；`arm64` 为 `4dcc546ef4c0562eb0b69500c0bbb43f664c3b955259ccde92900ef52e269cd7`），再运行包内安装器：

```sh
pgredis_archive=pgredis-0.1.0-pg18.6-debian13-amd64.tar.gz
sha256sum "$pgredis_archive"
tar -xzf "$pgredis_archive" install.py
python3 -E install.py "$PWD/$pgredis_archive" \
  --pg-config /usr/lib/postgresql/18/bin/pg_config \
  --gateway-path /usr/local/bin/pgredis
pgredis -version
```

如果从源码工作树直接构建，可在仓库根目录执行 `make build` 编译网关与扩展，再执行 `make -C extension PG_CONFIG=/usr/lib/postgresql/18/bin/pg_config install` 安装扩展。

`pgredis -version` 应输出 `pgredis 0.1.0`。

## 2. 配置 PostgreSQL {#configure}

在 `postgresql.conf` 中加入以下配置。如果 `shared_preload_libraries` 已有其他模块，将 `pg_redis` 追加到原列表中：

```ini
shared_preload_libraries = 'pg_redis'
pg_redis.maintenance_database = 'postgres'
pg_redis.maintenance_role = 'postgres'
max_prepared_transactions = 8
synchronous_commit = on
```

在 `pg_hba.conf` 中为应用角色配置 SCRAM 认证，并放在范围更宽的规则之前：

```text
host  pgredis_demo  pgredis_app  127.0.0.1/32  scram-sha-256
```

重启 PostgreSQL，使 `shared_preload_libraries` 与 `max_prepared_transactions` 生效。

## 3. 创建数据库、扩展与角色 {#database}

以超级用户连接 PostgreSQL，创建数据库、扩展及应用角色：

```sql
CREATE DATABASE pgredis_demo;
\connect pgredis_demo
CREATE EXTENSION pg_redis;
SET password_encryption = 'scram-sha-256';
CREATE ROLE pgredis_app LOGIN;
\password pgredis_app
GRANT CONNECT, TEMPORARY ON DATABASE pgredis_demo TO pgredis_app;
GRANT USAGE ON SCHEMA redis TO pgredis_app;
GRANT EXECUTE ON FUNCTION
  redis._authorize(), redis._abi_version(), redis._read(), redis._write(),
  redis._dispatch(bytea[], integer), redis._dispatch(bytea[], integer, integer),
  redis._dispatch_single(bytea[], integer, integer), redis._pool_reset(),
  redis.command(text[], integer), redis.command_bin(bytea[], integer)
TO pgredis_app;
```

核对已安装的扩展 schema 版本与 ABI：

```sql
SELECT extversion FROM pg_extension WHERE extname = 'pg_redis';  -- 0.54
SELECT redis._abi_version();                                     -- 3
```

上述授权允许执行普通数据读写、事务、阻塞命令与 Pub/Sub，但不包含 `FLUSHALL`、`INFO`、`CONFIG`、`MONITOR` 等管理命令权限。

## 4. 启动网关并执行命令 {#gateway}

使用 Mimus 规划的 Redis 端口 `6379` 启动网关，并连接本地 `5432` 端口的 PostgreSQL：

```sh
pgredis -listen 127.0.0.1:6379 -default-user pgredis_app \
  -pg 'postgres://127.0.0.1:5432/pgredis_demo?sslmode=disable'
```

> [!NOTE]
> 若省略 `-listen` 与 `-pg`，`pgredis` 二进制默认监听 `127.0.0.1:56379` 并连接 `postgres://127.0.0.1:55432/pgredis`。建议显式传入参数以匹配实例端口和库名。

在另一个终端中用 `redis-cli` 执行 `PING`、`SET` 与 `GET`：

```sh
redis-cli -p 6379 --user pgredis_app --askpass PING
redis-cli -p 6379 --user pgredis_app --askpass SET greeting hello
redis-cli -p 6379 --user pgredis_app --askpass GET greeting
```

按提示输入 `pgredis_app` 的密码，命令依次返回 `PONG`、`OK` 与 `hello`。数据保存在 `pgredis_demo` 库中，因此 SQL 会话可以直接读取同一个键：

```sql
SELECT convert_from(redis.command(ARRAY['GET', 'greeting']), 'UTF8');
```

## 部署说明 {#notes}

- **非回环地址必须启用 TLS。** 当 `-listen` 绑定非回环地址时，必须同时配置 `-tls-cert` 与 `-tls-key`，否则网关拒绝启动。
- **每个数据库只运行一个网关。** 每个 PostgreSQL 数据库对应一个 `pgredis` 网关进程；多个网关连接同一个数据库尚未验证。
- **写命令串行化。** 除普通 `GET` 与 `SET` 外，写命令在提交前持有库级排他锁；见[按数据库串行](/docs/redis/compatibility/#serialization)。
- **升级扩展 schema。** 从 `0.52` 或 `0.53` 升级时，替换二进制文件后在每个数据库中执行 `ALTER EXTENSION pg_redis UPDATE TO '0.54';`。
