---
title: 实例配置、端口规划与客户端认证
linkTitle: 实例、端口与认证
description: 为每个实例选定单一兼容协议形态，规划服务端口，并分别核验原生 PostgreSQL 与兼容入口的客户端认证。
weight: 10
aliases: ["/docs/intro/auth/"]
---

## 选择实例运行形态 {#profiles}

每个 Mimus 实例始终保留原生 PostgreSQL 监听（`5432`），供日常管理、备份与原生 SQL 客户端使用。在此基础上，同一个 `PGDATA` 数据目录**最多选择一种**会话或文档兼容入口：

| 实例形态 | `shared_preload_libraries` 基线 | 对外端口 |
| --- | --- | --- |
| 仅原生 PostgreSQL | *（空，或按需加入 `pg_tde`、`spock`）* | `5432` |
| MySQL 兼容实例 | `pg_mysql`*（可组合 `pg_tde`、`spock`）* | `5432`、`3306` |
| MSSQL 兼容实例 | `babelfishpg_tds`*（可组合 `pg_tde`、`spock`）* | `5432`、`1433` |
| MongoDB 网关实例 | `pg_cron`、DocumentDB*（单节点）* | `5432`、`27017`（网关） |

无需内核补丁的服务型网关（`pgredis`、`pgetcd`、`pgsilo`）通过标准连接池访问 PostgreSQL，按需加载对应扩展（`pg_redis`、`pg_etcd` 或 `silo` 模式）。

## 规划默认端口与同机部署 {#ports}

在同一台主机上混部多个组件或基础设施服务时，建议提前核对端口占用：

| 协议 / 组件 | 协议默认端口 | 同机部署说明 |
| --- | --- | --- |
| PostgreSQL | `5432` | 原生管理与 SQL 连接 |
| MySQL（`pg_mysql`） | `3306` | 由 `mysql.port` 控制 |
| MSSQL（`Babelfish`） | `1433` | 由 `babelfishpg_tds.port` 控制 |
| MongoDB（`DocumentDB` 网关） | `27017` | 独立网关进程监听 |
| Redis（`pgredis`） | `6379` | 本地实验配置默认监听 `127.0.0.1:56379` |
| etcd（`pgetcd`） | `2379` / `2381` | 若本机已运行 Patroni 的原生 etcd DCS，需错开端口 |
| S3（`pgsilo`） | `9000` / `9001` | 与常规 MinIO / Silo 对象及控制台默认端口相同 |

## 核验原生连接与兼容协议认证 {#auth}

配置扩展前，先用目标 Mimus 安装目录自带的 `psql` 核对原生连接、当前角色、目标数据库及构建版本：

```sh
psql -X -c 'SELECT current_database(), current_user, version()'
psql -X -c 'SHOW mimus_required_features'
```

`5432` 端口的角色权限遵循标准 [PostgreSQL 19 客户端认证](https://www.postgresql.org/docs/19/client-authentication.html)（`pg_hba.conf`、`scram-sha-256` 与 TLS）。MySQL（`3306`）与 TDS（`1433`）监听器各自独立完成线缆握手（例如 MySQL 的口令插件认证与 Babelfish 的 TDS 登录映射），原生登录成功后仍须用目标业务驱动单独验证兼容端口登录。
