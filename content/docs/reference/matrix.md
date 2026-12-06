---
title: Protocol, port and capability matrix
linkTitle: Protocol & Capability Matrix
description: Complete lookup table of wire protocols, ports, gateways, storage and replication extensions, licenses, and integration status.
weight: 10
---

## Wire protocols {#protocols}

| Protocol | Default port | Entry class | Implementation | Kernel layer | Status |
| --- | ---: | --- | --- | --- | --- |
| PostgreSQL | `5432` | Session (native) | Native PostgreSQL 19.0 server | `000` | Verified (`19.0.1-r4`) |
| [MySQL](/docs/mysql/) | `3306` | Session hook | OpenHalo protocol hook + `pg_mysql 1.0` | `300` / `301` | Verified (`19.0.1-r4` + public source) |
| [MSSQL](/docs/mssql/) | `1433` | Session hook | Babelfish for PostgreSQL (`babelfishpg_*`) | `400` / `401` | Verified (`19.0.1-r4`) |
| [MongoDB](/docs/mongo/) | `27017` | Service gateway | Single-node `DocumentDB 1.2` + gateway | None | Verified single-node (`19.0.1-r4`) |
| [Redis](/docs/redis/) | `6379` | Service gateway | `pgredis` Go gateway + `pg_redis` extension | None | Release candidate (`v0.1.0-rc1` on PG 18) |
| [etcd](/docs/etcd/) | `2379` | Service gateway | `pgetcd` gRPC gateway + `pg_etcd` extension | None | Release candidate (`v0.1.0-rc2` on PG 18) |
| [S3](/docs/s3/) | `9000` | Service gateway | `pgsilo` backend on Silo (`silo_api` SQL) | None | MVP in progress |
| [Kafka](/docs/kafka/) | `9092` | Service gateway | — | — | Design exploration |
{.wide}

## Engine capabilities and extensions {#capabilities}

| Capability | Component | Kernel layer | License | Summary |
| --- | --- | --- | --- | --- |
| [Transparent Data Encryption](/docs/tde/) | Percona `pg_tde 2.3` | `100` / `101` | PostgreSQL-style | Encrypts `tde_heap` tables, indexes, TOAST, and optional cluster WAL via file, Vault, or KMIP keys |
| [Multi-Master Replication](/docs/spock/) | pgEdge `Spock 5.0.15` | `200` / `201` | PostgreSQL License | Asynchronous active-active logical replication with `last_update_wins`, `delta_apply`, `LOLOR`, and `Snowflake` |
| Spatial, Vector & Rust Extensions | `PostGIS`, `pgvector`, `VectorChord`, `pgrx 0.20.1`, `orafce` | Header fixes in `401` | Various open source | Build against `/usr/mimus-19/bin/pg_config`; `Citus`, `TimescaleDB`, `OrioleDB`, and external `pg_repack` are excluded |
{.wide}

## Status definitions {#status-terms}

- **Verified (`19.0.1-r4`)**: Exercised in the Debian 13 amd64 product acceptance suite on PostgreSQL 19.0; see [19.0.1-r4 Verification](/docs/reference/verification/).
- **Release candidate**: A versioned release candidate of the standalone gateway + extension project exists and was verified on PostgreSQL 18, pending public packaging.
- **MVP in progress**: Core object and SQL schemas run in active development toward an initial experimental release inside [Silo](https://silo.pgsty.com/).
- **Design exploration**: Documented architectural questions only, with no committed design or implementation schedule.
