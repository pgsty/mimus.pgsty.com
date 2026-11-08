---
title: "OrioleDB"
description: "Why the OrioleDB storage engine stays a separate flavor, and what an add-only rewrite would take."
weight: 50
icon: fa-solid fa-database
---

OrioleDB is a PostgreSQL storage engine that uses index-organized tables, row-level undo logs and commit-sequence-number (`CommitSeqNo`, CSN) MVCC instead of heap tables and block-based `ItemPointerData` (TIDs). Because those features reach deep into PostgreSQL's table access method (`TableAmRoutine`), index access method (`IndexAmRoutine`), shared-memory process array (`PGPROC`) and WAL records, OrioleDB's kernel patch breaks both binary and source compatibility with key PostgreSQL extensions. In Mimus, OrioleDB stays a separate kernel flavor (`oriole` in Pigsty) until upstream PostgreSQL absorbs the interfaces it needs.

## Why OrioleDB stays a separate flavor {#why-separate}

Against PostgreSQL 18.6 (`REL_18_6`, commit `724edf9b`), the OrioleDB kernel branch (`orioledb/postgres` branch `patches18`, commit `cc8c1483`, 129 commits touching `src/`) modifies 202 non-test code files (+5,391/−1,496 lines), adds 31 hook variables, alters 23 structure or enum layouts, and changes 11 exported function signatures in `abidiff` (with 1 removed function, and 25 parameter-count changes across headers and `.c` definitions).

1. **Stock extension packages crash**: OrioleDB keeps `$last_nodetag_no = 479`, so parse-tree node numbers do not shift, but it inserts fields into the middle of `IndexAmRoutine`, `TableAmRoutine`, `IndexScanDescData` and `PGPROC`. On EL9 aarch64 (`--enable-debug --enable-cassert`, 2026-11-07), stock PGDG and Pigsty PG 18 packages of `pgvector`, VectorChord, `vchord_bm25`, `pg_search`, Citus and TimescaleDB crash immediately (for index access methods, an `amoptions != NULL` assertion failure).
2. **Source rebuilds fail for TableAM and custom index scan extensions**: Rebuilding against OrioleDB's headers fixes `pgvector`, but Citus 14.3 (columnar), TimescaleDB 2.31 (compression) and VectorChord (`vchord`) fail to compile without source changes because OrioleDB removes `tuple_insert_speculative`, alters `table_tuple_delete` and changes `index_fetch_tuple` from `ItemPointer` to `Datum tupleid` plus `is_rowid`. See [Extension matrix](/docs/kernel/extensions/).
3. **Unconditional behavior and WAL changes**: About 40% of OrioleDB's added lines run unconditionally even when the `orioledb` extension is not preloaded: the checkpointer is allowed to hold locks, the startup recovery process is not canceled on deadlock, a new `system background worker` entry in `BackendType` adds 8 rows to `pg_stat_io` in upstream regression `stats.out`, and `xl_running_xacts` appends a 24-byte extension to `RUNNING_XACTS` WAL records (making physical replication and stock `pg_waldump` incompatible with stock PostgreSQL).

## The 23 structure changes in three classes {#three-classes}

The November 2026 ABI study (`abidiff` against stock PostgreSQL 18.6 on EL9 aarch64) grouped OrioleDB's 23 structure and enum changes by how an add-only rewrite would have to handle them:

| Class | Affected structures | Why it breaks the ABI | Add-only rewrite approach | Difficulty |
| --- | --- | --- | --- | --- |
| **Class I: Kernel-allocated, read-only to extensions** | `IndexScanDescData` (2 fields inserted in the middle), `TransamVariablesData`, `SnapBuild` family, `PgStat_*` (shifted by `BackendType`), `BackendType` enum | Inserting fields or enum values in the middle shifts the offsets of later fields that extensions read | Move all new struct fields and enum constants to the end | Low |
| **Class II: Shared-memory arrays** | `PGPROC` (`lastCommittedCSN` inserted in the middle), `ReplicationSlot` | Extensions index into shared-memory arrays using compile-time `sizeof(PGPROC)` (such as `GetPGProcByNumber()`); even appending a field at the end shifts every array element | Allocate a separate shared-memory sidecar array indexed by `procno` or slot number | Medium |
| **Class III: Allocated or populated by extensions, plus altered signatures** | `IndexAmRoutine` (5 callbacks inserted in the middle), `TableAmRoutine` (6 callbacks inserted in the middle, 1 removed, multiple callback signatures changed), `ArchiveModuleCallbacks`, `RangeTblEntry.reftype`, `ResultRelInfo`, and 11 altered function signatures | Extensions allocate `IndexAmRoutine` via `makeNode(IndexAmRoutine)` at the stock size, so the kernel reads past the end; altered callback and function signatures break source compilation | Leave original structures and functions untouched. Register `IndexAmRoutineExt` and `TableAmRoutineExt` in a sidecar routing table during `_PG_init()`; add `*_ext` functions; look up `reftype` from the relation's access method on demand; dispatch in the executor by table access method | High (main effort) |
{.wide}

