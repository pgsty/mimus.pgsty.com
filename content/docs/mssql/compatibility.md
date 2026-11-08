---
title: "Compatibility"
description: "T-SQL and TDS compatibility model, escape hatches, PostgreSQL interoperability rules and Mimus research boundaries."
weight: 20
icon: fa-solid fa-list-check
---

Babelfish implements the SQL Server Database Engine wire protocol (TDS `7.0`–`7.4`) and the T-SQL language inside PostgreSQL. Rather than maintaining a duplicate operator-by-operator table here, this page summarizes the compatibility model, the structural differences from Microsoft SQL Server, how to configure escape hatches and dialect interoperability, and what the Mimus research build verified.

## Scope of Babelfish compatibility {#scope}

- **In scope (SQL Server Database Engine)**: TDS connections (`sqlcmd`, SSMS, TDS drivers), T-SQL DDL and DML, `pltsql` stored procedures and functions, `AFTER` and `INSTEAD OF` triggers, `IDENTITY` columns, `@table` variables and `#temp` tables, cursors, SQL Server data types (`sys.*`), catalog views (`sys.tables`, `sys.columns`, `sys.objects`, `sys.databases`, `sys.indexes`, `sys.server_principals` and others) and SQL Server fixed server/database roles (`sysadmin`, `dbcreator`, `securityadmin`, `db_owner`, `db_datareader`, `db_datawriter`, `db_accessadmin`, `db_securityadmin`).
- **Out of scope**: non-engine SQL Server services (SSIS, SSRS, SSAS), Common Language Runtime (`CREATE ASSEMBLY` and CLR routines), the `bcp` and `BULK INSERT` bulk-copy page APIs, contained databases, logon and DDL triggers, SQL Server `CREATE DATABASE ENCRYPTION KEY` / `ENCRYPTBYKEY` syntax, and native SQL Server `.bak` backup files.

