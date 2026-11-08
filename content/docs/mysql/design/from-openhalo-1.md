---
title: "From openHalo 1.0"
description: "openHalo 1.0 forked about 320 kernel files; OpenHalo 18 moves all MySQL logic into one extension."
weight: 10
icon: fa-solid fa-code-compare
---

openHalo 1.0 (`HaloTech-Co-Ltd/openHalo`, tracked on branch `pg14` / tag `v1.0-pg14` in `github.com/pgsty/openhalo`) implemented MySQL compatibility by modifying the PostgreSQL 14 kernel directly. OpenHalo 18 (`v18.6`) keeps the openHalo MySQL grammar and function library, but moves the wire protocol, parser, analyzer rewrites and transaction semantics into the `aux_mysql` extension on top of a 12-file kernel hook.

## What openHalo 1.0 changed in PostgreSQL 14 {#openhalo-1}

An audit of the openHalo 1.0 tree against upstream PostgreSQL 14 (`REL_14_13` initially, later merged with `REL_14_18`) found six structural characteristics:

| Area | openHalo 1.0 (`v1.0-pg14`) |
| --- | --- |
| Base tree | Trimmed from commercial Halo on PostgreSQL 14; retains unused Oracle compatibility fields (`proaccess`), a backported `MERGE` implementation and TDS protocol tags. |
| Kernel diff | ~320 modified files (~12,000 lines changed) plus ~110,000 lines of new code inside `src/` (`mys_gram.y` ~24k lines, `mys_tablecmds.c` ~17k lines, and forked copies of the PG 14 analyzer and executor). |
| Extension ABI | Incompatible with stock PostgreSQL 14 binaries: modifies the `DestReceiver` callback signature, adds a column to `pg_proc`, and changes `N_ACL_RIGHTS` to 14. |
| Hook coupling | Defines `ParserRoutine` (~30 analyzer function pointers) and `ProtocolRoutine` inside the kernel, but compiles the MySQL implementation directly into the `postgres` binary. |
| Core type branches | Adds `if (MySQL protocol)` branches inside built-in PostgreSQL type functions (`bool`, `float`, `numeric`, `varlena`, `like`) for `1`/`0` boolean output, lenient numeric input and case-insensitive comparisons. |
| Native parser changes | `contrib/aux_mysql` (~35k lines of SQL + `mysm` C library) requires openHalo's modified native PostgreSQL parser during `CREATE EXTENSION` (accepting backticks, `"double-quoted"` string literals, `\'` escapes and `DATE(text)` in native SQL). |
{.fields}

## Why rebasing the 1.0 fork onto PostgreSQL 18 was rejected {#why-not-rebase}

Rebasing ~320 modified kernel files and ~110,000 lines of forked analyzer and executor code across four major PostgreSQL releases (15, 16, 17 and 18) was rejected for three reasons:

1. **Upstream structural churn**: between PostgreSQL 14 and 18, `MERGE` landed natively, `Value` nodes were replaced by `A_Const` unions, `returningList` became `ReturningClause`, `GrantRoleStmt` and `PartitionStrategy` changed, `varatt.h` was split out, and hundreds of analyzer and executor functions changed signatures.
2. **Repeated re-forking cost**: openHalo 1.0 duplicated `tablecmds.c`, `parse_clause.c`, `parse_expr.c` and `execMain.c` into `mys_*` counterparts. Every PostgreSQL major upgrade or security back-patch (such as the PG 14.18 merge in upstream commit `6d871d5`) required manually porting changes into the forked copies.
3. **Ecosystem isolation**: altering `pg_proc`, `DestReceiver` and `N_ACL_RIGHTS` broke pre-built PGDG extensions (PostGIS, pgvector, Citus, TimescaleDB), defeating the goal of combining MySQL wire compatibility with the PostgreSQL extension ecosystem.

## Side-by-side comparison: openHalo 1.0 vs OpenHalo 18 {#comparison}

| Dimension | openHalo 1.0 (`v1.0-pg14`) | OpenHalo 18 (`v18.6`) |
| --- | --- | --- |
| PostgreSQL base | PostgreSQL 14.18, ~320 kernel files modified | PostgreSQL 18.6 + generic protocol hooks (12 files, `+357/−18`) |
| Where MySQL lives | Compiled into the kernel (forked analyzer and executor) + `aux_mysql` SQL layer | Entirely in `contrib/aux_mysql` (`aux_mysql.so` + SQL), preloaded by default |
| Catalog and node ABI | Modifies `pg_proc`, `DestReceiver` and ACL bits | No catalog or parse-node change; `ClientSocket` in `libpq-be.h` appends `int protocol_id` (`sizeof(ClientSocket)` 144 → 152 bytes; see [ABI compatibility](/docs/kernel/abi/)) |
| Authentication | `mysql_native_password` | `caching_sha2_password` (MySQL 8 default) over TLS or RSA-OAEP, verified against PostgreSQL's `pg_authid` SCRAM/MD5 verifier; `mysql_clear_password` on request |
| Extension setup | Manual `CREATE EXTENSION aux_mysql` | Automatic in `mysql.database` (`postgres`) when `mysql.auto_create_extension = on` |
| Configuration | Core GUCs (`mysql.listener_on`, `mysql.port`, `mysql.halo_mysql_version`, `database_compat_mode`) | Custom GUCs with the same `mysql.*` names defined by `aux_mysql`; `database_compat_mode` and `mysql.ci_collation` removed |

## How `aux_mysql` replaces the kernel fork {#extension-design}

OpenHalo 18 moves the four kernel-resident layers of openHalo 1.0 into `aux_mysql` without adding MySQL-specific hooks to the kernel:

1. **Wire protocol and session lifecycle (`mysql_proto.c`, `mys_auth.c`, `mys_stmt.c`, `mys_txn.c`)**: ~3.4k lines of new C code implement the MySQL handshake, `caching_sha2_password`, `COM_STMT_*` binary prepared statements, autocommit, implicit DDL commits and savepoint-based statement rollback on top of the 12-file [Protocol hook](/docs/kernel/protocol-hook/).
2. **Scripted grammar and SQL translation (`tools/port_grammar.py`, `tools/port_aux_sql.py`)**: `port_grammar.py` rewrites openHalo's `mys_gram.y` to emit PostgreSQL 18 parse nodes, while `port_aux_sql.py` translates openHalo's `aux_mysql--*.sql` scripts into standard PostgreSQL SQL so the native PostgreSQL parser needs zero modifications.
3. **Raw parse-tree rewriting (`mys_rewrite.c`)**: where openHalo 1.0 added MySQL fields to core parse nodes and forked the analyzer, `aux_mysql` tags MySQL-specific syntax with out-of-core enum values (`AT_ModifyColumn`, `CONSTR_AUTOINC`, `ONCONFLICT_REPLACE`) and rewrites the raw parse tree into standard PostgreSQL nodes before `pg_analyze_and_rewrite()`.
4. **Utility hook and schema objects (`mys_utility.c`, `sql/aux_mysql.sql`)**: `ProcessUtility_hook` expands multi-step MySQL `ALTER TABLE` and `SHOW` commands, while ICU collations (`mysql.case_insensitive`), domains (`uint8`, `tinyint`), triggers (`AUTO_INCREMENT`, `ON UPDATE CURRENT_TIMESTAMP`) and operators in the `mysql` schema replace the hardcoded `if (MySQL)` branches in PostgreSQL's built-in type functions.
