---
title: "Compatibility"
description: "What works over the MySQL protocol, the known gaps, and the semantic differences from MySQL 5.7."
weight: 20
icon: fa-solid fa-list-check
---

OpenHalo 18 (`v18.6`, commit `60e7a225`) implements the MySQL 5.7 / 8.0 wire protocol and the MySQL SQL dialect inside the `aux_mysql` extension on PostgreSQL 18.6. This page lists what works in `v18.6`, notes features added in local post-review commits (`9dc937f..407f15f`, not yet pushed to `github.com/pgsty/openhalo`), and documents the known gaps and retained PostgreSQL boundaries.

## Connections and authentication {#connections}

- **`caching_sha2_password` (default)**: implements MySQL 8's fast authentication path (a shared-memory cache of `SHA256(SHA256(password))`) and full authentication path (cleartext over TLS, or encrypted with RSA-OAEP over unencrypted TCP). The password is verified against the role's existing PostgreSQL `scram-sha-256` or `md5` verifier in `pg_authid`, so one password serves both protocols. Each cache entry records a digest of `rolpassword`, so `ALTER ROLE ... PASSWORD` invalidates the cache without hooks.
- **`mysql_clear_password`**: supported when requested by the client or configured via `mysql.default_authentication_plugin`.
- **TLS and host access control**: reuses PostgreSQL's `secure_open_server()`. `ssl_*` settings, `hostssl` rules in `pg_hba.conf`, and `pg_stat_ssl` work on port 3306 just as on port 5432.
- **Database selection**: `USE <db>` and `COM_INIT_DB` switch the active schema (`search_path`) inside the PostgreSQL database named by `mysql.database` (default `postgres`).

## Prepared statements {#prepared-statements}

- **Binary protocol**: `COM_STMT_PREPARE`, `COM_STMT_EXECUTE`, `COM_STMT_CLOSE`, `COM_STMT_RESET` and `COM_STMT_SEND_LONG_DATA` are implemented with binary result sets.
- **Parameter rewriting**: the MySQL scanner locates `?` placeholders, renders bound parameters as typed literals, and runs the statement through the standard MySQL parse-tree rewrite path so all MySQL semantic rules apply. Result column names match MySQL (`? + 1`).
- **Connection reset and SQL `PREPARE`**: in `v18.6`, `COM_RESET_CONNECTION` only closes prepared statements, and `DATETIME(3)` / `DATETIME(6)` columns lose fractional seconds in binary result metadata (`F13`, `N01`). Local unpushed commit `9dc937f` fixes both, and local commit `b30e931` adds SQL-level `PREPARE stmt FROM ...`, `EXECUTE stmt [USING @var, ...]` and `DEALLOCATE PREPARE`.

## Transactions {#transactions}

- **Autocommit and implicit commits**: `autocommit=0` starts a transaction block implicitly. Implicit commits run before `BEGIN`, DDL statements and `SET autocommit=1`; DDL statements commit on completion; multi-statement `COM_QUERY` packets under `autocommit=1` commit after each statement.
- **Statement-level rollback**: when `mysql.statement_rollback = on` (the default), each statement inside an open transaction block runs under a hidden savepoint. A failing statement—including a syntax error—rolls back only itself and leaves the surrounding transaction open, matching InnoDB.
- **Aborted transactions**: if a transaction is aborted (for example, when `mysql.statement_rollback = off`), `COMMIT` returns an error rather than silently rolling back and reporting `OK`.
- **Isolation and access mode**: in local unpushed commits (`510d65f`, `27963ec`), `SET [GLOBAL | SESSION] TRANSACTION`, `transaction_isolation` / `tx_isolation`, `transaction_read_only` / `tx_read_only`, `START TRANSACTION WITH CONSISTENT SNAPSHOT` and `SET GLOBAL read_only` / `super_read_only` take effect.

## Semantics {#semantics}

