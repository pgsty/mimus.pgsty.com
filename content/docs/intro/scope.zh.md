---
title: 范围
description: Mimus 计划带哪些协议、方言和扩展，各自的优先级，以及明确不做什么。
weight: 20
icon: fa-solid fa-list-check
---

优先级：**P0** 进第一个版本，**P1** 紧随其后，**P2** 放在更后面。本页是 2026-11-07 的范围建议，
来源项目变化时随之调整。

## 协议 {#protocols}

| 协议 | 端口 | 实现 | 状态 | 优先级 |
| --- | --- | --- | --- | --- |
| PostgreSQL | 5432 | 原生 | — | P0 |
| MySQL | 3306 | OpenHalo `aux_mysql`（协议钩子 + 扩展） | OpenHalo 18 源码已公开 | **P0** |
| SQL Server（TDS + T-SQL） | 1433 | Babelfish（内核补丁 + 4 个扩展） | 研究底座上与 MySQL 同实例通过 | **P0，但带来独立 ABI**（见[路线图](/docs/intro/roadmap/#mimus-2)） |
| Redis RESP | 6379 | pgredis：Go 网关 + `pg_redis` | 独立项目，候选版本 | P1 |
| etcd v3 | 2379 | pgetcd：Go 网关 + `pg_etcd` | 独立项目，候选版本 | P1 |
| S3 | 9000 | pgsilo（Silo 的 PostgreSQL 后端，Go）或 `pgs3`（进程内，Rust） | pgsilo MVP 开发中；pgs3 v0.1.1 alpha | P1；**两套实现选一个作为默认** |
| MongoDB | 27017 | DocumentDB + 网关（FerretDB 或 DocumentDB 自带网关） | Pigsty 已作为应用提供 | P2 |
| HTTP REST / GraphQL | — | PostgREST、`pg_graphql` | 现成 | P2，打包即可 |
| Oracle | — | 只做函数层：`orafce` | — | 方言 P1；**不做线协议** |
| Kafka | 9092 | — | — | 探索，未排期 |

## 方言与查询语言 {#dialects}

| 语言 | 来源 | 优先级 |
| --- | --- | --- |
| PostgreSQL SQL、PL/pgSQL | 原生 | P0 |
| MySQL SQL | `aux_mysql` | P0 |
| T-SQL | Babelfish | P0（随 TDS） |
| Oracle 函数与包（无 PL/SQL 语法） | `orafce` | P1 |
| GraphQL | `pg_graphql` | P2 |
| MongoDB 查询 | DocumentDB | P2 |
| Cypher（图） | Apache AGE | P2，可选 |
| PL/Python、PL/V8 等过程语言 | 现有扩展 | 跟随 Pigsty 仓库 |

## 核心扩展集 {#extensions}

每次发布都对这些扩展做回归检查。

| 领域 | 扩展 | 语言 | 许可证 |
| --- | --- | --- | --- |
| GIS | PostGIS | C | GPL-2.0-or-later |
| 向量 | pgvector、VectorChord | C、Rust | PostgreSQL、AGPL-3.0 |
| 全文检索 | `vchord_bm25` + `pg_tokenizer`（PGSTY 维护）、`pg_search`（ParadeDB，可选） | Rust | AGPL-3.0 |
| 分布式 | Citus | C | AGPL-3.0 |
| 时序 | TimescaleDB | C | Apache-2.0 + TSL（压缩等功能） |
| 定时任务 | `pg_cron` | C | PostgreSQL |
| 加密 | `pg_tde`（需要 Percona 的存储层补丁） | C | MIT |
| 对象存储 | `pgs3` | Rust | Apache-2.0 |
| 分析（可选） | `pg_duckdb`、`pg_mooncake` | C++、Rust | MIT；`pg_mooncake` 含 BUSL-1.1 部分 |
| 其余 | Pigsty 扩展仓库 | — | — |

> [!IMPORTANT] 许可证
> OpenHalo 的 `aux_mysql` 是 GPL-3.0；VectorChord、`pg_search`、Citus 是 AGPL-3.0；TimescaleDB 压缩部分是
> TSL；`pg_mooncake` 含 BUSL-1.1 部分；Babelfish 是 Apache-2.0。作为各自独立的软件包分发没有问题，
> 做成一个合并发行物之前要先过一遍合规审查。

## 不做的事 {#out-of-scope}

- **Oracle TNS / OCI 线协议**：没有开源实现；IvorySQL 改了系统表，做不成扩展。
- **Cassandra CQL、Elasticsearch REST、ClickHouse 原生协议**：不在计划内。
- **Kafka 协议**：2026-11-07 的范围建议明确不做，现保留为[探索](/docs/kafka/)话题，不做承诺。
