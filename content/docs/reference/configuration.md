---
title: Preload profiles and server parameters
linkTitle: Parameters & Preload
description: Reference table of shared_preload_libraries profiles and core GUC parameters for Mimus, MySQL, MSSQL, PG TDE and pgEdge.
weight: 20
---

## Preload combinations {#preload}

Select one client profile per `PGDATA` directory and combine it optionally with `pg_tde` and `spock`. All 12 combinations below passed preload and installation-order acceptance (`97/97` orders) in `19.0.1-r4`:

| Profile | `shared_preload_libraries` examples |
| --- | --- |
| Native PostgreSQL | `''`, `'pg_tde'`, `'spock'`, `'pg_tde, spock'` |
| PostgreSQL + MySQL | `'pg_mysql'`, `'pg_tde, pg_mysql'`, `'pg_mysql, spock'`, `'pg_tde, pg_mysql, spock'` |
| PostgreSQL + MSSQL | `'babelfishpg_tds'`, `'pg_tde, babelfishpg_tds'`, `'babelfishpg_tds, spock'`, `'pg_tde, babelfishpg_tds, spock'` |

## Core cluster parameters {#core-gucs}

| Parameter | Context | Purpose |
| --- | --- | --- |
| `mimus_required_features` | Read-only (`SHOW`) | Lists cluster-level features (`tde`, compatibility catalogs, replication metadata) recorded in `PGDATA` and enforced at startup |
| `default_table_access_method` | User / DB / System | Set to `tde_heap` to make newly created tables encrypted by default inside a database or session |
| `wal_level` | Postmaster | Must be `logical` when using `spock` bidirectional replication |
| `track_commit_timestamp` | Postmaster | Must be `on` on every node participating in `spock` conflict resolution |
| `output_plugin_libraries` | Postmaster | Include `'pgoutput,spock_output'` on PostgreSQL 19 nodes running `spock` |

## Wire-protocol parameters {#protocol-gucs}

| Parameter | Component | Default | Purpose |
| --- | --- | --- | --- |
| `mysql.listener_on` | `pg_mysql` | `on` | Controls whether the MySQL wire protocol listener starts when `pg_mysql` is preloaded |
| `mysql.port` | `pg_mysql` | `3306` | TCP port bound by the MySQL protocol listener |
| `mysql.database` | `pg_mysql` | `'postgres'` | Host PostgreSQL database whose schemas map to MySQL logical databases |
| `babelfishpg_tds.listen_addresses` | `Babelfish` | `'*'` | Network interfaces bound by the TDS listener |
| `babelfishpg_tds.port` | `Babelfish` | `1433` | TCP port bound by the TDS listener |
| `babelfishpg_tsql.database_name` | `Babelfish` | `'babelfish_db'` | PostgreSQL database hosting Babelfish logical databases and schemas |
| `babelfishpg_tsql.migration_mode` | `Babelfish` | `'single-db'` | Logical database mapping mode (`single-db` or `multi-db`) |
{.wide}

## Encryption and replication parameters {#engine-gucs}

| Parameter | Component | Purpose |
| --- | --- | --- |
| `pg_tde.wal_encrypt` | `pg_tde` | Enables cluster-wide WAL encryption after configuring a global key provider (requires restart) |
| `pg_tde.enforce_encryption` | `pg_tde` | Rejects creating unencrypted tables when encryption enforcement is required |
| `spock.conflict_resolution` | `spock` | Node policy for row conflicts (such as `last_update_wins`, `first_update_wins`, `keep_local`, or `error`) |
| `spock.enable_ddl_replication` | `spock` | Controls automatic DDL propagation for replicated objects |

For component-specific settings, see [MySQL configuration](/docs/mysql/reference/), [PG TDE manual](/docs/tde/), and [pgEdge manual](/docs/spock/).
