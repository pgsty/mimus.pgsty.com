---
title: "Status"
description: "Results of the OpenHalo 18 adversarial review, the release blockers and the progress of their fixes."
weight: 60
icon: fa-solid fa-flask-vial
---

OpenHalo 18 is in **Development preview**. The published source at [pgsty/openhalo](https://github.com/pgsty/openhalo) is at tag `v18.6` (commit `60e7a225`, OpenHalo layer commit `c380da3`). An adversarial review on 2026-11-07 rejected `v18.6` as a stable release baseline. Fixes have been committed locally (`9dc937f..407f15f`) and have not yet been pushed to GitHub.

## Review summary {#summary}

The adversarial review evaluated tag `v18.6` (`60e7a225`) against stock PostgreSQL 18.6 and openHalo 1.0 (`v1.0-pg14` / `f9aedb8`) on Enterprise Linux 9.8 aarch64 with `--enable-debug --enable-cassert --with-openssl --with-icu`.

The review confirmed that the 12-file protocol hook and extension architecture pass core PostgreSQL regression and isolation suites and load stock PGDG extensions, but found instance-wide crashes, non-monotonic `AUTO_INCREMENT` behavior, sequence lock deadlocks, restore races, and protocol data regressions in `aux_mysql`.

| Suite | Stock PG 18.6 | OpenHalo `v18.6` (`60e7a225`) | Verdict on `v18.6` | Local fix (`9dc937f`, unpushed) |
| --- | --- | --- | --- | --- |
| `make check` | 231 / 231 | 231 / 231 | Passes (`aux_mysql` preloaded, `mysql.port=0`) | 231 / 231 |
| Isolation `check` | 122 / 122 | 122 / 122 | Passes | 122 / 122 |
| `check-world` (SQL subset) | 688 / 688 | 688 / 688 | SQL subset passes; does not certify full `check-world` | 688 / 688 |
| `check-world` (full command) | `RC=2` (2 env locale failures) | `RC=124` (2,400 s timeout; 22 TAP files failed or incomplete) | Blocked by background worker and label provider side effects | `RC=0` (25,830 TAP assertions, 231 completed, 24 skipped) |
| `installcheck-world` (SQL raw) | 572 / 575 | 572 / 575 | 3 connection environment errors pass on re-run | 576 / 576 |
| `installcheck-world` (full) | Env failures only | Additional failures from auto-create worker (`pg_dump`, `pg_visibility`) | Blocked (`F04a`) | `RC=0` (18,680 TAP assertions, 201 completed, 13 skipped) |
| PGDG extension smoke | 5 / 5 | 5 / 5 | Representative smoke for PostGIS, pgvector, Citus, TimescaleDB, `pg_cron` | Not re-run on `9dc937f` |
| Bundled MySQL suite (`run.sh`) | N/A | 16 / 16 checked groups pass; 4 `m1`–`m4` scripts only print errors | Script ignores `m1`–`m4` errors (`G01`) | 22 / 22 groups pass, 0 skipped |
| Go `go-sql-driver` v1.9.3 | N/A | 49 / 72 server tests pass (21 fail, 2 skip; 140 / 163 total) | Partial compatibility | 51 / 72 server tests pass (19 fail, 2 skip; 142 / 163 total) |
| Python `PyMySQL` v1.1.1 | N/A | 123 / 175 pass (39 fail, 12 skip, 1 xfail) | Partial compatibility | 132 / 175 pass (30 fail, 12 skip, 1 xfail) |
| `sysbench` 1.0.20 | N/A | 4 / 4 scripts finish; 2 / 4 with 0 errors | Read-write and write-only ignore 42 and 264 errors | 4 / 4 finish; read-write and write-only ignore 38 and 308 errors (`RC=1`) |

## Category A release blockers {#blockers}

The review classified 11 product defects (`F01`–`F07`, `F09a`, `F11`, `F13`, `N01`) and 3 verification/documentation gates (`G01`–`G03`) as Category A blockers before any stable release.

| ID | Severity | Finding in `v18.6` (`60e7a225`) | Origin vs 1.0 (`pg14`) | Current status |
| --- | --- | --- | --- | --- |
| `F01` | P1 | `ALTER TABLE ... AUTO_INCREMENT` on a partitioned parent table triggers backend `SIGSEGV` (`table_is_empty` calls `table_beginscan` on a partitioned relation) and resets all server sessions | 18 crash regression (1.0 did not crash, though starting value had no effect) | Fixed locally in `9dc937f` (not pushed): rejects partitioned parent tables before scanning; full partitioned `AUTO_INCREMENT` remains unsupported |
| `F02` | P1 | `AUTO_INCREMENT` high-water mark moves backwards when `is_called=false` (after `ALTER TABLE ... AUTO_INCREMENT=100` on an empty table, inserting `5` yields `6` next) or when `mysql.setval()` is called by a role with `UPDATE` but not `SELECT` on the sequence | 18 regression (1.0 generated `100` and kept `last_value=100`) | Fixed locally in `9dc937f` (not pushed) via atomic `SetSequenceValueAtLeast` |
| `F03` | P1 | Concurrent transactions that call `nextval` and then insert explicit IDs hit a reproducible deadlock (`1213`) when `sequence_advance` upgrades its sequence relation lock to `ExclusiveLock` | 18 regression (1.0 committed both transactions) | Fixed locally in `9dc937f` (not pushed): advances sequence under page lock without relation lock upgrade |
| `F04a` | P1 | Default `aux_mysql setup` background worker races with `pg_dump` full restores (`duplicate key value violates unique constraint "pg_extension_name_index"`) and perturbs `pg_visibility` TAP tests | 18 new integration defect (1.0 installed the extension manually) | Fixed locally in `9dc937f` (not pushed): removes background worker; installs synchronously on the first superuser MySQL connection |
| `F05` | P1 | `CREATE TABLE ... LIKE` copies the PostgreSQL identity column without attaching the `AUTO_INCREMENT` sync trigger, causing duplicate keys after explicit ID inserts | 18 regression | Fixed locally in `9dc937f` (not pushed) |
| `F06a` | P1 | `SHOW CREATE TABLE` outputs literal `\n` characters instead of newlines and omits `AUTO_INCREMENT` (and `SHOW COLUMNS` omits `Extra = auto_increment`), so output cannot be replayed | 18 regression | Fixed locally in `9dc937f` (not pushed) |
| `F07` | P1 | `UNSIGNED AUTO_INCREMENT` columns drop their unsigned domain to satisfy PostgreSQL identity rules without re-adding a non-negative `CHECK`, accepting `-1` | 18 regression (1.0 rejected `-1`) | Fixed locally in `9dc937f` (not pushed) |
| `F09a` | P1 | `ALTER TABLE ... ADD COLUMN` without `COLLATE` hardcodes `table_ci=true`, turning new string columns case-insensitive on a `COLLATE=utf8mb4_bin` table | 18 regression | Fixed locally in `9dc937f` (not pushed): persists table default collation in an object security label |
| `F11` | P1 | Binary parameters (`0x00`, `0x80`, `0xff`) sent to `BLOB` / `VARBINARY` columns by standard drivers fail with `invalid byte sequence for encoding "UTF8"` | 18 regression | Fixed locally in `9dc937f` and `a5d56cf` (not pushed) |
| `F13` | P1 | Binary protocol `COM_STMT_EXECUTE` reports `decimals = 0` for `DATETIME(3)` and `DATETIME(6)`, truncating fractional seconds on prepared queries | 18 new protocol defect (1.0 failed during `Prepare`) | Fixed locally in `9dc937f` (not pushed) |
| `N01` | P1 | `COM_RESET_CONNECTION` returns `OK` and closes prepared statements, but leaves open transactions uncommitted and keeps `@user` variables | 18 regression on rollback and user variables | Fixed locally in `9dc937f` (not pushed): rolls back, discards session state and clears user variables |
| `G01` | P2 | `tests/run.sh` ignores errors in `m1`–`m4`, silently skips missing Go/Java toolchains, overwrites logs, and treats `sysbench` runs with ignored errors as passing | 18 test harness defect | Fixed locally in `9dc937f` (not pushed) |
| `G02` | P2 | Documentation claims "zero ABI change" and "all tests pass", whereas `sizeof(ClientSocket)` grew from 144 to 152 bytes (`int protocol_id` in `libpq-be.h`) | 18 documentation overstatement | Corrected in Mimus documentation and locally in `9dc937f` (not pushed) |
| `G03` | Gate | Isolate OpenHalo-specific `check-world` and `installcheck-world` failures and pass both under the default configuration | 18 verification gate | Completed locally on `9dc937f` build-7 (not pushed) |

## Category B and C findings {#other-findings}

Category B covers compatibility and operational defects that should be fixed or fenced before or shortly after release; Category C covers lower-priority items and remaining platform validation.

| ID | Class / Severity | Finding in `v18.6` (`60e7a225`) | Current status |
| --- | --- | --- | --- |
| `F08` | B · P2 | Single `ALTER TABLE ... MODIFY col BIGINT AUTO_INCREMENT, AUTO_INCREMENT=100` ignores the starting value `100` because `mys_set_auto_increment` runs before flushing the identity subcommand | Fixed locally in `9dc937f` (not pushed) |
| `F10` | B · P2 | `CREATE TABLE` with `ENUM(...)` or `SET(...)` fails (`type "enum"/"set" does not exist`); 1.0 supported both | Open for native types; migration checker and `TEXT` + `CHECK` conversion examples added locally in `9dc937f` (not pushed) |
| `F12` | B · P2 | Reading `CHAR(n)` returns trailing padding spaces (`'a    '` for `CHAR(5)`), whereas MySQL strips trailing spaces unless `PAD_CHAR_TO_FULL_LENGTH` is set | Fixed locally in `9dc937f` (not pushed) |
| `F14` | B · P1 (Meson) | Meson build installs the server with `shared_preload_libraries = 'aux_mysql'` in `postgresql.conf.sample` but does not build `aux_mysql`, causing `initdb` to fail | Meson explicitly rejected at configure time in local commit `9dc937f` (not pushed); use GNU `make` |
| `F15` | B · P2 | Setting `sql_mode = 'NO_BACKSLASH_ESCAPES'` does not set `SERVER_STATUS_NO_BACKSLASH_ESCAPES` (`512`) in OK/EOF packets, so drivers continue escaping with backslashes (inherited from 1.0) | Fixed locally in `9dc937f` (not pushed) |
| `F04b` | B · P2 | Early MySQL connections before extension initialization fail with `schema "mysql" does not exist`; missing `mysql.database` causes the worker to exit without retry | Fixed locally in `9dc937f` (not pushed) by synchronous installation on the first superuser connection |
| `F06b` | B · P2 | `SHOW CREATE TABLE` and `SHOW COLUMNS` omit `ON UPDATE CURRENT_TIMESTAMP` (inherited from 1.0) | Fixed locally in `9dc937f` (not pushed) |
| `N02` | B · P2 | Negative `TIME` literals (`'-01:02:03'`) and durations over 24 hours fail with a syntax error; 1.0 accepted them | Open for native `TIME`; migration to `INTERVAL` documented locally in `9dc937f` (not pushed) |
| `N03` | B · P2 | `FLOAT` columns report MySQL wire type `DOUBLE` (`5`) instead of `FLOAT` (`4`) | Fixed for newly created tables locally in `9dc937f` (not pushed): `FLOAT` maps to `float4` (type `4`), `DOUBLE` and `FLOAT(25..53)` map to `float8` (type `5`) |
| `N04` | B · P2 | `SHOW WARNINGS` and `SHOW ERRORS` fail with a syntax error | Partially fixed locally in `9dc937f` (not pushed): buffers up to 64 errors/warnings; PostgreSQL `NOTICE` → MySQL Note 1051 remains open |
| `N05` | B · P1 (upgrade) | `pg_upgrade` from openHalo 1.0 (`1.0.14.18` version string) fails pre-checks looking for `pg_resetxlog` | Explicit rejection added locally in `9dc937f` (not pushed); physical upgrade from 1.0 is unsupported |
| `F16a` | B · P2 | `mysql.max_allowed_packet` is not registered as a GUC in `v18.6` (acting only as an inert placeholder while `@@max_allowed_packet` stays `536870912`); `database_compat_mode` causes a startup `FATAL` | `mysql.max_allowed_packet` restored (default 64 MiB) and config migration checker added locally in `9dc937f` (not pushed) |
| `F09b` | C · P3 | Explicit `COLLATE utf8mb4_general_ci` on PostgreSQL array columns (`varchar(10)[]`) is stripped by `is_string_column` | Open |
| `F16b` | C · P3 | `README.md` omits `sudo`/`mariadb` package names and `pg_ctl restart` after changing `listen_addresses`; `CONTRIBUTING.md` still mentions `database_compat_mode` | Addressed in Mimus documentation and locally in `9dc937f` (not pushed) |
| `N06` | C · P3 | Full OpenHalo 18 build emits 8 compiler warnings (7 inherited from 1.0, 1 unused helper from 18 port) | Open |
| `N07` | C · P2/P3 | `@@autocommit`, `@@max_allowed_packet` and `SLEEP(0)` return text strings; unquoted column aliases fold to lowercase; plain `UPDATE` reports matched rows rather than changed rows (inherited from 1.0) | Plain `UPDATE` and sysvar types remain open; `ON DUPLICATE KEY UPDATE` and `REPLACE` affected-row counts fixed locally in `9fe634e` (not pushed) |
| `V01` | C · Gate | Verification covers EL9 aarch64 only; x86_64, EL8/EL10, Debian/Ubuntu and full extension rebuilds have not been run | Open |

## Follow-up compatibility commits (local, unpushed) {#follow-up}

After the Category A/B fix commit (`9dc937f`), 22 additional commits on the local `main` branch (`cffcee6..407f15f`, advancing `aux_mysql` from version 1.5 to 1.8) addressed MySQL 5.7 compatibility gaps. None of these commits have been pushed to `github.com/pgsty/openhalo` yet:

| Commit | Summary |
| --- | --- |
| `cffcee6` | Fix `UPDATE ... JOIN` backend crash and comma-form target matching |
| `9e5d0c6` | Execute MySQL `/*! ... */` and `/*!NNNNN ... */` comments instead of discarding them |
| `27963ec` | Accept `START TRANSACTION WITH CONSISTENT SNAPSHOT` |
| `da426c5` | Enforce MySQL foreign keys and honor `FOREIGN_KEY_CHECKS=0` |
| `381c6b7` | Preserve `DECIMAL(p,s)` precision and scale through `SHOW` and `information_schema` |
| `510d65f` | Make MySQL transaction access mode and isolation settings take effect |
| `92a181a` | Index MySQL prefix key parts `KEY (col(n))` without failing on long values |
| `0bf5d13` | Map MySQL collation names in table and column definitions instead of refusing them |
| `345727f`, `7b90885`, `93a5510` | Support `#` comments, require whitespace after `--`, and answer trailing comments after `EXECUTE` |
| `a5d56cf` | Preserve every byte of MySQL binary strings (`BINARY`, `VARBINARY`, `BLOB`) |
| `b30e931` | Support SQL `PREPARE` / `EXECUTE` / `DEALLOCATE PREPARE` and `DO expr` |
| `1dcd0be`, `2375ce7`, `9fe634e` | Match MySQL `ON DUPLICATE KEY UPDATE` and `REPLACE` behavior (tables without unique keys, unlisted columns, affected-row counts) |
| `29163ec`, `e9bed46` | Implement MySQL 5.7 user-level locks (`GET_LOCK`, `RELEASE_LOCK`, `IS_FREE_LOCK`, `IS_USED_LOCK`, `RELEASE_ALL_LOCKS`) on session advisory locks |
| `87e6436`, `767a539` | Scope MySQL index names per table (`k$<8 hex digits>`) and report `SHOW INDEX` `Index_type` as `BTREE` / `HASH` |
| `ca9b302` | Treat hexadecimal and bit literals as binary strings and numbers (`mysql.hexlit`), add `HEX()` / `UNHEX()`, and preserve `\%` and `\_` in literals |
| `407f15f` | Compute MySQL `VIRTUAL` and `STORED` generated columns instead of storing `NULL` |
