---
title: "安装"
description: "从软件包安装网关与扩展，以及安装后的检查。"
weight: 10
icon: fa-solid fa-download
---

`pgredis` 当前处于候选版本 `v0.1.0-rc1`（产品版本 `0.1.0`、扩展 schema `0.54`、ABI `3`，提交 `11411411d72ab45456904cc602cefbb13b68ff25`，2026-11-08），尚未提供公开下载链接或 apt/rpm 软件源。你可以从针对 PostgreSQL 18.6 构建的本地 Linux 开发归档包安装，也可以直接[从源码构建](/docs/redis/operations/build/)。

## 候选归档包 {#packages}

`v0.1.0-rc1` 开发归档包面向 Debian 13（trixie）与 PGDG 的 PostgreSQL 18.6：

{.wide}
| 归档包 | 平台 | 大小（字节） | SHA-256 |
| --- | --- | --- | --- |
| `pgredis-0.1.0-pg18.6-debian13-amd64.tar.gz` | Linux `x86_64`，glibc 2.41 | `9,321,730` | `d72fdcb4f40d429e5b650d0671105c923db7ceb4425b50f68d45eea0d61e2ba8` |
| `pgredis-0.1.0-pg18.6-debian13-arm64.tar.gz` | Linux `aarch64`，glibc 2.41 | `8,574,419` | `4dcc546ef4c0562eb0b69500c0bbb43f664c3b955259ccde92900ef52e269cd7` |
{.wide .expand}

每个归档包的顶层包含以下成员：

- `bin/pgredis`：Redis 线协议网关可执行文件
- `lib/pg_redis.so`：PostgreSQL 18 C 扩展动态库（ABI `3`）
- `share/extension/pg_redis.control` 与 `share/extension/pg_redis--*.sql`：基础脚本（`0.1`）以及直至 `0.54` 的升级脚本
- `licenses/`：项目、Redis 及依赖的许可文件
- `install.py` 与 `manifest.json`：安装器，以及记录每个成员 SHA-256、大小和权限的文件清单

## 安装步骤 {#install}

{.steps}
1. ### 校验归档包哈希

   解压前核对归档包的 SHA-256：

   ```bash
   pgredis_archive=pgredis-0.1.0-pg18.6-debian13-amd64.tar.gz
   sha256sum "$pgredis_archive"
   mkdir pgredis-package
   tar -xzf "$pgredis_archive" -C pgredis-package
   ```

2. ### 运行安装器

   `install.py` 检查主机是 `x86_64` 或 `aarch64` 的 Debian 13、`pg_config --version` 报告 PostgreSQL 18.6，并核对每个成员与 `manifest.json` 一致，然后将二进制与扩展文件复制到对应目录：

   ```bash
   sudo python3 -E pgredis-package/install.py \
     "$PWD/$pgredis_archive" \
     --pg-config /usr/lib/postgresql/18/bin/pg_config \
     --gateway-path /usr/local/bin/pgredis
   ```

   安装器会将 `pgredis` 写入 `/usr/local/bin/pgredis`，将 `pg_redis.so` 写入 `pg_config --pkglibdir`，并将控制文件与 SQL 脚本写入 `pg_config --sharedir`/extension。

3. ### 在 PostgreSQL 中创建扩展

   以超级用户连接目标 PostgreSQL 18 数据库并启用扩展：

   ```sql
   CREATE EXTENSION pg_redis;
   SELECT extversion FROM pg_extension WHERE extname = 'pg_redis';
   SELECT redis._abi_version();
   ```

   确认 `extversion` 返回 `0.54`，且 `redis._abi_version()` 返回 `3`。

## 启动与核对 {#verify}

启动网关并连接目标数据库。Mimus 将 Redis 端口规划为 `6379`（若省略参数，`pgredis` 二进制默认监听 `-listen 127.0.0.1:56379` 并连接 `-pg postgres://127.0.0.1:55432/pgredis`）：

```bash
/usr/local/bin/pgredis \
  -listen 127.0.0.1:6379 \
  -default-user pgredis_app \
  -pg "postgres://127.0.0.1:5432/postgres?sslmode=disable"
```

同时通过 Redis 端口与 SQL 验证安装结果：

```bash
redis-cli -h 127.0.0.1 -p 6379 --user pgredis_app --askpass PING
redis-cli -h 127.0.0.1 -p 6379 --user pgredis_app --askpass SET install:check ready
redis-cli -h 127.0.0.1 -p 6379 --user pgredis_app --askpass GET install:check
psql -h 127.0.0.1 -p 5432 -U postgres -d postgres \
  -c "SELECT convert_from(redis.command(ARRAY['GET', 'install:check']), 'UTF8');"
```

`redis-cli` 返回 `ready`，`psql` 返回 RESP2 批量字符串 `$5\r\nready\r\n`。在向业务开放监听前，如需配置最小权限数据库角色或 Redis ACL 规则，请参阅[认证与权限](/docs/redis/operations/security/)。