Two non-ABI items would also need cleanup: moving the 24-byte `xl_running_xacts` extension into OrioleDB's own custom WAL resource manager (`RegisterCustomRmgr()`, supported since PostgreSQL 15) and placing unconditional checkpointer and recovery changes behind hooks or GUCs.

## Rough effort for an add-only rewrite {#effort}

All effort figures below are rough estimates from the 2026-11-07 ABI analysis, assuming an engineer already familiar with OrioleDB internals; they are not schedule commitments, and no prototype has been built.

- **Level B (source compatibility)**: Restore only the Class III function and callback signatures and add `*_ext` variants so that Citus, TimescaleDB and VectorChord compile against the kernel without source modifications. Layout changes in Classes I and II can stay because all extensions are rebuilt. **Rough estimate: 2–4 person-weeks.**
- **Level A (binary compatibility)**: Implement all three classes so stock PGDG and Pigsty PG 18 packages load unchanged. **Rough estimate: 2–3 person-months.**
- **Upstream maintenance risk**: OrioleDB's kernel patch is designed for eventual inclusion in an upstream PostgreSQL major release, where ABI changes are allowed, so upstream OrioleDB has no incentive to preserve PostgreSQL 18 binary layouts. Unless upstream OrioleDB accepts a Level B/A compatibility layer, carrying a rewritten OrioleDB patch in Mimus would create a permanent fork that must be re-ported on every OrioleDB release.

## What was verified on OrioleDB {#verified}

All runtime checks below ran on 2026-11-07 on EL9 aarch64 (`--enable-debug --enable-cassert`):

- **Protocol hook on an OrioleDB kernel**: The 12-file Mimus [protocol hook](/docs/kernel/protocol-hook/) applies to OrioleDB (`patches18_4` on PostgreSQL 18.6) with 0 conflicts. Upstream PostgreSQL regression passes 231/231; OrioleDB 1.10.2 `regresscheck` has 11/52 failures, matching the unpatched OrioleDB baseline line for line; the OpenHalo `aux_mysql` test suite passes.
- **`ENGINE=OrioleDB` from MySQL**: In `aux_mysql`, `CREATE TABLE … ENGINE=OrioleDB` maps to `USING orioledb`. Case-insensitive collations (`_ci`), unique keys, `ON DUPLICATE KEY UPDATE`, `AUTO_INCREMENT`, `ON UPDATE CURRENT_TIMESTAMP` and transactions pass. OrioleDB does not support two-phase commit (so MySQL XA is unavailable), does not support `ALTER TABLE … SET ACCESS METHOD orioledb` (the engine must be set at `CREATE TABLE`), downgrades `SERIALIZABLE` isolation, and requires the database default locale provider to be `C`, `POSIX` or `ICU` (`initdb --locale-provider=icu`).
- **Coexistence with `pg_tde` on the merged research base**:
  - A single table uses either `orioledb` or `tde_heap`, never both.
  - After updating three storage-creation calls in OrioleDB to use `RelationCreateStoragePercona()` (conflict R1 in [Unified base research](/docs/kernel/unified-base/#conflicts)), `orioledb` and `pg_tde` run in the same instance and database, and a single SQL query can join `orioledb`, `tde_heap` and `heap` tables.
  - Enabling `pg_tde.wal_encrypt = on` encrypts OrioleDB's WAL records in `pg_wal/` (verified by scanning `pg_wal/` for plaintext markers and recovering 6,000 rows per table after an immediate stop).
  - However, OrioleDB bypasses PostgreSQL's `smgr` layer and writes its own table, undo and checkpoint files directly via `o_buffers` / `FileWrite`. As confirmed by disk scans in the study, **files under `orioledb_data/` remain plaintext** even when `pg_tde` is enabled. Encrypting OrioleDB data files would require a new page/file encryption API shared between storage engines and `pg_tde`.