- **Division**: `/` returns `DECIMAL` (`5 / 2 = 2.5000`, `5.0 / 2 = 2.50000`) and `DIV` performs integer division. Division or modulo by zero yields `NULL` with a warning, or error 1365 (`ER_DIVISION_BY_ZERO`) during `INSERT` / `UPDATE` when strict `sql_mode` and `ERROR_FOR_DIVISION_BY_ZERO` are active.
- **Case-insensitive strings**: string columns created without an explicit `COLLATE` clause use `mysql.case_insensitive` (an ICU nondeterministic collation). Comparisons (`=`, `LIKE`, `REGEXP`, `LOCATE`), unique constraints and `GROUP BY` are case-insensitive by default; `*_bin` collations and tables with a non-`_ci` table-level `COLLATE=` remain case-sensitive.
- **Lenient conversions**: when `sql_mode` is not strict, invalid numeric strings and out-of-range inputs are converted or clamped (`'12abc'` → `12`, `TINYINT` `300` → `127`, `VARCHAR` truncated by character length) with warnings instead of errors.
- **`ON UPDATE CURRENT_TIMESTAMP` and `AUTO_INCREMENT`**: maintained via triggers and PostgreSQL identity columns. Explicit inserts and updates advance the identity sequence, `ALTER TABLE ... AUTO_INCREMENT = n` adjusts the counter, and `ALTER TABLE ... MODIFY / CHANGE` can keep, add or drop `AUTO_INCREMENT`. Tag `v18.6` has known defects in `AUTO_INCREMENT` handling (`F01`–`F03`, `F05`, `F07`, `F08`; see [Status](/docs/mysql/status/)).

## SQL dialect and storage mapping {#dialect}

- **MySQL grammar**: ported from openHalo (`mys_gram.y`, ~29.5k lines). Supports backtick-quoted identifiers, `"double-quoted"` strings, `LIMIT offset, count`, `UPDATE ... JOIN`, inline `KEY` and `INDEX` definitions, column and table `COMMENT`, `ALTER TABLE ... MODIFY / CHANGE / ADD INDEX / DROP PRIMARY KEY`, `INSERT ... ON DUPLICATE KEY UPDATE`, `REPLACE INTO`, `INSERT IGNORE`, `CREATE USER ... IDENTIFIED BY`, `LAST_INSERT_ID()`, `ROW_COUNT()`, `@user` and `@@system` variables, and `SHOW DATABASES / TABLES / COLUMNS / INDEX / CREATE TABLE / CHARACTER SET`.
- **Function and operator library**: openHalo's `aux_mysql` SQL layer (~35k lines of SQL and the `mysm` C library, ~1,800 functions and ~500 operators) provides MySQL date/time, string, math and JSON functions.
- **Storage engine mapping**: `ENGINE=<name>` maps to a PostgreSQL table access method of that name (`InnoDB` and `MyISAM` keep the default `heap`; `ENGINE=OrioleDB` selects `orioledb` on an OrioleDB kernel). `ENCRYPTION='Y'` selects `tde_heap` when `pg_tde` is installed and raises an error when `pg_tde` is absent, refusing to store an encrypted table in cleartext.
- **Unpushed dialect additions (`main`, commits `9dc937f..407f15f`)**: executable comments `/*! ... */`, `#` and `-- ` comment rules, `DO expr`, `FOREIGN_KEY_CHECKS=0` enforcement, prefix key parts `KEY (col(n))`, per-table index names, MySQL 5.7 user-level locks (`GET_LOCK`, `RELEASE_LOCK`, `IS_FREE_LOCK`, `IS_USED_LOCK`, `RELEASE_ALL_LOCKS`), binary-safe literals and `HEX()` / `UNHEX()`, and `VIRTUAL` / `STORED` generated columns.

## Tested clients {#clients}

All client results below were recorded on Enterprise Linux 9 aarch64 (debug + cassert build) on 2026-11-07 against tag `v18.6` (`60e7a225`), with post-fix numbers from local commit `9dc937f` noted where applicable:

