---
title: "Tracking upstream"
description: "How the grammar and SQL layer are regenerated from openHalo's PG14 sources when upstream changes."
weight: 30
icon: fa-solid fa-code-branch
---

OpenHalo 18 tracks upstream [HaloTech-Co-Ltd/openHalo](https://github.com/HaloTech-Co-Ltd/openHalo). In `github.com/pgsty/openhalo`, branch `pg14` (tag `v1.0-pg14`, commit `f9aedb8`) holds the upstream PostgreSQL 14 tree up to commit `90fc8d7` (36 commits after the initial `2c26131` import) plus two PGSTY commits (`b891c5e` renaming `halo0root` to `postgres`, and `f9aedb8` setting the default socket directory and enabling MySQL by default).

## Regenerating the grammar and SQL layer {#regenerate}

The MySQL Bison grammar (`contrib/aux_mysql/src/parser/mys_gram.y`) and the extension SQL script (`contrib/aux_mysql/sql/aux_mysql.sql`) are not edited by hand. Instead, two Python scripts under `contrib/aux_mysql/tools/` generate them from the `pg14` branch:

- `tools/port_grammar.py`: transforms openHalo's `src/backend/parser/mysql/mys_gram.y` to use PostgreSQL 18 parse nodes (`A_Const`, `ReturningClause`, `PartitionStrategy`) and out-of-core enum tags (`AT_ModifyColumn`, `CONSTR_AUTOINC`, `ONCONFLICT_REPLACE`).
- `tools/port_aux_sql.py`: merges openHalo's `contrib/aux_mysql/aux_mysql--*.sql` scripts (including `1.4--1.5`) and rewrites openHalo-specific SQL syntax into standard PostgreSQL 18 SQL so `CREATE EXTENSION aux_mysql` runs under the native PostgreSQL parser.

Every replacement rule in both scripts asserts its exact match count. If an upstream change alters a matched region, regeneration fails immediately with an assertion error instead of producing a silent mis-merge.

From the root of the `openhalo` repository, export the `pg14` sources to a temporary directory and run both generators:

```bash
T=$(mktemp -d)
git show pg14:src/backend/parser/mysql/mys_gram.y > "$T/mys_gram.y"
mkdir "$T/aux_mysql"
for f in $(git ls-tree --name-only pg14 contrib/aux_mysql/); do
  git show "pg14:$f" > "$T/aux_mysql/$(basename "$f")"
done

cd contrib/aux_mysql
python3 -I tools/port_grammar.py "$T/mys_gram.y" src/parser/mys_gram.y
python3 -I tools/port_aux_sql.py "$T/aux_mysql" sql/aux_mysql.sql
git show pg14:src/include/parser/mysql/mys_kwlist.h > src/parser/mys_kwlist.h
rm -rf "$T"
```

C runtime files ported from openHalo live under `contrib/aux_mysql/src/mysm/` with their original copyright headers, adapted to PostgreSQL 18 internal APIs via `mysm_compat.h`.

## Upstream commits ported (`2c26131..90fc8d7`) {#commits}

The table below records how each of the 36 upstream commits between `2c26131` and `90fc8d7` was handled in `contrib/aux_mysql/UPSTREAM.md`, together with any remaining caveats noted by the 2026-11-07 adversarial review:

| # | Commit | Upstream subject | Area | Handling in OpenHalo 18 |
| --- | --- | --- | --- | --- |
| 1 | `46f0316` | correct `postgresql.conf.sample` format | Kernel | Not applicable (PG 14 sample indentation; OpenHalo 18 uses PG 18.6 `postgresql.conf.sample`). |
| 2 | `804d66b` | correct environment setup steps | Docs | Kept in `pg14`; OpenHalo 18 `README.md` rewritten for PG 18. |
| 3 | `c53f1e8` | fix compilation warnings (#4) | Kernel | Not applicable (indentation in openHalo's forked `varchar.c`; OpenHalo 18 uses stock PG 18 `varchar.c`). |
| 4 | `df498b5` | Update `README.md` | Docs | Kept in `pg14`. |
| 5 | `11e6313` | fix the issue socket file not deleted when quit | C | Not applicable (`aux_mysql` listens on TCP only; PostgreSQL cleans up its own Unix socket). |
| 6 | `550037b` | check MySQL listen enabled before `on_proc_exit` | C | Not applicable (same as #5). |
| 7 | `45a0039` | improve the output of environment variables | SQL + C | Ported: SQL regenerated (`@@datadir`, `@@character_sets_dir`); `getENV` moved to `src/mysm/systemVar.c` with fallback to `DataDir` when `PGDATA` is unset; `PUBLIC` `EXECUTE` revoked on `mysql.getenv()`. |
| 8 | `05ed76e` | format code and improve errno output (#13) | C | Ported into `getENV` in `src/mysm/systemVar.c`. |
| 9 | `f2a4ed4` | Fix typo and garbled | Grammar + C | Ported: grammar regenerated; comment fixes synced in `mys_parser.c`, `mys_adtext.c`, `mys_adtext.h` and `strfuncs.c`. |
| 10 | `f66d311` | Tweak code logic (#22) | C | Ported (`getENV` return path). |
| 11 | `f3e3e15` | Added handling for `CMDTAG_ALTER_SYSTEM` (#23) | C | Covered by `mys_end_command()`, which sends an `OK` packet for all non-result-set utility commands. |
| 12 | `c2dbc91` | Minor cleanups (#24) | Kernel | Not applicable (removes SM3 option from PG 14 `configure`; OpenHalo 18 uses stock PG 18 `configure`). |
| 13 | `aa679e6` | Adjust the display of data types (#25) | SQL | Ported via SQL regeneration (`year`, `binary`, `varbinary`, `bit` display). |
| 14 | `e4f58ea` | Some supplementary revisions to #25 (#26) | SQL | Ported via SQL regeneration. |
| 15 | `3debcfa` | Some environments might require ICU (#27) | Docs | Documented in `README.md`. |
| 16 | `bf7f1c0` | README: remote login with `mysql` CLI (#28) | Docs | Documented in `README.md` (requires `pg_ctl restart` after changing `listen_addresses`, `F16b`). |
| 17 | `cc0a7d1` | Add `CONTRIBUTING.md` (#29) | Docs | File retained (`database_compat_mode` reference in it is obsolete in 18, `F16b`). |
| 18 | `b223ca4` | The version information indicates adjustments (#39) | C | Ported: handshake announces collation `45` (`utf8mb4_general_ci`) when `mysql.halo_mysql_version` is below `8.0`, and `255` otherwise. |
| 19 | `1b250eb` | `CMDTAG_CREATE_ROLE` / `CMDTAG_DROP_ROLE` (#38) | C | Covered by `mys_end_command()` (same as #11). |
| 20 | `0d621b7` | `CREATE USER ... IDENTIFIED BY` (#40) | Grammar | Ported: grammar regenerated and `IDENTIFIED` synced in `mys_kwlist.h`. |
| 21 | `d86ca29` | `mysql.uuid()` uses `gen_random_uuid()`, removes `uuid-ossp`, `aux_mysql` 1.5 | SQL | Ported: `port_aux_sql.py` includes `1.4--1.5`, and `aux_mysql.control` drops `requires = 'uuid-ossp'`. |
| 22 | `936b453` | Adjust comment content (#46) | C | Ported header comments in `sysvar_core.c`, `uuid_short_core.c`, `systemVar.h` and `uuidShort.h`. |
| 23 | `58cbe8c` | Merge branch `master` | Merge | Merge commit (same as #22). |
| 24 | `264834a` | `SHOW ENGINE INNODB STATUS` | Grammar | Ported via grammar regeneration (returns MySQL errno 1235 with message `Halo does not support 'show engine ** status'`). |
| 25 | `f3518a1` | Improve `show_create_table_impl` / `show_table_full_columns` | SQL | SQL regenerated and column collation names accepted on replay; in `v18.6`, full `SHOW CREATE TABLE` replay was blocked by literal `\n` and missing `AUTO_INCREMENT` (`F06`, fixed locally in `9dc937f`). |
| 26 | `3e43ac3` | fix #47: `SHOW CHARACTER SET WHERE` (#48) | Grammar | Ported via grammar regeneration. |
| 27 | `cdbd589` | Support `ALTER USER` (#50) | C | Covered by `mys_end_command()` (same as #11). |
| 28 | `6d871d5` | Merge PG-14.18 (#52) | Kernel + C | PG 14.18 back-patches already in PG 18.6; `mysql.ci_collation` removed; column collation mapping moved to `rectify_column_collation()` in `mys_rewrite.c` (`v18.6` had a regression on `ALTER TABLE ADD` for binary tables and array columns, `F09a`/`F09b`; `F09a` fixed locally in `9dc937f`). |
| 29 | `6602ba8` | Merge PG-14.18 (#53) | Merge | Empty merge commit. |
| 30 | `154ce7a` | Fix bugs (`SHOW WARNINGS` disconnect, `mysql.setval`, empty-table `AUTO_INCREMENT`, `> int4` start, `MODIFY` identity, collation table rewrite) | SQL + C | Syntax errors do not disconnect; `> int4` start and PG 18 `ALTER TYPE` collation rewrite work; in `v18.6`, `mysql.setval`, empty-table reset and `MODIFY` identity had regressions (`F01`–`F03`, `F07`, `F08`, fixed locally in `9dc937f`). |
| 31 | `c742044` | Supports compilation on macOS (#60) | C | Ported macOS conditional in `uuid_short_core.c` and `ulong` replacement in grammar (verified by code inspection; not built on macOS in the EL9 review). |
| 32 | `e271848` | Update `configure` (#61) | Kernel | Not applicable (PG 14 `configure` cleanup). |
| 33 | `ecd1942` | improve detail of transaction (#62) | C | Covered by `mys_txn.c` (subsequent statements after `COMMIT` / `ROLLBACK` start a new transaction under `autocommit=0`). |
| 34 | `b910654` | Add Discord link to `README` | Docs | Kept in `v18.6` `README.md`. |
| 35 | `eb69c22` | Add acknowledgment for IMT Atlantique student project | Docs | Kept in `v18.6` `README.md`. |
| 36 | `90fc8d7` | Update `COPYRIGHT` | Docs | Kept in `contrib/aux_mysql/COPYRIGHT`. |
