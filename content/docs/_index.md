---
title: Docs
description: How Mimus works, what each protocol supports today, and where its source projects stand.
type: docs
icon: fa-solid fa-book
weight: 10
sidebar_root_for: self
sidebar_root_link_self: true
section_index_columns: 3
menus:
  main:
    identifier: docs
    weight: 10
cascade:
  type: docs
  footer_style: slim
---

Mimus is a PostgreSQL 18 base that answers clients of several databases and services on the same data. Each
protocol has its own section below. Every section states its implementation, its status and its limits.

## Protocol matrix {#matrix}

| Protocol | Port | Implementation | Status |
| --- | --- | --- | --- |
| PostgreSQL | 5432 | native | — |
| [MySQL](/docs/mysql/) | 3306 | OpenHalo 18, `aux_mysql` | Development preview |
| [SQL Server](/docs/mssql/) | 1433 | Babelfish | Research |
| [MongoDB](/docs/mongo/) | 27017 | DocumentDB + gateway | Planned |
| [Redis](/docs/redis/) | 6379 | pgredis, `pg_redis` | Release candidate |
| [etcd](/docs/etcd/) | 2379 | pgetcd, `pg_etcd` | Release candidate |
| [S3](/docs/s3/) | 9000 | pgsilo on Silo | MVP in progress |
| [Kafka](/docs/kafka/) | 9092 | — | Exploration |
{.wide}

Ports are each protocol's usual default. Several of them collide with Pigsty components on the same host; see
[Port plan](/docs/intro/ports/).

Status terms:

- **Development preview**: published as source. Known defects block a stable release.
- **Research**: works on a research build. Not scheduled for the first Mimus release.
- **Planned**: the parts exist elsewhere; integration has not started.
- **Release candidate**: a candidate of the source project exists. It is not published.
- **MVP in progress**: the source project is working toward its first release.
- **Exploration**: no design or code yet.

## Sections {#sections}
