---
title: "Protocol hook"
description: "The 12-file kernel patch that lets an extension serve another wire protocol on its own port."
weight: 10
icon: fa-solid fa-plug
---

The Mimus protocol hook is a 12-file, +357/−18-line patch on PostgreSQL 18.6 ([`pgsty/openhalo`](https://github.com/pgsty/openhalo) commit `c4b3cbe`). Of the 357 added lines, 181 live in two new files (`src/backend/postmaster/protocol_extension.c` and `src/include/postmaster/protocol_extension.h`). Nothing in the patch is specific to MySQL: it intercepts only the points where a backend process talks to its client.

## How a connection flows {#flow}

1. An extension loaded via `shared_preload_libraries` calls `RegisterProtocolExtension()` from `_PG_init()` and receives a numeric `protocol_id` (`1..MAX_PROTOCOL_EXTENSIONS`, where `MAX_PROTOCOL_EXTENSIONS` is `8` and `0` is the native PostgreSQL protocol).
2. During startup, `PostmasterMain()` invokes each registered extension's `listen_init` callback. The callback calls `ListenServerPortForProtocol()` to bind its TCP port or Unix socket, and the postmaster records the `protocol_id` in `ListenSocketProtocols[]`.
3. When `ServerLoop()` accepts a connection, it copies the socket's `protocol_id` into `ClientSocket.protocol_id` and forks a regular PostgreSQL backend.
4. `BackendInitialize()` looks up `MyProtocolExtension = GetProtocolExtension(client_sock->protocol_id)`. If `MyProtocolExtension` is `NULL`, the backend runs the unmodified PostgreSQL wire protocol. If it is set, the backend routes handshake, authentication, command reading, top-level query parsing, tuple output and error reporting through the extension's callbacks.

Because each connection is still a standard PostgreSQL backend, `max_connections`, `pg_stat_activity`, `pg_hba.conf`, TLS (`secure_open_server()`, `ssl_*`, `hostssl`, `pg_stat_ssl`) and query cancellation continue to work without duplicate infrastructure.

## Callbacks in ProtocolExtensionConfig {#callbacks}

The `ProtocolExtensionConfig` structure defines 12 callbacks modeled after Babelfish's protocol config so that protocol implementations can adapt to either interface.

| Callback / function | Location | Role |
| --- | --- | --- |
| `RegisterProtocolExtension()` / `listen_init` + `ListenServerPortForProtocol()` | `postmaster.c`, `protocol_extension.c` | Register the protocol during `shared_preload_libraries`, open the extra listen socket, and pass `ClientSocket.protocol_id` to child backends |
| `start` | `backend_startup.c` | Replace `ProcessSSLStartup()` and `ProcessStartupPacket()`; perform the protocol handshake, populate `port->user_name` and `port->database_name`, and set `MyBackendType = B_BACKEND` |
| `authenticate` | `postinit.c` | Replace `ClientAuthentication()` inside `PerformAuthentication()`, after shared catalogs are readable |
| `read_command` / `process_command` | `postgres.c` | Replace `SocketBackend()` in the `PostgresMain()` loop. Returning `PqMsg_Query` sends a NUL-terminated query string through `exec_simple_query()`; other protocol packets are consumed by `process_command` |
| `parse_query` | `postgres.c` (`pg_parse_client_query()`) | Replace the parser for top-level client queries (`exec_simple_query()` and `exec_parse_message()`); SQL function bodies and extension scripts keep using native `pg_parse_query()` |
| `create_dest_receiver` / `end_command` / `null_command` / `send_ready_for_query` | `dest.c` | Encode result tuples (`DestRemote`, `DestRemoteExecute`, `DestRemoteSimple`), command completion tags, empty-query responses and ready-for-query packets |
| `send_message` | `elog.c` | Replace `send_message_to_frontend()` to encode errors and notices (for example, mapping `SQLSTATE` to MySQL error numbers) |
| `report_param_status` / `comm_reset` | `guc.c`, `postgres.c` | Intercept `GUC_REPORT` parameter broadcasts and reset protocol state during error recovery |
{.wide}

## Files touched {#files}

| File | Diff | Change |
| --- | --- | --- |
| `src/include/postmaster/protocol_extension.h` | +123 (new) | `ProtocolExtensionConfig`, `MyProtocolExtension` and registration prototypes |
| `src/backend/postmaster/protocol_extension.c` | +58 (new) | Protocol registry (`MAX_PROTOCOL_EXTENSIONS = 8`) |
| `src/backend/postmaster/postmaster.c` | +52 | `ListenSocketProtocols[]`, `listen_init` dispatch, `ListenServerPortForProtocol()` |
| `src/backend/tcop/backend_startup.c` | +38/−5 | Sets `MyProtocolExtension` and dispatches `start` |
| `src/backend/tcop/postgres.c` | +32/−5 | `read_command`, `pg_parse_client_query()`, `process_command`, `comm_reset` |
| `src/backend/tcop/dest.c` | +27 | `create_dest_receiver`, `end_command`, `null_command`, `send_ready_for_query` |
| `src/backend/utils/misc/guc.c` | +13/−4 | `report_param_status` in `ReportGUCOption()` |
| `src/backend/utils/error/elog.c` | +9 | `send_message` in `send_message_to_frontend()` |
| `src/backend/utils/init/postinit.c` | +4/−1 | `authenticate` in `PerformAuthentication()` |
| `src/include/libpq/libpq-be.h` | +1 | Appends `int protocol_id` to the end of `ClientSocket` |
| `src/backend/postmaster/Makefile` | +1 | Builds `protocol_extension.o` |
| `src/backend/postmaster/meson.build` | +1 | Builds `protocol_extension.c` |
{.wide}

## Patch depth and ABI {#depth}

Compared against other multi-dialect PostgreSQL forks (`src/` non-test files relative to stock PostgreSQL):

| Kernel | Diff against stock PostgreSQL | Scope of kernel changes |
| --- | --- | --- |
| Protocol hook (`pg18-protocol-hooks`) | 12 files, +357/−18 | Client communication boundary only: listen, handshake, auth, command loop, client parser entry, tuple/error output |
| Babelfish 6.2 (PG 18.6) | 277 files, +14,057/−734 | Protocol hooks plus 143 analyzer, planner, executor and catalog hooks for T-SQL |
| IvorySQL 5.6 (PG 18.6) | 2,782 files, +887,695/−5,188 | In-tree Oracle parser, PL/iSQL, built-in types and system catalog column changes |
| openHalo 1.0 (PG 14) | ~320 modified files + ~110,000 added lines | Forked PG 14 analyzer and executor; modified `DestReceiver` signatures, `pg_proc` columns and `N_ACL_RIGHTS` |
{.wide}

The protocol hook does not touch the analyzer, planner, executor, system catalogs, parse-tree nodes or storage layer. Native PostgreSQL connections execute the same code paths as stock PostgreSQL plus a `MyProtocolExtension == NULL` check. The only structure change is `int protocol_id` at the end of `ClientSocket`, a structure passed only from the postmaster to backend startup and never allocated or read by extensions. All MySQL authentication, prepared statements, transaction semantics and SQL rewrites in OpenHalo 18 (`aux_mysql`) were implemented in the extension without changing a single line of this kernel patch. See [ABI compatibility](/docs/kernel/abi/).

## Verification across forks {#portability}

All portability builds and test suites below ran on 2026-11-07 on EL9 aarch64 with `--enable-debug --enable-cassert`. Results apply only to those builds.

| Target kernel | Baseline | Patch application | Kernel regression | Native fork suite | MySQL suite |
| --- | --- | --- | --- | --- | --- |
| Stock PostgreSQL | 18.6 | 12 files, +357/−18 | 231/231 | — | Passes |
| OrioleDB (`patches18_4`) | 18.6 | Same patch, 0 conflicts (3 overlapping files merge cleanly) | 231/231 | OrioleDB 1.10.2 `regresscheck`: 11/52 fail, identical to unpatched baseline | Passes |
| Percona Server for PostgreSQL 18.4.2 | 18.4 | Same patch, 0 conflicts (1 overlapping file merges cleanly) | 231/231 | `pg_tde` 2.2.2 TAP: 7/41 fail vs 10/41 unpatched baseline (no new failures) | Passes |
| IvorySQL 5.6 | 18.6 | Same patch, 2 context conflicts (`backend_startup.c`, `exec_parse_message`) | 231/231 | Oracle regression: 237/237 | Passes in both `pg` and `oracle` modes |
| Babelfish 6.2 | 18.6 | Uses Babelfish's own `ProtocolExtensionConfig` + 2-file, +36/−5 delta (`fn_parse_query`, `PROTOCOL_EXTENSION_FALLTHROUGH`) | 233/233 | Tested on the merged research base (see [Unified base research](/docs/kernel/unified-base/)) | Passes |
| PostgreSQL 19rc1 | 19rc1 | 11 files apply cleanly; 1 hunk conflict in `backend_startup.c` (`ProcessStartupPacket()` dropped two parameters) | 239/239 | — | Extension has 47 compile errors (see [PostgreSQL 19](/docs/kernel/pg19/)) |
{.wide}
