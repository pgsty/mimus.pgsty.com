---
title: "On other kernels"
description: "Running aux_mysql on IvorySQL, OrioleDB, Percona and Babelfish kernels, and mapping ENGINE= to access methods."
weight: 20
icon: fa-solid fa-shuffle
---

Because the 12-file [Protocol hook](/docs/kernel/protocol-hook/) touches only the boundary where a backend talks to a client (`postmaster.c`, `backend_startup.c`, `postinit.c`, `postgres.c`, `dest.c`, `elog.c`, `guc.c`), the patch and the `aux_mysql` extension were tested across four other PostgreSQL 18 forks on 2026-11-07 (Enterprise Linux 9 aarch64, `--enable-debug --enable-cassert` research builds).

> [!NOTE]
> The cross-kernel verification below used the 2026-11-07 research build (`v18.6` baseline). Local post-review commit `9dc937f` (unpushed) adds `SetSequenceValueAtLeast` in `src/backend/commands/sequence.c` to fix `F02`/`F03`, so running newer `aux_mysql` builds on other forks also requires porting that sequence API. Neither OrioleDB nor Babelfish is part of Mimus 1; see [Roadmap](/docs/intro/roadmap/).

## Verification across four PostgreSQL 18 forks {#matrix}

| Kernel fork | Base version | Fork diff in `src/` (non-test) | Kernel change needed for MySQL | Core PG regression | Fork's own suite | Bundled MySQL suite |
| --- | --- | --- | --- | --- | --- | --- |
| Stock PostgreSQL | 18.6 | — | 12-file protocol hook (`+357/−18`) | 231 / 231 | — | Passes |
| IvorySQL 5.6 | 18.6 | 1,604 files | Same 12-file hook (2 context conflicts) | 231 / 231 | Oracle regression 237 / 237 | Passes in both `pg` and `oracle` modes |
| OrioleDB `patches18_4` | 18.6 | 210 files (`+6,117/−1,505`) | Same 12-file hook (0 conflicts) | 231 / 231 | `orioledb` 1.10.2 `regresscheck`: 11 / 52 fail (identical to unpatched baseline) | Passes |
| Percona Server for PG 18.4.2 | 18.4 | 36 files (`+12,670/−253`) | Same 12-file hook (0 conflicts) | 231 / 231 | `pg_tde` 2.2.2 TAP: 7 / 41 fail vs 10 / 41 unpatched (0 new failures; requires external Vault/KMIP) | Passes |
| Babelfish 6.2 | 18.6 | 269 files (`+14,057/−734`) | Uses Babelfish's own protocol API + 2-file delta (`+36/−5`) | 233 / 233 | Coexistence verified in [Unified base study](/docs/kernel/unified-base/) | Passes |

OrioleDB and Percona (`pg_tde`) modify the storage layer (TableAM, checkpoints, undo logs, SMGR and WAL encryption), so the 12-file protocol hook applied cleanly with zero text conflicts. Only three files overlapped in OrioleDB (`postmaster.c`, `elog.c`, `postinit.c`) and one in Percona (`postmaster.c`), each registering independent hooks.

## IvorySQL: three dialects in one instance {#ivorysql}

Applying the 12-file protocol hook to IvorySQL 5.6 allowed a single instance to serve three wire/dialect combinations against the same tables:

- **Port 1521 (Oracle compatibility)**: `SYSDATE`, `DUAL`, `NVL`, PL/iSQL and `VARCHAR2`.
- **Port 3317 (MySQL protocol)**: `aux_mysql` DDL and DML; tables created from MySQL are readable from the Oracle port.
- **Port 5443 (Native PostgreSQL)**: standard libpq connections.

Running `aux_mysql` alongside IvorySQL exposed three runtime collisions that were resolved in the extension:

1. **Duplicate `sys` schema**: IvorySQL (and Babelfish) create a `sys` schema. openHalo's `aux_mysql` also created an unused `sys` schema (the MySQL parser maps `sys` queries to `mys_sys`), causing `CREATE EXTENSION` to fail. `port_aux_sql.py` was updated to omit creating `sys`.
2. **Database-wide casts**: PostgreSQL casts do not belong to a schema. `aux_mysql` creates 47 casts between built-in types and IvorySQL's Oracle mode creates 268, colliding on `varchar → bigint`. `port_aux_sql.py` was updated to keep existing casts rather than failing. Because 5 of `aux_mysql`'s 47 casts are implicit and affect all sessions in the same PostgreSQL database, keep MySQL in a dedicated database.
3. **`shared_preload_libraries` overwrite**: IvorySQL sets `shared_preload_libraries = 'gb18030_2022, liboracle_parser, ivorysql_ora'` in `ivorysql.conf`. Appending a second `shared_preload_libraries = 'aux_mysql'` line silently overwrote the Oracle libraries and broke port 1521; preload lists must be combined into a single comma-separated string.

