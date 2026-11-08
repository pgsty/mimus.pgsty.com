---
title: "Extension matrix"
description: "Stock and rebuilt extension packages tested on each kernel variant, with the results and their causes."
weight: 40
icon: fa-solid fa-puzzle-piece
---

On 2026-11-07 (EL9 aarch64, `--enable-debug --enable-cassert`), stock PGDG and Pigsty PostgreSQL 18 RPM binaries—compiled against official PostgreSQL 18.6 headers—were installed unchanged into fresh instances of each kernel variant for smoke testing. Extensions that failed or crashed were then rebuilt from source against the target kernel's headers to separate layout mismatches from source-level API breaks.

## Stock package matrix {#stock-matrix}

Legend: `✅` loads and passes smoke tests unchanged · `❌` returns an error at runtime · `💥` crashes the backend (assertion failure or segmentation fault). Tested on 2026-11-07.

| Extension | Kind | Stock 18.6 | 18.6 + protocol hook | Babelfish 6.2 | OrioleDB | Unified base |
| --- | --- | --- | --- | --- | --- | --- |
| PostGIS 3.6 | C, spatial types and indexes | ✅ | ✅ | ✅ | ✅ | ✅ |
| `pgvector` 0.8 | C, index access method | ✅ | ✅ | ✅ | 💥 ³ | 💥 ³ |
| Citus 14.3 | C, distributed tables and columnar TableAM | ✅ | ✅ | 💥 ¹ | 💥 ⁴ | 💥 ⁴ |
| TimescaleDB 2.31 | C, hypertables and compression | ✅ | ✅ | ✅ | 💥 ⁴ | 💥 ⁴ |
| `pg_cron` | C, background worker scheduler | ✅ | ✅ | ✅ | ✅ | ✅ |
| `orafce` | C, Oracle compatibility functions | ✅ | ✅ | ✅ | ✅ | ✅ |
| VectorChord (`vchord`) | Rust (pgrx), index access method | ✅ | ✅ | ✅ ⁵ | 💥 ³ | 💥 ⁴ ⁵ |
| `vchord_bm25` + `pg_tokenizer` | Rust (pgrx), BM25 index access method | ✅ | ✅ | ✅ | 💥 ³ | 💥 ³ |
| `pg_search` (ParadeDB) | Rust (pgrx), index AM + custom scan | ✅ | ✅ | ❌ ¹ | 💥 ³ | 💥 ³ |
| `pg_graphql` | Rust (pgrx), GraphQL queries | ✅ | ✅ | ✅ | ✅ | ✅ |
| `pgs3` | Rust (pgrx), background worker + S3 HTTP | ✅ ² | ✅ ² | ✅ ² | ✅ ² | ✅ ² |
{.matrix .wide}

1. **Babelfish node-number and parse-node shifts**: Babelfish adds parse-tree node fields and inserts a new `NodeTag`, moving `T_OidList` from `472` to `473` (and bumping `$last_nodetag_no` from `479` to `480`). Stock Citus crashes on a `list->type == T_List` assertion or shifted parse-node layout; stock `pg_search` fails with `PgList does not contain oids`. Any precompiled binary (C or Rust) that checks node tag numbers is unsafe on a Babelfish kernel even if other smoke tests happen not to hit the shifted tags.
2. **`pgs3` smoke test**: On every kernel variant, the `pgs3` background worker starts and the HTTP listener responds `403 Forbidden` to an unsigned S3 request, confirming that the S3 protocol endpoint is active.
3. **OrioleDB `IndexAmRoutine` layout change**: OrioleDB inserts five callback fields into the middle of `IndexAmRoutine`. Extensions compiled against stock headers allocate a smaller structure and fill fields at stock offsets, triggering an `amoptions != NULL` assertion crash in the kernel.
4. **OrioleDB `TableAmRoutine` and index-fetch signature changes**: OrioleDB removes `tuple_insert_speculative`, changes `table_tuple_delete` and related callbacks in `TableAmRoutine`, and changes `index_fetch_tuple` from `ItemPointer` to `Datum tupleid` plus `is_rowid`. Stock binaries crash at runtime and also fail to compile from source without code adaptations.
5. **VectorChord rebuilds** (built with pgrx `0.19.3`, GCC ≥ 14 and `libclang`): Rebuilding against Babelfish 6.2 headers succeeds and passes tests because pgrx regenerates bindings from the patched headers. Rebuilding against the unified base fails to compile because pgrx generates bindings for OrioleDB's modified `index_fetch_tuple` signature while VectorChord's call site still passes an `ItemPointer`.

