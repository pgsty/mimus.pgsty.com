---
title: Port plan
description: Default ports of each protocol, where they collide with Pigsty components, and what still has to be decided.
weight: 30
icon: fa-solid fa-network-wired
---

> [!WARNING] Not decided
> Mimus has no fixed port plan yet. This page lists the defaults and the known collisions so that the decision has
> one place to land.

## Protocol defaults {#defaults}

| Protocol | Usual port | Source project default |
| --- | --- | --- |
| PostgreSQL | 5432 | — |
| MySQL | 3306 | OpenHalo 18: `mysql.port = 3306`, listener follows `listen_addresses` unless `mysql.listen_addresses` is set |
| SQL Server (TDS) | 1433 | Babelfish: `babelfishpg_tds.port` |
| MongoDB | 27017 | FerretDB listener |
| Redis | 6379 | pgredis gateway: `-listen 127.0.0.1:56379` by default; its quick start uses 6379 |
| etcd | 2379 | pgetcd: `listen` (gRPC) and `diagnostics_listen` (HTTPS, 2381 in examples) are required settings |
| S3 | 9000 | pgsilo (Silo): S3 and STS on `:9000`, Console on `:9001` |
| Kafka | 9092 | — |

## Collisions with Pigsty {#pigsty-collisions}

On a host that also runs Pigsty modules:

- **2379 / 2380**: the etcd cluster that Patroni uses as its DCS.
- **9000 / 9001**: MinIO or Silo used for backups.
- **6379**: instances of the REDIS module.

A Mimus node therefore needs its own port assignment, or these protocols run on separate hosts. A pgetcd that
serves as Patroni's DCS must also run on a *different* PostgreSQL cluster from the one it protects.

## Open questions {#open}

- One port block for all Mimus protocols, or the protocol defaults plus an offset when Pigsty is present?
- Which listeners bind to all addresses by default? OpenHalo follows `listen_addresses`; pgredis and pgetcd default
  to loopback or require explicit settings.
- How HAProxy exposes primary and replica services per protocol.
