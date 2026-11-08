---
title: Architecture
description: Why session protocols enter through a kernel hook, service protocols through gateways, and everything else as extensions.
weight: 10
icon: fa-solid fa-diagram-project
---

![Session protocols enter through a protocol hook, service protocols through gateways; both reach one PostgreSQL 18 with shared dialects and capabilities](/images/arch-en-light.svg)
{class="only-light mimus-diagram"}

![Session protocols enter through a protocol hook, service protocols through gateways; both reach one PostgreSQL 18 with shared dialects and capabilities](/images/arch-en-dark.svg)
{class="only-dark mimus-diagram"}

## Two kinds of protocol {#protocol-classes}

Mimus treats protocols in two groups. The kernel opens a door only for the first group.

| | Session database protocols | Service API protocols |
| --- | --- | --- |
| Protocols | PostgreSQL, MySQL, TDS (SQL Server) | Redis RESP, etcd v3 gRPC, S3 HTTP, MongoDB |
| Traffic shape | one connection is one session: transaction, session variables, authentication, SQL dialect | many short requests, long-lived subscriptions and watches, needs multiplexing |
| Implementation | the postmaster hands the connection to an extension; one backend process per connection | a gateway, either outside PostgreSQL (pgredis, pgetcd: Go gateway + C extension; pgsilo: Silo's Go S3 server) or inside it as a background worker (pgs3) |
| Kernel patch | yes: the 12-file protocol hook (MySQL); Babelfish's own protocol interface (TDS) | no: the data model and semantics live in an extension; the gateway uses ordinary SQL through a pool |

Service protocols do not use the protocol hook. PostgreSQL runs one process per connection, while Redis and etcd
clients open thousands of connections. A gateway multiplexes them. The gateways run on stock PostgreSQL too: they
join Mimus through integration (one configuration, shared roles, a port plan, high availability and monitoring),
not through kernel changes.

## The kernel {#kernel}

The Mimus 1 kernel is PostgreSQL 18 plus two small patch sets:

- **The protocol hook**: 12 files, +357/−18 lines. The postmaster also listens on another port and hands those
  connections to a regular backend that an extension drives: handshake, authentication, command loop, parse,
  results. Nothing in it is MySQL specific. It adds one field at the end of a postmaster-internal structure and
  changes no function signature.
- **Percona's storage patches** for `pg_tde`: about 650 lines in four parts (an extensible storage manager, the old
  relfilelocator passed to it at table creation, AIO callback registration, WAL segment read/write hooks).

Neither touches system catalogs, `catversion` or the WAL page magic. In tests, stock PGDG builds of PostGIS,
pgvector, Citus, TimescaleDB and pg_cron loaded unchanged. See [Kernel](/docs/kernel/) for the patches, the ABI
rules and the extension matrix.

## Dialects and capabilities {#extensions}

Once a client is connected, what it can say is decided by extensions:

- **Dialects**: `aux_mysql` (MySQL grammar, functions, semantics), Babelfish (T-SQL), `orafce` (Oracle functions and
  packages, without PL/SQL syntax), `pg_graphql`, DocumentDB (MongoDB queries).
- **Capabilities**: PostGIS, pgvector and VectorChord, full-text search (`vchord_bm25` with `pg_tokenizer`),
  Citus, TimescaleDB, `pg_cron`, `pg_tde`, and the rest of the Pigsty extension repository.

All protocols reach the same tables. Whether a MySQL or TDS client can use PostGIS geometry, pgvector distances or
Citus distributed tables through its own dialect is the central promise of Mimus, and it has **not been tested
yet**. See [Verification status](/docs/intro/status/#unverified).

## What stays out of the kernel {#out-of-kernel}

| Fork | Reason | Treatment |
| --- | --- | --- |
| OrioleDB | changes table and index access method signatures; Citus columnar and TimescaleDB compression fail to compile against it | separate flavor until upstream PostgreSQL absorbs the interfaces it needs |
| IvorySQL | changes system catalogs, so it cannot become an extension | separate flavor; Mimus uses `orafce` instead |
| PolarDB | different shared-storage architecture | separate flavor |

Babelfish is a special case: it works on a merged kernel, but it changes the ABI. That decision is described in
[Roadmap](/docs/intro/roadmap/#mimus-2).