## Babelfish: running on Babelfish's protocol API {#babelfish}

Babelfish 6.2 already defines a `ProtocolExtensionConfig` structure in `libpq-be.h` (`listen_init_hook` and `listen_add_socket()`) that is structurally similar to the 12-file protocol hook. Instead of applying the protocol hook patch, `aux_mysql` detects Babelfish headers at compile time (`HALO_BABELFISH_API`, ~300 lines of adapter code) and requires only a 2-file kernel delta on Babelfish (`+36/−5` lines):

1. **Client parser hook (`fn_parse_query`)**: Babelfish's `raw_parser_hook` is only invoked when `sql_dialect == TSQL`, a global switch checked in 160 places across the Babelfish kernel that a MySQL session cannot enable. The delta appends `fn_parse_query` at the end of `ProtocolExtensionConfig` (preserving positional initialization for `babelfishpg_tds`) and calls it from `pg_parse_client_query()`.
2. **Command fallthrough (`PROTOCOL_EXTENSION_FALLTHROUGH`)**: in Babelfish, once `fn_process_command()` is set it takes over every command, while `exec_simple_query()` is `static` in `postgres.c`. Allowing `fn_process_command()` to return `PROTOCOL_EXTENSION_FALLTHROUGH` hands `COM_QUERY` back to the native query loop.

Unlike the 12-file hook, Babelfish's `ListenServerPort()` tags every socket it opens as libpq, so `aux_mysql`'s Babelfish adapter opens its own TCP socket (just as `babelfishpg_tds` does), sets `MyBackendType = B_BACKEND` in `fn_start`, and handles authentication timeouts and connection logging inside `fn_authenticate`.

In the subsequent [Unified base study](/docs/kernel/unified-base/), `babelfishpg_tds` (TDS on port 1433) and `aux_mysql` (MySQL on port 3306) ran simultaneously in one instance on separate PostgreSQL databases.

## Mapping `ENGINE=` and `ENCRYPTION=` to table access methods {#storage-options}

When `aux_mysql` runs on a kernel with additional table access methods (such as OrioleDB's `orioledb` or Percona's `tde_heap` from `pg_tde`), it maps MySQL table options that openHalo 1.0 previously ignored:

| MySQL table option | PostgreSQL mapping in `aux_mysql` |
| --- | --- |
| `ENGINE=InnoDB` / `ENGINE=MyISAM` | Keeps the default `heap` table access method. |
| `ENGINE=<name>` (e.g. `ENGINE=OrioleDB`) | Sets the table access method to `<name>` (`orioledb`) on `CREATE TABLE`, or runs `ALTER TABLE ... SET ACCESS METHOD <name>` on `ALTER TABLE`. |
| `ENCRYPTION='Y'` | Selects the `tde_heap` access method when `pg_tde` is installed; raises an error if `pg_tde` is not installed so a table requested as encrypted is never stored in cleartext. |
{.fields}

### Why DDL subcommands must fire event triggers {#event-triggers}

Integrating `aux_mysql` with `pg_tde` exposed a cross-extension interaction that applies to any multi-extension PostgreSQL kernel:

`pg_tde` decides whether a newly created relation file is encrypted inside a `ddl_command_start` event trigger. `aux_mysql` originally executed the PostgreSQL `ALTER TABLE` commands decomposed from a MySQL `ALTER TABLE` statement using `PROCESS_UTILITY_SUBCOMMAND`, which bypasses PostgreSQL event triggers. As a result, `ALTER TABLE t ENCRYPTION='Y'` (and `ALTER TABLE t MODIFY ...` on an already encrypted table) produced a table whose catalog entry showed `tde_heap` while its data file on disk was written in cleartext.

Switching `mys_utility.c` from `PROCESS_UTILITY_SUBCOMMAND` to `PROCESS_UTILITY_QUERY` ensures that `ddl_command_start` event triggers fire on every rewritten DDL operation, and `tests/engines_check.sh` scans the underlying relation files to verify that no plaintext appears on disk.
