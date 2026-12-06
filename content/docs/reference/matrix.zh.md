---
title: 协议、端口与能力矩阵
linkTitle: 协议与能力矩阵
description: 八种线缆协议、网关、加密存储与多主复制组件的默认端口、内核依赖、开源许可及成熟度总表。
weight: 10
---

## 线缆协议总表 {#protocols}

| 协议 | 默认端口 | 接入分类 | 实现组件 | 内核补丁层 | 当前状态 |
| --- | ---: | --- | --- | --- | --- |
| PostgreSQL | `5432` | 会话型（原生） | PostgreSQL 19.0 原生服务端 | `000` | 已验收（`19.0.1-r4`） |
| [MySQL](/zh/docs/mysql/) | `3306` | 会话型钩子 | OpenHalo 协议钩子 + `pg_mysql 1.0` | `300` / `301` | 已验收（`19.0.1-r4`，源码已公开） |
| [MSSQL](/zh/docs/mssql/) | `1433` | 会话型钩子 | Babelfish for PostgreSQL（`babelfishpg_*`） | `400` / `401` | 已验收（`19.0.1-r4`） |
| [MongoDB](/zh/docs/mongo/) | `27017` | 服务型网关 | 单节点 `DocumentDB 1.2` + 独立网关 | 无需补丁 | 单节点已验收（`19.0.1-r4`） |
| [Redis](/zh/docs/redis/) | `6379` | 服务型网关 | `pgredis` Go 网关 + `pg_redis` 扩展 | 无需补丁 | 候选版本（基于 PG 18 的 `v0.1.0-rc1`） |
| [etcd](/zh/docs/etcd/) | `2379` | 服务型网关 | `pgetcd` gRPC 网关 + `pg_etcd` 扩展 | 无需补丁 | 候选版本（基于 PG 18 的 `v0.1.0-rc2`） |
| [S3](/zh/docs/s3/) | `9000` | 服务型网关 | Silo 的 `pgsilo` 后端（含 `silo_api` SQL） | 无需补丁 | MVP 开发中 |
| [Kafka](/zh/docs/kafka/) | `9092` | 服务型网关 | — | — | 架构探索阶段 |
{.wide}

## 核心引擎能力与扩展生态 {#capabilities}

| 能力领域 | 集成组件 | 内核补丁层 | 开源许可 | 说明 |
| --- | --- | --- | --- | --- |
| [透明数据加密](/zh/docs/tde/) | Percona `pg_tde 2.3` | `100` / `101` | PostgreSQL 风格许可 | 支持本地文件、Vault 与 KMIP 密钥源，透明加密 `tde_heap` 表、索引、TOAST 及全局 WAL |
| [多主逻辑复制](/zh/docs/spock/) | pgEdge `Spock 5.0.15` | `200` / `201` | PostgreSQL License | 异步双主/多主可写逻辑复制，支持 `last_update_wins`、`delta_apply`、`LOLOR` 与 `Snowflake` |
| 空间、向量与 Rust 扩展 | `PostGIS`、`pgvector`、`VectorChord`、`pgrx 0.20.1`、`orafce` | `401` 头文件适配 | 各自开源许可 | 使用 `/usr/mimus-19/bin/pg_config` 编译；明确不支持 `Citus`、`TimescaleDB`、`OrioleDB` 与外部 `pg_repack` |
{.wide}

## 状态术语说明 {#status-terms}

- **已验收（`19.0.1-r4`）**：已在基于 PostgreSQL 19.0 的 Debian 13 amd64 产品验收中完整跑通，详见 [19.0.1-r4 验证矩阵](/zh/docs/reference/verification/)。
- **候选版本**：独立网关与配套扩展已形成本地候选版本并在 PostgreSQL 18 上完成验证，待正式发布软件包。
- **MVP 开发中**：核心对象模型与 SQL 接口处于持续开发验证阶段，规划作为实验性后端随 [Silo](https://silo.pgsty.com/) 发布。
- **架构探索阶段**：仅保留关键设计问题梳理，尚无定稿方案或排期。