## Source rebuild results {#rebuild}

When an extension fails with stock binaries, rebuilding against the target kernel's headers distinguishes ABI layout shifts (fixed by recompiling) from API signature changes (which require editing the extension's source code).

| Extension | On Babelfish 6.2 | On OrioleDB | On Unified base |
| --- | --- | --- | --- |
| `pgvector` 0.8 | Stock package works | Rebuilds cleanly and passes ✅ | Rebuilds cleanly and passes ✅ |
| Citus 14.3 | Rebuilds and passes ✅ after renaming one conflicting `static` function (`check_log_statement`, exported by Babelfish) | **Fails to compile**: Citus columnar uses `TableAmRoutine` callbacks (`tuple_insert_speculative`, `table_tuple_delete`) changed by OrioleDB | **Fails to compile** (same `TableAmRoutine` break) |
| TimescaleDB 2.31 | Stock package works | **Fails to compile**: compression uses `TableAmRoutine` signatures changed by OrioleDB | **Fails to compile** (same `TableAmRoutine` break) |
| VectorChord (`vchord`) | Rebuilds cleanly with pgrx `0.19.3` and passes ✅ | Not rebuilt separately (same `index_fetch_tuple` signature change as unified base) | **Fails to compile**: `index_fetch_tuple` signature changed by OrioleDB |
| `pg_search` (ParadeDB) | **Not verified** (downloading third-party source was blocked by the sandbox policy; expected to pass once rebuilt with updated `NodeTag` bindings) | Not rebuilt | Not rebuilt |
{.wide}

## Percona 18.4.2 and pg_tde {#percona}

The five C extensions (PostGIS 3.6, `pgvector` 0.8, Citus 14.3, TimescaleDB 2.31 and `pg_cron`) were also tested on Percona Server for PostgreSQL 18.4.2 with the Mimus protocol hook applied (10 modified headers in total: 9 from Percona plus `libpq-be.h` from the protocol hook):

- **PostGIS 3.6, `pgvector` 0.8, Citus 14.3, `pg_cron`**: stock PG 18.6 packages load and pass unchanged (`✅`).
- **TimescaleDB 2.31**: the stock package (compiled against PostgreSQL 18.6) fails to load on Percona 18.4.2 with `undefined symbol: visibilitymap_clear_locked`. That symbol was added in PostgreSQL 18.6, so the failure is an 18.4 vs 18.6 minor-version mismatch rather than a Percona patch break. Rebuilding TimescaleDB against the 18.4.2 tree succeeds and passes (`✅`). On a PostgreSQL 18.6 base with the Percona patches (and after the add-only wrapper fix described in [Storage patches for pg_tde](/docs/kernel/storage-patches/#add-only)), stock 18.6 packages work directly.

> [!WARNING] Runtime guard when `pg_tde` is loaded
> When `pg_tde` is actively preloaded, the Percona kernel sets `percona_allow_upstream_smgr_api = false` and rejects calls to the upstream `RelationCreateStorage()`, `smgrcreate()` and `index_create()` functions so that no extension creates unencrypted files behind `pg_tde`'s back. As noted in Percona's commit messages and confirmed in the unified-base tests, TimescaleDB, Citus columnar and unpatched OrioleDB fail when creating storage in an instance where `pg_tde` is loaded.

## Limits of these tests {#limits}

- All tests ran in single-extension PostgreSQL sessions on EL9 aarch64 (`--enable-debug --enable-cassert`, 2026-11-07).
- Passing a smoke test on Babelfish or OrioleDB with a stock binary only means the tested code path did not touch a shifted structure field or renumbered `NodeTag`; it does not certify binary compatibility on Babelfish or OrioleDB kernels.
- Cross-protocol extension usage—whether a MySQL or TDS client can query PostGIS geometries, `pgvector` / VectorChord indexes, Citus distributed tables or TimescaleDB hypertables through MySQL or T-SQL syntax—has **not been tested**.
