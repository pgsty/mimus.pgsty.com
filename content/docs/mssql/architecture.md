---
title: "How Babelfish works"
description: "TDS listener, T-SQL parser, database-to-schema mapping and the four Babelfish extensions on a patched PostgreSQL kernel."
weight: 10
icon: fa-solid fa-diagram-project
---

Babelfish for PostgreSQL enables a PostgreSQL server to accept Microsoft SQL Server connections over the Tabular Data Stream (TDS) wire protocol on port `1433` while continuing to serve native PostgreSQL connections on port `5432`. It combines a patched PostgreSQL kernel with four loadable extensions.

## Kernel patches and the four extensions {#components}

Unlike service gateways that run outside PostgreSQL, Babelfish is a **session database protocol**: each TDS client connection is handled by a PostgreSQL backend process with session state, transactions and T-SQL dialect semantics. Its implementation is split between kernel hooks and extensions:

| Component | Repository / scope | Responsibility |
| --- | --- | --- |
| Patched PostgreSQL kernel | `postgresql_modified_for_babelfish` (`BABEL_6_2_STABLE__PG_18_6`, commit `6ba0d062`) | Modifies 263 code and 5 build files in `src/` (+14,000/−721 lines, 93 headers); adds 143 parser/analyzer/executor/catalog hooks, `ProtocolExtensionConfig`, 2 kernel GUCs (`babelfishpg_tsql.sql_dialect`, `enable_domain_typmod`) and the in-memory `ENR` catalog for temporary objects |
| `babelfishpg_tds` | `babelfish_extensions` (preload required) | Listens on TCP port `1433`, runs the TDS `PRELOGIN`, TLS and `LOGIN7` handshakes, reads TDS packets, and encodes result sets and error tokens |
| `babelfishpg_tsql` | `babelfish_extensions` | Provides the ANTLR4-based `pltsql` parser and language handler, T-SQL system views (`sys.*`), catalog metadata, stored procedures and T-SQL execution rules |
| `babelfishpg_common` | `babelfish_extensions` | Defines SQL Server data types (`sys.varchar`, `sys.nvarchar`, `sys.datetime`, `sys.datetime2`, `sys.datetimeoffset`, `sys.uniqueidentifier`, `sys.tinyint`, `sys.bit`, `sys.sql_variant`, `sys.varbinary`), operators and implicit type-coercion rules |
| `babelfishpg_money` | `babelfish_extensions` | Implements the fixed-precision `sys.money` and `sys.smallmoney` types |
{.wide}

Babelfish also requires the standard PostgreSQL `uuid-ossp` contrib extension. Only `babelfishpg_tds` must be listed in `shared_preload_libraries`.

## TDS connection flow and query handling {#query-flow}

When a SQL Server client connects to port `1433`:

1. **`PRELOGIN` negotiation**: `babelfishpg_tds` exchanges connection attributes with the client, including the TDS protocol version (`TDSv7.0` through `TDSv7.4`, controlled by `babelfishpg_tds.tds_default_protocol_version`) and packet size (`babelfishpg_tds.tds_default_packet_size`, default `4096`, range `512`–`32767`).
2. **TLS / SSL encryption**: Babelfish reuses PostgreSQL's native SSL support (`ssl = on` in `postgresql.conf`). By default (`babelfishpg_tds.tds_ssl_encrypt = false`), the login packet is encrypted and full-session encryption is negotiated if requested by the client. Setting `babelfishpg_tds.tds_ssl_encrypt = true` enforces encryption for the entire connection and rejects clients that do not support TLS (`ENCRYPT_CLIENT_CERT` is unsupported).
3. **`LOGIN7` authentication**: the client authenticates with a SQL Server login mapped to a PostgreSQL role and is placed inside the PostgreSQL database named by `babelfishpg_tsql.database_name` (default `babelfish_db`). Because `babelfishpg_tds` does not support `scram-sha-256` HBA rules, `pg_hba.conf` must contain an `md5` (or `password`) rule for the Babelfish database.
4. **T-SQL parsing and execution**: for TDS sessions, the backend sets `babelfishpg_tsql.sql_dialect = 'tsql'`. Incoming T-SQL batches pass through `raw_parser_hook` into the `pltsql` parser (`babelfishpg_tsql`), while analyzer hooks override identifier truncation, collation lookup, data-type precedence (`determine_datatype_precedence_hook`), implicit casts (`find_coercion_pathway_hook`) and function overload resolution (`func_select_candidate_hook`). The standard PostgreSQL optimizer and executor then run the plan, and `babelfishpg_tds` serializes rows back into TDS tokens.

## Databases, schemas and migration modes {#migration-modes}

All TDS connections connect to a single PostgreSQL database (`babelfishpg_tsql.database_name`). Inside that PostgreSQL database, Babelfish creates the `sys` and `information_schema_tsql` schemas plus the emulated SQL Server system databases `master` and `tempdb` (unlike SQL Server, Babelfish does not reinitialize `tempdb` on server restart).

Before calling `CALL sys.initialize_babelfish('<owner>')`, `babelfishpg_tsql.migration_mode` determines how SQL Server user databases map onto PostgreSQL schemas. This setting cannot be changed after Babelfish is initialized:

| Mode | SQL Server databases | Mapping to PostgreSQL schemas | When to use |
| --- | --- | --- | --- |
| `single-db` (upstream default) | One user database | T-SQL schema `<schema>` maps to PostgreSQL schema `<schema>` (`dbo.t1` → `dbo.t1`) | Migrating a single SQL Server database, especially when planning a later move to native PostgreSQL |
| `multi-db` (Pigsty template default) | Multiple user databases (`CREATE DATABASE`, `USE <db>`, cross-database joins) | T-SQL `<db>.<schema>` maps to PostgreSQL schema `<db>_<schema>` (`mydb.dbo.t1` → `mydb_dbo.t1`) | Consolidating multiple SQL Server databases or running cross-database T-SQL queries |
{.wide}

Key configuration parameters in `postgresql.conf`:

| Parameter | Default | Description |
| --- | --- | --- |
| `babelfishpg_tds.port` | `1433` | TCP port for the TDS listener (`1`–`65535`) |
| `babelfishpg_tds.listen_addresses` | `localhost` / `*` | IP addresses or hostnames for TDS connections |
| `babelfishpg_tds.tds_ssl_encrypt` | `false` | Enforce TLS encryption across the entire TDS session |
| `babelfishpg_tds.tds_default_packet_size` | `4096` | Default TDS packet size in bytes (`512`–`32767`) |
| `babelfishpg_tsql.database_name` | `babelfish_db` | PostgreSQL database that hosts the Babelfish environment |
| `babelfishpg_tsql.migration_mode` | `single-db` | `single-db` or `multi-db`; immutable after `sys.initialize_babelfish` |
| `babelfishpg_tsql.server_collation_name` | `sql_latin1_general_cp1_ci_as` | Default server collation; immutable after initialization |
| `babelfishpg_tsql.default_locale` | `en_US` | Default locale when creating collations; immutable after initialization |
{.wide}

## Running MySQL on Babelfish's protocol API {#protocol-interface}

Babelfish's kernel patch includes its own protocol extension framework (`ProtocolExtensionConfig` in `src/include/libpq/libpq-be.h`, initialized via `listen_init_hook` and `listen_add_socket()`). Because it solves the same connection-handoff problem as the 12-file [Mimus protocol hook](/docs/kernel/protocol-hook/), merging the two directly produces 11 conflicts across 6 files (including duplicate `protocol_extension.h` headers and `ProtocolExtensionConfig` definitions).

On a kernel that already carries Babelfish (the research base and the planned **Mimus 2** release), Mimus drops the 12-file patch and runs the MySQL extension (`aux_mysql`) directly on Babelfish's `ProtocolExtensionConfig` with a 2-file (+36/−5 lines) kernel delta (`babelfish-6.2-mysql-delta.patch`) and a ~300-line compile-time adapter (`HALO_BABELFISH_API`):

1. **Per-connection parser callback (`fn_parse_query`)**: Babelfish's `raw_parser_hook` only triggers when `babelfishpg_tsql.sql_dialect = 'tsql'`, and that GUC is checked 198 times across 49 kernel files for T-SQL behavior. Appending `fn_parse_query` to the end of `ProtocolExtensionConfig` lets `pg_parse_client_query()` dispatch top-level client queries on port `3306` to the MySQL parser without altering `sql_dialect` or breaking positional initialization in `babelfishpg_tds`.
2. **Command loop fallthrough (`PROTOCOL_EXTENSION_FALLTHROUGH`)**: Babelfish's `fn_process_command` takes over the entire command loop while `exec_simple_query` is `static` in `postgres.c`. Returning `PROTOCOL_EXTENSION_FALLTHROUGH` hands `COM_QUERY` back to PostgreSQL's standard query loop while keeping other `COM_*` packets in the extension.

With this delta, `babelfishpg_tds` (port `1433`) and `aux_mysql` (port `3306`) run side by side in one instance (see [Research results](/docs/mssql/status/#coexistence)).

## Try it today with Pigsty {#try-with-pigsty}

While Babelfish is scheduled for **Mimus 2** rather than Mimus 1 (see [ABI impact](/docs/mssql/abi/)), [Pigsty](https://pigsty.io/docs/pgsql/kernel/babelfish/) already builds and packages Babelfish for PostgreSQL 17 and 18 on EL 8/9/10, Debian 12/13 and Ubuntu 22/24/26 (`x86_64` and `aarch64`). You can deploy a standalone Babelfish cluster today with Pigsty's `mssql` template:

```bash
./configure -c mssql
./deploy.yml
sqlcmd -S <ip>,1433 -U <user> -P <password> -d mssql
```

The `mssql` template defaults to `pg_version: 17`, `babelfishpg_tsql.migration_mode = 'multi-db'` in database `mssql`, and an `md5` HBA rule; set `pg_version: 18` in the generated inventory before running `./deploy.yml` to select the PostgreSQL 18 build. For full upstream documentation, see the [Babelfish website](https://babelfishpg.org/) and the [Babelfish GitHub Wiki](https://github.com/babelfish-for-postgresql/babelfish-for-postgresql/wiki).

## Source and credit {#source}

Parts of the architecture, TDS protocol and configuration descriptions on this page are summarized and adapted from the Babelfish project website documentation (`babelfish-for-postgresql/babelfish_project_website`, commit `f468c5ed`), © Babelfish for PostgreSQL contributors, licensed under Apache-2.0 (with BSD-3-Clause noted in the upstream website README credits). The protocol-interface and Pigsty sections come from the November 2026 Mimus unified-base study and the Pigsty documentation (CC BY 4.0).
