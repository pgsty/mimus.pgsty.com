---
title: "How it works"
description: "How a MySQL connection becomes a PostgreSQL backend: handshake, parse, rewrite, execute, reply."
weight: 30
icon: fa-solid fa-diagram-project
---

OpenHalo 18 serves the MySQL wire protocol directly from PostgreSQL backends. A 12-file kernel patch ([Protocol hook](/docs/kernel/protocol-hook/)) lets an extension register a second listener and replace the client wire loop; the `aux_mysql` extension supplies the MySQL packet handler, parser, parse-tree rewriter, DDL hook and function library.

## End-to-end connection flow {#flow}

```text
PostgreSQL 18.6 + protocol extension hooks (12 files, +357/-18)
  postmaster: listens on 5432 (libpq) and 3306 (MySQL) -> regular backends
  backend:    start (handshake) -> authenticate (HBA + verifier) -> read_command
              -> parse_query -> analyze / plan / execute -> DestReceiver -> end_command / send_message
       |
aux_mysql (contrib/aux_mysql)
  mysql_proto.c   MySQL wire packets, text and binary result sets, SQLSTATE -> MySQL errno
  mys_auth.c      caching_sha2_password (fast-auth shmem cache, TLS / RSA-OAEP full auth)
  mys_stmt.c      COM_STMT_PREPARE / EXECUTE / CLOSE / RESET / SEND_LONG_DATA
  mys_txn.c       autocommit, implicit commits, statement-level rollback via savepoints
  parser/         openHalo MySQL grammar (mys_gram.y + mys_scan.l, ~29.5k lines)
  mys_rewrite.c   raw parse-tree rewrite before pg_analyze_and_rewrite
  mys_utility.c   ProcessUtility_hook for MySQL DDL and ENGINE= / ENCRYPTION= mapping
  mysm/ + sql/    openHalo C runtime (~15.4k lines) and SQL catalog (~35k lines)
```

Every MySQL connection passes through four stages inside a normal PostgreSQL backend process:

1. **Listener and backend fork**: during `_PG_init`, `aux_mysql` registers its `ProtocolExtensionConfig` and asks `postmaster` to listen on `mysql.port` (default 3306). Accepted sockets carry the extension's `protocol_id` into the forked child process. Because each MySQL connection is a standard backend, it counts against `max_connections`, appears in `pg_stat_activity`, and obeys PostgreSQL signal handling and query cancellation.
2. **Handshake and authentication**: the `start` callback replaces the libpq startup packet with the MySQL initial handshake packet (`mysql.halo_mysql_version`, a 20-byte random scramble, and default collation `45` below 8.0 or `255` for 8.0+) and sets `MyBackendType = B_BACKEND`. Once shared catalogs are initialized, `authenticate` checks `pg_hba.conf` and verifies `caching_sha2_password` or `mysql_clear_password` against `pg_authid.rolpassword`.
3. **Command loop**: `read_command` reads the next MySQL packet. Text queries (`COM_QUERY`) are handed back to PostgreSQL's `exec_simple_query` so transaction state, snapshots and portals follow the standard engine path. Non-query commands (`COM_INIT_DB`, `COM_PING`, `COM_STMT_*`, `COM_RESET_CONNECTION`, `COM_QUIT`) run in `process_command`.
4. **Result and error encoding**: `create_dest_receiver` encodes result rows in MySQL text or binary format; `end_command` sends `OK` or `EOF` packets with transaction and autocommit flags; `send_message` intercepts `elog`/`ereport` errors and translates PostgreSQL `SQLSTATE` codes into MySQL error numbers and states. `report_param_status` suppresses libpq `ParameterStatus` messages on MySQL sockets.

See [Protocol hook](/docs/kernel/protocol-hook/) for the exact kernel callback signatures and ABI properties.

## Query translation inside aux_mysql {#translation}

Unlike openHalo 1.0, which forked ~320 PostgreSQL 14 kernel files and modified the core analyzer and executor, OpenHalo 18 keeps all MySQL translation inside `aux_mysql`:

- **Client-only parser replacement (`parse_query`)**: the kernel hook calls `aux_mysql`'s parser only inside `pg_parse_client_query()` for top-level client statements. Internal SQL executed by `SPI`, PL/pgSQL functions, triggers and `CREATE EXTENSION` scripts continues to use PostgreSQL's native parser. The MySQL grammar (`mys_gram.y`) and scanner (`mys_scan.l`) are generated from openHalo's parser by `tools/port_grammar.py`, adapted to PostgreSQL 18 parse nodes (`A_Const` unions, `ReturningClause`, `PartitionStrategy`).
- **Raw parse-tree rewrite (`mys_rewrite.c`)**: before PostgreSQL's analyzer sees the query, `aux_mysql` walks the raw parse tree and rewrites MySQL constructs into standard PostgreSQL nodes:
  - Out-of-core enum tags (`AT_ModifyColumn`, `CONSTR_AUTOINC`, `ONCONFLICT_REPLACE`) become PostgreSQL `ALTER TABLE`, identity column and `ON CONFLICT` clauses.
  - `@user` and `@@system` variable expressions become function calls into the `mysql` schema.
  - String columns without an explicit `COLLATE` clause receive `COLLATE mysql.case_insensitive` (unless the table specifies a binary `COLLATE=`).
  - Tables with `AUTO_INCREMENT` or `ON UPDATE CURRENT_TIMESTAMP` columns schedule post-creation trigger and sequence setup.
- **DDL utility hook (`mys_utility.c`)**: a `ProcessUtility_hook` intercepts DDL statements that cannot be expressed as a single parse-tree rewrite, including `ALTER TABLE ... MODIFY / CHANGE / ADD INDEX / DROP INDEX / DROP PRIMARY KEY`, `USE <db>`, `SHOW` commands, and storage option mapping (`ENGINE=` and `ENCRYPTION='Y'`). Rewritten DDL subcommands are dispatched with `PROCESS_UTILITY_QUERY` rather than `PROCESS_UTILITY_SUBCOMMAND` so event triggers—such as `pg_tde`'s `ddl_command_start` encryption hook—always fire.
- **SQL and C runtime (`sql/aux_mysql.sql`, `src/mysm/`)**: generated from openHalo by `tools/port_aux_sql.py`, the SQL layer installs ~1,800 functions, ~500 operators, ~180 catalog views/tables and ~70 types or domains across the `mysql`, `mys_infor_schema` and `mys_sys` schemas, backed by ~15.4k lines of C for MySQL string/math functions, date/time types, session user variables and shared-memory global system variables.

## How MySQL concepts map to PostgreSQL {#mapping}

| MySQL concept | PostgreSQL representation in OpenHalo 18 |
| --- | --- |
| Connection on port 3306 | Regular PostgreSQL backend process attached to `mysql.database` (default `postgres`) |
| `CREATE DATABASE app` / `USE app` | `CREATE SCHEMA app` and `SET search_path = app, public, mysql` inside `mysql.database` |
| User and password | Role in `pg_authid`; `caching_sha2_password` validates against the role's SCRAM-SHA-256 or MD5 verifier |
| `AUTO_INCREMENT` column | `GENERATED BY DEFAULT AS IDENTITY` column plus a trigger that advances the sequence on explicit inserts/updates |
| Case-insensitive `VARCHAR` / `TEXT` | Column with `COLLATE mysql.case_insensitive` (ICU nondeterministic collation) |
| `ENGINE=<name>` | PostgreSQL table access method `<name>` (`InnoDB` and `MyISAM` keep the default `heap`) |
| `ENCRYPTION='Y'` | Table access method `tde_heap` (requires `pg_tde`; errors if `pg_tde` is not installed) |
| `@user_var` / `@@global_var` | Backend-local hash table (`mysm`) / shared-memory system variable table |
| Server configuration | `mysql.*` GUC parameters in `postgresql.conf` |
{.fields}