For version-specific T-SQL syntax and catalog coverage, consult the upstream [Babelfish GitHub Wiki](https://github.com/babelfish-for-postgresql/babelfish-for-postgresql/wiki) and [release notes](https://github.com/babelfish-for-postgresql/babelfish-for-postgresql/releases).

## Behavioral differences from SQL Server {#differences}

Because Babelfish executes queries on PostgreSQL's storage and transaction engine, several behaviors differ from SQL Server by design:

| Area | SQL Server behavior | Babelfish on PostgreSQL behavior |
| --- | --- | --- |
| Concurrency and isolation | Locking-based `READ COMMITTED` by default (unless `READ_COMMITTED_SNAPSHOT` is `ON`); supports dirty reads in `READ UNCOMMITTED` | Always uses PostgreSQL MVCC (readers never block writers); `READ UNCOMMITTED` maps to `READ COMMITTED`, and SQL Server `SNAPSHOT` maps to PostgreSQL `REPEATABLE READ` |
| Clustered indexes and filegroups | `CLUSTERED` orders physical table storage; `ON <filegroup>`, `TEXTIMAGE_ON`, `FILLFACTOR` and `SPARSE` control physical layout | Tables use PostgreSQL heap storage; `CLUSTERED`, `NONCLUSTERED`, `FILLFACTOR`, `SPARSE` and filegroup clauses are accepted and ignored when the corresponding escape hatches are set to `ignore` |
| Identifier length | Up to 128 characters | PostgreSQL limits identifiers to 63 bytes; Babelfish truncates longer names and index names and appends a 32-character MD5 hash (transparent in T-SQL, visible in PostgreSQL) |
| Identifier case sensitivity | Configurable per collation (case-insensitive by default) | Identifiers are always case-insensitive (`MyTable` and `MYTABLE` refer to the same object) |
| `NUMERIC` / `DECIMAL` in `IDENTITY` and `SEQUENCE` | Precision up to 38 digits | Backed by PostgreSQL `bigint` sequences; maximum precision is 19 digits |
| Procedure and function parameters | Up to 2,100 parameters | Up to 100 parameters (PostgreSQL limit) |
| `datetime` fractional seconds | Rounded to `.000`, `.003` or `.007` milliseconds | Stored with 6-digit microsecond precision without 3-millisecond rounding |
| `NEWSEQUENTIALID()` | Generates monotonically increasing GUIDs | Calls the same random UUID generator as `NEWID()` |
{.wide}

## Escape hatches {#escape-hatches}

When a migration script includes SQL Server syntax that has no functional equivalent in PostgreSQL (such as filegroups, index clustering or query hints), Babelfish uses **escape hatches** (`babelfishpg_tsql.escape_hatch_*`) to control whether the statement fails (`strict`) or ignores the unsupported clause (`ignore`).

Inspect or change escape hatches on the TDS port with `sp_babelfish_configure` (add `'server'` to persist across the cluster):

```sql
-- Ignore all escape-hatch errors in the current session
EXEC sp_babelfish_configure '%', 'ignore';

-- Persist a setting across the cluster
EXEC sp_babelfish_configure 'escape_hatch_nocheck_existing_constraint', 'ignore', 'server';
```

Commonly encountered escape hatches:

| Escape hatch GUC | Default | Controlled syntax |
| --- | --- | --- |
| `babelfishpg_tsql.escape_hatch_storage_options` | `ignore` | `ON <filegroup>`, `TEXTIMAGE_ON`, `FILESTREAM_ON`, `SORT_IN_TEMPDB`, `DROP_EXISTING`, `ONLINE` in DDL |
| `babelfishpg_tsql.escape_hatch_index_clustering` | `ignore` | `CLUSTERED` and `NONCLUSTERED` on indexes and `PRIMARY KEY` / `UNIQUE` constraints |
| `babelfishpg_tsql.escape_hatch_index_columnstore` | `strict` | `COLUMNSTORE` indexes (creates a regular B-tree index when set to `ignore`) |
| `babelfishpg_tsql.escape_hatch_table_hints` | `ignore` | `WITH (...)` table hints |
| `babelfishpg_tsql.escape_hatch_join_hints` | `ignore` | `LOOP`, `HASH`, `MERGE`, `REMOTE` join hints |
| `babelfishpg_tsql.escape_hatch_query_hints` | `ignore` | `OPTION (...)` query hints |
| `babelfishpg_tsql.escape_hatch_schemabinding_*` | `ignore` | `WITH SCHEMABINDING` on functions, procedures, triggers and views |
| `babelfishpg_tsql.escape_hatch_nocheck_add_constraint` | `strict` | `WITH CHECK` / `WITH NOCHECK` when adding constraints |
| `babelfishpg_tsql.escape_hatch_nocheck_existing_constraint` | `strict` | Enabling or disabling `FOREIGN KEY` and `CHECK` constraints |
| `babelfishpg_tsql.escape_hatch_rowversion` | `strict` | `ROWVERSION` and `TIMESTAMP` columns |
{.wide}

## Interoperability between T-SQL and PostgreSQL {#interoperability}

Because the Babelfish database is a PostgreSQL database, applications can connect to it from both the TDS port (`1433`) and the PostgreSQL port (`5432`). When mixing dialects, follow these rules:

- **Create shared tables from T-SQL**: objects created over a TDS connection are automatically accessible with matching permissions when the same user connects on port `5432`. Objects created from a PostgreSQL session are not guaranteed to be visible or have valid ownership metadata in T-SQL.
- **Account for `multi-db` schema names and hashed identifiers**: in `multi-db` mode, a T-SQL table `sales.dbo.orders` resides in PostgreSQL schema `sales_dbo` (`sales_dbo.orders`). Index names and identifiers longer than 63 bytes carry an internal 32-character MD5 suffix when viewed from PostgreSQL.
- **Never modify Babelfish roles or grants from PostgreSQL**: Babelfish creates and manages PostgreSQL roles (`sysadmin`, `master_dbo`, `<db>_db_owner`, `<db>_dbo`, `bbf_role_admin` and others) to enforce SQL Server security. Running `ALTER ROLE`, `GRANT` or `REVOKE` on Babelfish roles or objects from a PostgreSQL connection can corrupt T-SQL permission checks and block upgrades.
- **Transaction error handling follows the connection protocol**: on a TDS connection, a constraint violation by default rolls back only the failing statement and keeps the transaction open. On a PostgreSQL connection—even when calling a T-SQL procedure—PostgreSQL transactional semantics apply and abort the entire transaction block.
- **Multiple result sets and default collations**: T-SQL procedures can return multiple result sets over TDS, whereas PostgreSQL connections return only the first result set. T-SQL string comparisons use the case-insensitive Babelfish server collation (`sql_latin1_general_cp1_ci_as` by default), whereas native PostgreSQL expressions use case-sensitive collations unless specified otherwise.

## What the Mimus research build confirmed {#mimus-research}

On 2026-11-07, Babelfish 6.2 was tested on the Mimus unified research base (PostgreSQL 18.6, EL9 aarch64, `--enable-debug --enable-cassert`; see [Research results](/docs/mssql/status/) for the complete report):

- **Confirmed working**: TDS `PRELOGIN` and `LOGIN7` login; T-SQL `AFTER` and `INSTEAD OF` triggers across `heap`, `tde_heap` (`pg_tde`) and `orioledb` tables; encrypted T-SQL tables (`CREATE TABLE`, `SELECT … INTO`, `TRUNCATE`) on `tde_heap`; `IDENTITY`, `@table` variables and `#temp` tables when `default_table_access_method = heap`; and running TDS (`1433`) alongside MySQL (`3306`) in the same instance (using separate databases and a dedicated `md5` HBA rule for Babelfish).
- **Confirmed constraints**:
  - `babelfishpg_tds` rejects `scram-sha-256` HBA rules; the Babelfish database requires an `md5` rule in `pg_hba.conf`.
  - `default_table_access_method` must stay `heap` in Babelfish databases because the in-memory `ENR` catalog for `@table` variables and `#temp` tables fails on non-heap access methods (`OID 2601 in ENR`, **R5**).
  - Preloading and initializing Babelfish alters 2 and 9 upstream PostgreSQL role-management regression tests across the instance (`privileges`, `create_role` and related tests).
  - In one `TRY … CATCH` test case, an explicit insert into an `IDENTITY` column was not caught by `CATCH` (identical in single-mode and co-loaded runs; not compared against an unmerged upstream Babelfish kernel).
- **Not tested**: Babelfish's 1,973-case JDBC test suite, the .NET and Python TDS drivers, and cross-protocol queries from TDS clients against PostgreSQL extensions (PostGIS, `pgvector`, VectorChord, Citus, TimescaleDB) have **not** been run.

## Source and credit {#source}

The SQL Server difference table, escape-hatch reference and PostgreSQL interoperability guidelines on this page are summarized and adapted from the Babelfish project website documentation (`babelfish-for-postgresql/babelfish_project_website`, commit `f468c5ed`), © Babelfish for PostgreSQL contributors, licensed under Apache-2.0 (with BSD-3-Clause noted in the upstream website README credits). Research findings come from the November 2026 Mimus unified-base study (CC BY 4.0).
