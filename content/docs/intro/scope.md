---
title: Scope
description: Which protocols, dialects and extensions Mimus plans to carry, at which priority, and what it will not do.
weight: 20
icon: fa-solid fa-list-check
---

Priorities: **P0** is the first release, **P1** follows it, **P2** comes later. This is the 2026-11-07 scope
proposal. It changes when the source projects change.

## Protocols {#protocols}

| Protocol | Port | Implementation | Status | Priority |
| --- | --- | --- | --- | --- |
| PostgreSQL | 5432 | native | — | P0 |
| MySQL | 3306 | OpenHalo `aux_mysql` (protocol hook + extension) | OpenHalo 18 published as source | **P0** |
| SQL Server (TDS + T-SQL) | 1433 | Babelfish (kernel patches + 4 extensions) | passed beside MySQL on the research base | **P0, but brings its own ABI** (see [Roadmap](/docs/intro/roadmap/#mimus-2)) |
| Redis RESP | 6379 | pgredis: Go gateway + `pg_redis` | separate project, release candidate | P1 |
| etcd v3 | 2379 | pgetcd: Go gateway + `pg_etcd` | separate project, release candidate | P1 |
| S3 | 9000 | pgsilo (Silo's PostgreSQL backend, Go) or `pgs3` (in-process, Rust) | pgsilo MVP in progress; pgs3 v0.1.1 alpha | P1; **one of the two becomes the default** |
| MongoDB | 27017 | DocumentDB + a gateway (FerretDB or DocumentDB's own) | available in Pigsty as an application | P2 |
| HTTP REST / GraphQL | — | PostgREST, `pg_graphql` | existing | P2, packaging only |
| Oracle | — | functions only: `orafce` | — | dialect P1; **no wire protocol** |
| Kafka | 9092 | — | — | exploration, not scheduled |

## Dialects and query languages {#dialects}

| Language | Source | Priority |
| --- | --- | --- |
| PostgreSQL SQL, PL/pgSQL | native | P0 |
| MySQL SQL | `aux_mysql` | P0 |
| T-SQL | Babelfish | P0 (with TDS) |
| Oracle functions and packages (no PL/SQL syntax) | `orafce` | P1 |
| GraphQL | `pg_graphql` | P2 |
| MongoDB queries | DocumentDB | P2 |
| Cypher (graph) | Apache AGE | P2, optional |
| PL/Python, PL/V8 and other procedural languages | existing extensions | follow the Pigsty repository |

## Core extension set {#extensions}

Every release runs regression checks on these extensions.

| Area | Extensions | Language | Licence |
| --- | --- | --- | --- |
| GIS | PostGIS | C | GPL-2.0-or-later |
| Vectors | pgvector, VectorChord | C, Rust | PostgreSQL, AGPL-3.0 |
| Full-text search | `vchord_bm25` + `pg_tokenizer` (maintained by PGSTY), `pg_search` (ParadeDB, optional) | Rust | AGPL-3.0 |
| Distribution | Citus | C | AGPL-3.0 |
| Time series | TimescaleDB | C | Apache-2.0 + TSL (compression and others) |
| Scheduling | `pg_cron` | C | PostgreSQL |
| Encryption | `pg_tde` (needs Percona's storage patches) | C | MIT |
| Object storage | `pgs3` | Rust | Apache-2.0 |
| Analytics (optional) | `pg_duckdb`, `pg_mooncake` | C++, Rust | MIT; `pg_mooncake` has BUSL-1.1 parts |
| Everything else | the Pigsty extension repository | — | — |

> [!IMPORTANT] Licences
> OpenHalo's `aux_mysql` is GPL-3.0; VectorChord, `pg_search` and Citus are AGPL-3.0; TimescaleDB's compression is
> under TSL; `pg_mooncake` has BUSL-1.1 parts; Babelfish is Apache-2.0. Shipping them as separate packages is fine.
> A single merged distribution needs a compliance review first.

## Out of scope {#out-of-scope}

- **Oracle TNS / OCI wire protocol**: there is no open-source implementation, and IvorySQL changes system catalogs,
  so it cannot become an extension.
- **Cassandra CQL, Elasticsearch REST, ClickHouse native protocol**: not planned.
- **Kafka protocol**: the 2026-11-07 proposal ruled it out. It is kept as an [exploration](/docs/kafka/) topic
  with no commitment.
