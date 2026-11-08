---
title: Roadmap
description: Mimus ships in two steps, an ABI-compatible base first and SQL Server second, because Babelfish changes the kernel ABI.
weight: 50
icon: fa-solid fa-road
---

## The one big decision: Babelfish in the kernel {#babelfish-decision}

Babelfish patches 93 kernel headers, including parse-tree node structures. **As soon as the kernel carries its
patches, loaded or not, the Mimus binary interface differs from PostgreSQL's:**

- Stock extension packages can break. Babelfish changes both structure layouts and node numbers (`T_OidList` moves
  from 472 to 473). In tests, Citus (C) crashed and `pg_search` (Rust) failed; PostGIS, pgvector, TimescaleDB and
  VectorChord passed smoke tests, which only means they did not hit the change.
- Every extension must be rebuilt against Mimus. Pigsty would add Mimus as a separate major version in its build
  matrix, and a few extensions need source changes (Citus has one function name clash).
- The Mimus major-version cadence would depend on Babelfish, which has no PostgreSQL 19 branch yet.

So Mimus takes two steps.

## Stages {#stages}

| Stage | Content | Preconditions and rough effort |
| --- | --- | --- |
| 0 (done) | OpenHalo 18: PostgreSQL 18.6 + protocol hook + `aux_mysql`, fixed as the baseline | Adversarial review done 2026-11-07; release blockers being fixed |
| 1: Mimus 1 | see [Mimus 1](#mimus-1) | kernel work about 1–1.5 person-months; gateway work depends on the maturity of pgredis, pgetcd and pgsilo / `pgs3` |
| 2: Mimus 2 | see [Mimus 2](#mimus-2) | about 2–2.5 person-months to beta, excluding per-extension fixes; major-version cadence bound to Babelfish |
| 3 (optional) | MongoDB (DocumentDB gateway), GraphQL / REST packaging, PostgreSQL 19 | until Babelfish has a PG 19 branch, Mimus 19 ships without TDS |

## Mimus 1: ABI-compatible {#mimus-1}

- **Kernel**: PostgreSQL 18 + the protocol hook + Percona's storage patches for `pg_tde`.
- **Protocols**: PostgreSQL, MySQL, Redis, etcd, S3.
- **Extensions**: the [core extension set](/docs/intro/scope/#extensions), using existing PGDG and Pigsty packages
  unchanged. Minor releases can follow PostgreSQL's in the same week.
- **Work items**: the port plan and unified authentication design; Redis, etcd and S3 gateways packaged with Pigsty;
  the core-extension check in every release's CI; tests for extension capabilities across protocols.
- **Starting point**: OpenHalo 18.

## Mimus 2: SQL Server {#mimus-2}

- Merge Babelfish's kernel patches and protocol framework into the same source tree.
- From then on Mimus has its own ABI and its own extension build matrix.
- Run Babelfish's JDBC suite.
- The major-version cadence depends on Babelfish.

Doing it in one step means going straight to Mimus 2. That is possible, at the three costs listed above.

## After that {#later}

- `pg_tde`'s kernel patches are not upstream and will not be in PostgreSQL 19; PostgreSQL 20 is unlikely to carry
  them. At least the PG 18 and PG 19 generations of Mimus carry the patches. See [Kernel](/docs/kernel/).
- The protocol hook is generic. Proposing it upstream is an option once it has proven itself in Mimus.
