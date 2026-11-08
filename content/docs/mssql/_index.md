---
title: SQL Server
description: "SQL Server TDS and T‑SQL from Babelfish, verified on research builds; Mimus 2."
weight: 40
icon: fa-brands fa-microsoft
sidebar_root_for: self
menus:
  main:
    identifier: docs-mssql
    parent: docs
    weight: 40
    params:
      icon: fa-brands fa-microsoft
cascade:
  theme_color: '#0b5cad'
  theme_color_dark: '#78aef0'
---

SQL Server clients speak TDS on port 1433 and send T-SQL. The implementation is **Babelfish for PostgreSQL**:
kernel patches plus four extensions. It works on the Mimus research base, beside MySQL. It is planned for
**Mimus 2**, not the first release, because its kernel patches change the PostgreSQL ABI.

| Item | Detail |
| --- | --- |
| Status | **Research.** Babelfish 6.2 on the research base (PostgreSQL 18.6); TDS and MySQL ran in one instance and each suite passed. |
| Port | 1433 |
| Kernel | Babelfish kernel patches: 93 headers, parse-node structures, node numbers changed |
| Extensions | `babelfishpg_common`, `babelfishpg_money`, `babelfishpg_tds`, `babelfishpg_tsql` |
| Licence | Babelfish extensions: Apache-2.0; modified PostgreSQL: PostgreSQL License |
{.fields}

## What was tested {#tested}

- TDS login; T-SQL `AFTER` and `INSTEAD OF` triggers, `IDENTITY`, table variables and `#temp` tables.
- In a `TRY … CATCH` case, the error from an explicit value for an `IDENTITY` column was not caught. The behaviour was
  the same in every configuration; it has not been compared with an official Babelfish kernel.
- MySQL on a Babelfish kernel runs through Babelfish's own protocol interface, so the 12-file protocol hook is not
  needed there.
- Babelfish's JDBC suite (1,973 cases) and the .NET and Python TDS drivers have **not** run.

## What to know before using it {#notes}

- TDS login does not accept `scram-sha-256` HBA rules. The Babelfish database needs its own `md5` rule.
- Keep TDS and MySQL in separate databases.
- An instance in Babelfish mode should not double as an ordinary PostgreSQL server. With Babelfish preloaded, two
  upstream regression tests differ (native `GRANT role` looks for Babelfish's admin role); after Babelfish is
  initialized in the cluster, nine differ.
- Every extension must be rebuilt against a Babelfish kernel. Stock Citus crashed and stock `pg_search` failed.

## Source and credit {#source}

Babelfish for PostgreSQL is an open-source project of the
[babelfish-for-postgresql](https://github.com/babelfish-for-postgresql) organization. Parts of this section summarize
and adapt the Babelfish project website documentation (`babelfish_project_website`, commit `f468c5ed`), © Babelfish for
PostgreSQL contributors, licensed under Apache-2.0 (with BSD-3-Clause noted in the upstream website README credits).
Microsoft and SQL Server are trademarks of Microsoft Corporation; Mimus is not affiliated with Microsoft. See
[Licence and attribution](/about/license/#adapted).
