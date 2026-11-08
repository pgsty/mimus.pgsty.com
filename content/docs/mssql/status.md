---
title: "Research results"
description: "Per-mode and combined tests of Babelfish 6.2 on the research base, and what has not run."
weight: 40
icon: fa-solid fa-flask-vial
---

On 2026-11-07, Babelfish 6.2 was compiled and tested on the Mimus unified research base (EL9 aarch64, GCC 11.5, `--enable-debug --enable-cassert`). Every result on this page applies only to that research build.

## Test environment and revisions {#environment}

The research kernel merged Percona Server for PostgreSQL, OrioleDB and Babelfish onto upstream PostgreSQL 18.6, plus three cross-fork kernel fixups (+30/−10 lines across 5 files) and a 2-file (+36/−5) Babelfish protocol delta for MySQL:

| Component | Repository and revision | Role in test |
| --- | --- | --- |
| Upstream baseline | `postgres/postgres` `REL_18_6` (`724edf9b`, 2026-08-11) | Base server |
| Babelfish kernel | `babelfish-for-postgresql/postgresql_modified_for_babelfish` `BABEL_6_2_STABLE__PG_18_6` (`6ba0d062`, 2026-09-29) | 263 code + 5 build files in `src/` (+14,000/−721 lines), 143 hooks, `ProtocolExtensionConfig` |
| Babelfish extensions | `babelfish_extensions` `BABEL_6_2_STABLE` (Babelfish 6.2.0) + `patches/babelfish-extensions-unified.patch` (+17/−10 lines) | `babelfishpg_common`, `babelfishpg_money`, `babelfishpg_tds`, `babelfishpg_tsql` (requires `uuid-ossp`) |
| Co-loaded components | Percona `release-18.6.1` (`19c3033d`) + `pg_tde` `2.2.1`; OrioleDB `patches18` (`cc8c1483`) + extension `b4f9683`; OpenHalo 18 extension (`e939f3c`) | Tested both one mode at a time and all four preloaded together |
{.wide}

Building the Babelfish 6.2 extensions on PostgreSQL 18 required two workarounds unrelated to the kernel merge, plus two cross-fork fixes:

