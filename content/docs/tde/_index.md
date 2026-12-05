---
title: PG TDE
description: Encrypt selected tables with pg_tde 2.3 and plan for recovery with the original keys.
weight: 30
icon: fa-solid fa-lock
menus:
  main:
    identifier: docs-tde
    parent: docs
    weight: 30
    params:
      icon: fa-solid fa-lock
---

Use PG TDE when a copy of a selected PostgreSQL relation on disk must be unreadable without its principal key. PostgreSQL decrypts pages as it reads them, so authorized SQL users continue to see the data. Plan for two separate assets from the outset: a physical backup and access to all keys required to read it.

1. [Enable the extension and verify a table](/docs/tde/tables/) in a new database.
2. [Choose a key provider and decide whether to encrypt WAL](/docs/tde/keys/). WAL encryption covers the whole cluster.
3. [Restore a backup into a separate instance](/docs/tde/recovery/) before relying on it.

For SQL Server clients, configure the key in the physical PG database and create and use the tables in the TDS logical database. [Create encrypted tables over TDS](/docs/mssql/encrypted-tables/) · [T-SQL temporary objects and plaintext on disk](/docs/mssql/temporary-storage/)

Mimus pairs Percona’s `pg_tde` 2.3 with its PG19 kernel and tools. Installing the extension in a database registers a cluster-wide recovery requirement. The [100 / 101 patch pair](/docs/patches/tde/) describes what the kernel checks. [Percona documentation](https://docs.percona.com/pg-tde/)

## Percona pg_tde 2.3.0 manual {#upstream}

The [full upstream manual](/docs/tde/upstream/) covers [what is encrypted](/docs/tde/upstream/index/tde-encrypts/), [key providers](/docs/tde/upstream/global-key-provider-configuration/), [SQL functions](/docs/tde/upstream/functions/), [settings](/docs/tde/upstream/variables/) and [command-line tools](/docs/tde/upstream/command-line-tools/). The upstream release is 2.3.0. Mimus uses SQL extension version `2.3` plus the [paired source changes](/docs/patches/base/#components). For an existing Mimus data directory, follow the [Mimus recovery and migration procedure](/docs/tde/recovery/).
