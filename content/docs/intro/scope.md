---
title: "Extension and application compatibility"
description: "How to choose extension binaries and test an application's actual SQL and data types."
weight: 30
aliases: ["/docs/kernel/abi/","/docs/kernel/extensions/"]
---

## Choosing extension binaries {#abi}

Build native extensions using the `pg_config` and headers from the target Mimus installation. A shared PostgreSQL major version tells you the SQL baseline. It does not establish binary compatibility with every third-party module. The full kernel includes Babelfish parser and executor changes as well as the storage and replication interfaces. For Citus or TimescaleDB workloads, choose a separately supported PostgreSQL installation.

## Validating a workload {#application}

Exercise the driver’s connection startup and parameter binding, representative DDL, reads and writes, and a restore into a second instance. Through the selected compatibility protocol and native PostgreSQL check null handling, type and collation mapping, generated keys and error handling. The four-component test used a shared table with integer columns. It provides a baseline for a driver trial. [Tested scope](/docs/intro/status/)

## Storage and third-party extensions {#storage}

The kernel excludes OrioleDB. Citus and TimescaleDB are unsupported even on clusters with TDE disabled. For table reorganization use PostgreSQL 19's native `REPACK`. An external `pg_repack` 1.5.3 run rewrote encrypted storage as ordinary heap while queries still returned the original rows. Check encryption on the table, indexes and TOAST storage after a rewrite. [PG TDE](/docs/tde/tables/#coverage)