| Client / suite | `v18.6` (`60e7a225`) | Local fix (`9dc937f`, unpushed) | Notes |
| --- | --- | --- | --- |
| `mysql` / MariaDB CLI, `mysqlslap` | Pass | Pass | Interactive DDL/DML, TLS and RSA password logins |
| MySQL Connector/J 8.4.0 | Bundled smoke passes | Bundled smoke passes | Default URL uses TLS; tests `useServerPrepStmts=true` and `setAutoCommit(false)` |
| Go `go-sql-driver/mysql` 1.9.3 | 49 / 72 server tests (21 fail, 2 skip) | 51 / 72 server tests (19 fail, 2 skip) | Total suite is 140 / 163 (`v18.6`) and 142 / 163 (`9dc937f`), including 91 client unit tests |
| Python `PyMySQL` 1.1.1 | 123 / 175 (39 fail, 12 skip, 1 xfail) | 132 / 175 (30 fail, 12 skip, 1 xfail) | Upstream `pytest` suite against a dedicated test schema |
| `sysbench` 1.0.20 | 4 / 4 finish; 2 / 4 with 0 errors | 4 / 4 finish; 2 / 4 with 0 errors | Read-only scripts have 0 errors; write scripts incur ignored errors under concurrency |

## Known gaps and retained boundaries {#gaps}

The following limitations combine the documented gaps of `aux_mysql` and the Category D boundaries retained after the 2026-11-07 review:

- **`SHOW` and `information_schema` coverage**: `SHOW STATUS` and `SHOW VARIABLES LIKE` are not implemented. In `v18.6`, `SHOW WARNINGS` and `SHOW ERRORS` fail with a syntax error (local commit `9dc937f` adds them for up to 64 errors/warnings, excluding PostgreSQL `NOTICE` → Note 1051). `information_schema` mapping is partial (`TABLE_CONSTRAINTS` is empty and `KEY_COLUMN_USAGE` is absent), which affects GUI clients and ORMs.
- **Subtransaction cache limit**: statement-level rollback creates one subtransaction per statement inside a transaction block. More than 64 writing statements in a single transaction overflow the `PGPROC` subxid cache; use `autocommit=1` or `SET mysql.statement_rollback = off` for bulk writes.
- **PostgreSQL MVCC vs InnoDB locking reads**: OpenHalo 18 uses PostgreSQL's MVCC and row/index locking rather than InnoDB gap and next-key locks. Concurrent transactions that delete and re-insert the same key can hit duplicate-key or deadlock errors (SQLSTATE `40P01` / MySQL errno 1213) where MySQL waits.
- **Data type boundaries**:
  - `BIGINT UNSIGNED` is a domain over `int8` and rejects values above `9223372036854775807` ($2^{63}-1$).
  - Zero dates (`0000-00-00`) and zero timestamps are rejected.
  - Native `ENUM(...)` and `SET(...)` column types, as well as negative or `> 24:00:00` `TIME` values, are not supported in `v18.6` (`F10`, `N02`). Migrate `ENUM` / `SET` to `TEXT` with `CHECK` constraints and duration `TIME` columns to `INTERVAL`.
  - Comparisons between two bare string literals (`'a' = 'A'`) use the database collation and remain case-sensitive; scientific-notation literals (`1.5e0`) have type `numeric` rather than `DOUBLE`.
- **Unsupported SQL and wire features**: MySQL stored procedures and functions, `LOAD DATA INFILE`, MySQL spatial types (`LINESTRING`, `GEOMETRY`), `CAST(... AS JSON)`, `LONG BYTE`, `SET NAMES ... COLLATE`, `KILL [QUERY]`, `COM_CHANGE_USER`, and a MySQL Unix domain socket listener (port 3306 is TCP only).
- **Engine limits and query ordering**: PostgreSQL's 1,664 target-column limit applies to tables and `SELECT` lists. `UNION` queries without an `ORDER BY` clause return rows in PostgreSQL execution order.
- **`SHOW CREATE TABLE` collation names**: `SHOW CREATE TABLE` outputs PostgreSQL collation names (`COLLATE case_insensitive` or `COLLATE case_sensitive`), which are meant for replay into `aux_mysql`, not into a native MySQL server. In `v18.6`, `SHOW CREATE TABLE` also emits literal `\n` sequences and omits `AUTO_INCREMENT` (`F06`, fixed locally in `9dc937f`).
- **Removed 1.0 settings and upgrade boundary**: `database_compat_mode` and `mysql.ci_collation` from openHalo 1.0 are removed (`database_compat_mode` in `postgresql.conf` prevents postmaster startup). Physical `pg_upgrade` from openHalo 1.0 (PostgreSQL 14) is not supported; use logical dump and restore. When `mysql.auto_create_extension = on`, dropping `aux_mysql` causes it to be recreated on the next server start owned by the bootstrap superuser.
