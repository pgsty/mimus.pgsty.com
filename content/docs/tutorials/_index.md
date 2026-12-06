---
title: Tutorials
linkTitle: Tutorials
description: Hands-on, step-by-step labs from building Mimus 19.0.1 to running multi-protocol, encrypted and active-active workloads.
weight: 10
icon: fa-solid fa-graduation-cap
cascade:
  theme_color: '#1b6f63'
  theme_color_dark: '#63c7b8'
---

Start here when trying Mimus for the first time. Each tutorial walks through one runnable lab from start to finish and verifies the result with standard client tools.

1. [Build and start Mimus](/docs/tutorials/build-and-run/) — Compile the PostgreSQL 19.0 kernel and `pg_mysql` from source, initialize `PGDATA`, and inspect `mimus_required_features`.
2. [Shared table across MySQL and PostgreSQL](/docs/tutorials/shared-table/) — Write rows on TCP `3306` with `mysql` and read them back on TCP `5432` with `psql`.
3. [Encrypt your first table with PG TDE](/docs/tutorials/encrypt-first-table/) — Register a keyring provider, create a `USING tde_heap` table, and verify relation encryption.
4. [Two-node active-active lab with pgEdge](/docs/tutorials/active-active-nodes/) — Pair two writable nodes with Spock 5.0.15 and merge concurrent `delta_apply` balance updates.
{.steps}