1. **OpenSSL macro check**: when PostgreSQL 18 is configured with `--with-openssl`, `babelfishpg_tds` checks for `HAVE_OPENSSL_INIT_SSL` and related macros that PostgreSQL 18's `configure` no longer defines (upstream Babelfish CI builds the kernel without OpenSSL).
2. **Duplicate PGXS inclusion**: including PGXS twice in the extension Makefile caused recursive `srcdir` expansion.
3. **Cross-fork fixes**: trigger `tupleid` parameter type in `trigger.c` (**C1**, `ItemPointer` → `Datum`), renaming a local `TABLE_SIZE` macro in `forjson.c` that collided with OrioleDB's `tableam.h` (**C2**), and switching Babelfish's early relation-drop callback to a dedicated `pre_drop_relation_hook` (**R3**; see [Unified base research](/docs/kernel/unified-base/#runtime-conflicts)).

## PostgreSQL regression and role-management impact {#pg-regression}

Carrying Babelfish's kernel patches and preloading `babelfishpg_tds` were tested against the PostgreSQL regression and isolation suites on fresh instances (2026-11-07):

| Test suite | Instance configuration | Result | Notes |
| --- | --- | --- | --- |
| Merged kernel `make check` | Merged tree (includes 2 Babelfish test cases) | **233/233** | Zero compiler warnings |
| Isolation suite `make check` | Merged tree | **123/123** | Includes OrioleDB's `eval-plan-qual-2` |
| Unmodified upstream 18.6 regression | Nothing preloaded | **229/231** | `publication.out` differs in 2 syntax error strings (`at or near`, from Babelfish's `gram.y`); `stats.out` has 8 extra `pg_stat_io` rows from OrioleDB |
| `installcheck` with `babelfishpg_tds` | `shared_preload_libraries = 'babelfishpg_tds'` (or with `orioledb, pg_tde`) | **231/233** | `privileges` and `create_role` differ: native `GRANT role` looks up Babelfish's `bbf_role_admin` |
| `installcheck` after Babelfish init | Same preload, after `CALL sys.initialize_babelfish(...)` in a database | **224/233** | 9 tests differ: Babelfish blocks native modifications to login roles it manages, affecting role commands in other databases of the cluster |
{.wide}

> [!IMPORTANT] Dedicated instance for Babelfish mode
> Because preloading and initializing Babelfish changes native PostgreSQL `GRANT` and role-management behavior across the cluster, an instance running in Babelfish mode should not double as a general-purpose PostgreSQL server for unrelated workloads.

## T-SQL and cross-engine verification {#tsql-tests}

T-SQL execution was verified through a minimal Python TDS 7.4 client (`PRELOGIN`, `LOGIN7` and SQL batch requests) both in a standalone Babelfish instance and with `orioledb` and `pg_tde` preloaded:

| Scenario | Storage engine | Result | Details |
| --- | --- | --- | --- |
| TDS login and `@@VERSION` | — | Pass | Reports PostgreSQL 18.6 and Babelfish 6.2.0 |
| `AFTER` triggers (`inserted` / `deleted`) and view `INSTEAD OF` triggers | `heap`, `tde_heap`, `orioledb` | Pass | Outputs match line-for-line across all three table access methods |
| `CREATE TABLE`, `SELECT … INTO`, `TRUNCATE` + insert | `tde_heap` (`pg_tde`) | Pass | `pg_tde_is_encrypted = t`; zero plaintext found in relation files |
| Explicit `orioledb` table DDL and `DROP TABLE` | `orioledb` | Pass | Works after fixing shared-invalidation ID `-7` (**R2**) and `pre_drop_relation_hook` (**R3**) |
| `IDENTITY`, `@table` variables and `#temp` tables | `heap` (default AM) | Pass | Works when `default_table_access_method = heap` |
| `@table` variables and `#temp` tables with non-heap default AM | `tde_heap` or `orioledb` (default AM) | **Fails (R5)** | `Unexpected catalog OID 2601 referenced in ENR`; see below |
{.wide}

Two findings from the T-SQL error-path tests require attention:

- **In-memory catalog (`ENR`) requires `heap` (R5, unfixed)**: Babelfish manages `@table` variables and `#temp` tables through an in-memory Ephemeral Named Relation (`ENR`) catalog that only supports `heap`. When `default_table_access_method` is set to `tde_heap` or `orioledb`, creating temporary objects fails because `ENR` cannot track the `pg_am` (`OID 2601`) dependency. Keep `default_table_access_method = heap` in Babelfish databases and specify `USING tde_heap` or `USING orioledb` on individual permanent tables. Whole-database transparent encryption is therefore not supported for T-SQL databases until Babelfish pins temporary objects to `heap`.
- **`TRY … CATCH` on explicit `IDENTITY` insert**: in one error-path test case, the error raised when inserting an explicit value into an `IDENTITY` column was not caught by `TRY … CATCH`. The behavior was identical in single-mode Babelfish and with all four extensions preloaded. It has **not** been compared against an official unmerged Babelfish kernel, so it is recorded as an observation rather than a merge regression or a confirmed Babelfish bug.

## Coexistence with MySQL in one instance {#coexistence}

On the merged research kernel, `babelfishpg_tds` and the OpenHalo 18 MySQL extension ran together in a single instance (`shared_preload_libraries = 'orioledb, pg_tde, babelfishpg_tds, halo_mysql'`):

- **Three protocol ports**: PostgreSQL (`5432`), TDS (`1433`) and MySQL (`3306`) listened concurrently. The T-SQL test cases and the full MySQL verification suite (TLS and RSA `caching_sha2_password` authentication, `COM_STMT_*` prepared statements, transaction semantics, PyMySQL, Go `go-sql-driver`, Connector/J and `mysqlslap`) passed with zero new failures.
- **Shared protocol framework**: on a Babelfish kernel, the MySQL extension uses Babelfish's `ProtocolExtensionConfig` plus a 2-file (+36/−5) kernel delta (`fn_parse_query` and `PROTOCOL_EXTENSION_FALLTHROUGH`; see [How Babelfish works](/docs/mssql/architecture/#protocol-interface)), so the 12-file Mimus protocol hook is not needed on a Mimus 2 kernel.
- **Operational rules for co-loading TDS and MySQL**:
  1. **Use separate databases**: set `babelfishpg_tsql.database_name` (for example, `mssql`) and the MySQL target database to different PostgreSQL databases. Both extensions create database-wide `CREATE CAST` rules (`229` in Babelfish vs `47` in MySQL), and Babelfish owns the `sys` schema inside its database (MySQL maps its `sys` schema to `mys_sys`).
  2. **Add an `md5` HBA rule for the Babelfish database (R8)**: `babelfishpg_tds` rejects `scram-sha-256` lines in `pg_hba.conf` with `pg_hba.conf entry specifies unsupported TDS authentication`. Add a database-specific `md5` rule for the Babelfish database before `scram-sha-256` rules; PostgreSQL's `md5` HBA method can still verify SCRAM-stored role passwords.
  3. **Specify `SCHEMA public` when installing other extensions (R6)**: Babelfish places `information_schema_tsql` first on `search_path` in its database. Run `CREATE EXTENSION <name> SCHEMA public` so extension objects do not land in `information_schema_tsql`.

## What has not been tested {#unverified}

- **Babelfish's JDBC compatibility suite**: the upstream 1,973-case JDBC test suite has **not** run on the research build.
- **Client TDS drivers and tools**: the .NET (`Microsoft.Data.SqlClient`), Python (`pytds`, `pyodbc`), C/C++ ODBC drivers and SQL Server Management Studio (SSMS) have **not** been tested against the research build.
- **Cross-protocol extension queries**: using PostGIS geometries, `pgvector` or VectorChord indexes, Citus distributed tables or TimescaleDB hypertables from a TDS client has **not** been tested.
- **Full extension rebuild matrix**: only 11 extensions were sampled on Babelfish 6.2 (see [ABI impact](/docs/mssql/abi/) and [Extension matrix](/docs/kernel/extensions/)); rebuilding `pg_search` against Babelfish headers has not been verified.
- **Release builds, high availability and performance**: all tests used `--enable-debug --enable-cassert` on EL9 aarch64. Release-build throughput and Patroni failover behavior for active TDS connections have not been tested.
