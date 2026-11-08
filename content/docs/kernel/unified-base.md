---
title: "Unified base research"
description: "The November 2026 study that merged Percona, OrioleDB, Babelfish and MySQL patches into one PG 18 kernel."
weight: 60
icon: fa-solid fa-layer-group
---

On 2026-11-07, a feasibility study tested whether one PostgreSQL 18.6 (`REL_18_6`, commit `724edf9b`) kernel binary could carry the patches for transparent data encryption (Percona `pg_tde`), an index-organized storage engine (OrioleDB), SQL Server compatibility (Babelfish 6.2), Oracle compatibility (IvorySQL 5.6) and MySQL compatibility (OpenHalo 18 / `aux_mysql`)—behaving as stock PostgreSQL when no extension is loaded, and enabling each capability on demand or simultaneously.

## Goal and conclusions {#goal}

The study answered three questions across the five forks:

1. **Which forks fit into a shared kernel + extension model?** Four of the five—`aux_mysql`, Percona `pg_tde`, OrioleDB and Babelfish 6.2—keep their core logic in loadable extensions and use kernel patches to expose hooks or registries. IvorySQL 5.6 is a kernel fork: it adds columns to `pg_attribute`, `pg_class` and `pg_proc`, adds three catalog tables (`pg_package`, `pg_package_body`, `pg_force_view`), alters `pg_control` and places 314 `compatible_mode` / `DB_ORACLE` branches across 67 kernel files (modifying 428 existing files). Turning IvorySQL into an extension would require a multi-person-year rewrite, so Mimus uses `orafce` for Oracle functions and keeps IvorySQL as a separate flavor.
2. **Does "nothing preloaded = stock PostgreSQL" hold?** For on-disk format, yes (when OrioleDB is not used). For SQL behavior, almost completely: 229 of the 231 unmodified upstream 18.6 regression tests match byte-for-byte on the merged kernel (2 differ in `publication.out` syntax message wording from Babelfish's `gram.y` and 8 extra `system background worker` rows in `pg_stat_io` from OrioleDB). For **binary compatibility (ABI)**, no: OrioleDB and Babelfish alter public structures and parse-node numbers, so stock PGDG and Pigsty packages must be rebuilt against the merged kernel (see [ABI compatibility](/docs/kernel/abi/)).
3. **Can the four extension-based capabilities run in one instance?** Yes. On the merged research tree, `orioledb`, `pg_tde`, `babelfishpg_tds` and `aux_mysql` compiled with zero warnings and passed their suites both one mode at a time and when all four were preloaded together in one instance listening on ports 5432, 1433 and 3306.

## Source revisions and method {#method}

Diffs below compare non-test `src/` files against upstream PostgreSQL 18.6 (`REL_18_6`, `724edf9b`, 2026-08-11):

| Component | Source revision | Non-test `src/` diff | New hooks | Struct changes | Signature changes¹ | Catalog / format changes | Gated lines² |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Protocol hook | `pg18-protocol-hooks.patch` (`c4b3cbe`) | 12 files (2 new), +357/−18 | 0 (registry) | 1 (`ClientSocket`, internal) | 0 | None | 88% |
| Percona (`pg_tde` 2.2.1) | `release-18.6.1` (`19c3033d`) | 32 code + 9 build (3 new), +689/−268 | 0 (registries) | 1 (`SMgrRelationData`) | 2 (`mdcreate`, `heap_create`) | None (WAL encrypted when on) | 76% |
| OrioleDB (`1.10.2` / `b4f9683`) | `patches18` (`cc8c1483`) | 202 code + 10 build (3 new), +5,901/−1,504 | 31 | 23 | 25 | 24-byte `xl_running_xacts` tail; new TOAST `vartag` | 60% |
| Babelfish 6.2 | `BABEL_6_2_STABLE__PG_18_6` (`6ba0d062`) | 263 code + 5 build (7 new), +14,000/−721 | 143 | 31 | 10 | None (2 kernel GUCs) | 78% |
| IvorySQL 5.6 | `IvorySQL_5.6` (`74c405c9`) | 526 code + 146 build (98 new), +122,216/−3,438 | 11 | 49 + catalog rows | 1+ | Alters `pg_attribute`, `pg_class`, `pg_proc`, `pg_control`; 3 catalog tables; 22 GUCs | 38% |
{.wide}

¹ Parameter-count changes across headers and `.c` definitions. ² Upper-bound share of added hunks guarded by a hook pointer or dialect switch.

The study ran five steps:
1. Static diff classification by subsystem and hunk kind (`struct`, signature, catalog, WAL, GUC, gating ratio).
2. Pairwise and sequential three-way merges (`git merge-tree --merge-base=REL_18_6`).
3. Construction of a merged tree combining Percona 18.6.1 + OrioleDB + Babelfish + a 2-file (+36/−5) Babelfish protocol delta for MySQL (`exp/unified-mysql`, 447 `src/` files changed).
4. Static scans for cross-fork signature mismatches and hook chaining across the four extensions (`ProcessUtility_hook`, `shmem_request_hook`, `shmem_startup_hook`, `object_access_hook`).
5. Compilation and runtime verification on EL9 aarch64 (GCC 11.5, `--enable-debug --enable-cassert`).

## Text, compile-time and runtime conflicts {#conflicts}

Enabling only one mode per instance reduces combination testing, but **eliminates zero kernel conflicts**: all kernel patches stay active in the binary.

### Text merge conflicts {#text-conflicts}

- **Protocol hook vs Percona and OrioleDB**: **0 conflicts** (changes in `postmaster.c`, `elog.c` and `postinit.c` merge cleanly).
- **Protocol hook vs Babelfish**: **11 conflicts in 6 files** because both define `src/include/postmaster/protocol_extension.h` and `ProtocolExtensionConfig`. On a merged tree carrying Babelfish, `aux_mysql` uses Babelfish's `ProtocolExtensionConfig` plus a 2-file (+36/−5) delta adding `fn_parse_query` and `PROTOCOL_EXTENSION_FALLTHROUGH`.
- **Percona + OrioleDB + Babelfish**: **23 conflict blocks in 22 files**: 10 adjacent additions, 7 expression merges (`heapam.c`, `heapam_handler.c`, `catalog/heap.c`, `tablecmds.c`, `trigger.c`, `spi.c`, `heapam.h`), 2 constant collisions (`PERFORM_DELETION_OF_RELATION` and `PERFORM_DELETION_SKIP_ENR` both took `0x0040` in `dependency.h`, resolved by moving Babelfish to `0x0080`; lock methods `255` and `3` in `lock.h`), 2 AIO callback blocks (`aio.h`, `aio_callback.c`), 1 `TransamVariablesData` tail merge (`transam.h`) and 1 `README.md`.
- **Adding IvorySQL onto the merged tree**: **71 conflicts in 45 code files**, led by `nodeModifyTable.c` (11), `functioncmds.c` (6), `namespace.c` (5) and `gen_node_support.pl` (3).

### Hidden compile-time and runtime conflicts {#runtime-conflicts}

Static checks, compilation and runtime tests uncovered 11 conflicts not flagged by `git merge` (fixes totaled +30/−10 lines in the kernel, +22/−11 in OrioleDB and +17/−10 in Babelfish's extensions):

| ID | Stage | Symptom | Root cause | Resolution |
| --- | --- | --- | --- | --- |
| **H1** | Static scan | Compile error at `trigger.c:6836` | OrioleDB changed `afterTriggerAddEvent()` from 3 to 5 parameters; Babelfish's compound-trigger call passed 3 | Pass `NULL, NULL` for rowid args |
| **C1** | Kernel build | 4 `-Wint-conversion` warnings in `trigger.c` (error on GCC ≥ 14) | OrioleDB changed trigger `tupleid` from `ItemPointer` to `Datum`; Babelfish's `ExecIRDeleteTriggersTSQL` / `ExecIRUpdateTriggersTSQL` passed `ItemPointer` | Use `Datum` in both functions (kernel +6/−6) |
| **C2** | Extension build | Babelfish `forjson.c` fails under `-Werror` | OrioleDB defined a generic `TABLE_SIZE` macro in `tableam.h`, colliding with `forjson.c` | Rename local macro in Babelfish (+3/−3) |
| **R1** | Runtime (`pg_tde` + OrioleDB) | OrioleDB `CREATE TABLE` fails when `pg_tde` is loaded | `pg_tde` disables legacy `RelationCreateStorage()`; OrioleDB called it in 3 places | Call `RelationCreateStoragePercona()` (OrioleDB +12) |
| **R2** | Runtime (OrioleDB + Babelfish) | T-SQL `CREATE TABLE` on `orioledb` fails with `unrecognized SI message ID: -7` | Babelfish's `SIMessageIsForTempTable()` rejects unknown invalidation IDs; OrioleDB added `-7` (PG 18 added `-6`) | Return `false` for `-6` and `-7` (kernel +11) |
| **R3** | Runtime (**OrioleDB alone**) | **Every OrioleDB `DROP TABLE` fails** (`missing entries in o_indices`), even without Babelfish loaded | Babelfish's patch in `RemoveRelations()` called `InvokeObjectDropHook` an extra time before deletion whenever `object_access_hook` was set; OrioleDB's hook deleted its index entries early | Add dedicated `pre_drop_relation_hook` for Babelfish (kernel +13/−4, Babelfish +14/−7) |
| **R4** | Runtime (OrioleDB + Babelfish) | T-SQL error cleanup hits `Assert("DoLocalLockExist(&locktag)")` | Babelfish skips locks on ephemeral `ENR` tables; OrioleDB's drop hook asserted a lock on every relation | Scope lock assertion to OrioleDB tables (OrioleDB +10/−11) |
| **R5** | Runtime (Babelfish + non-heap AM) | T-SQL `@table` variables and `#temp` tables fail (`OID 2601 in ENR`) when default AM is `tde_heap` or `orioledb` | Babelfish's in-memory `ENR` catalog only supports `heap` | **Unfixed.** Keep `default_table_access_method = heap` in Babelfish DBs |
| **R6** | Configuration | `CREATE EXTENSION pg_tde` in a Babelfish DB lands in `information_schema_tsql` | First schema on Babelfish's `search_path` | Specify `SCHEMA public` explicitly |
| **R7** | Runtime (`aux_mysql` + `pg_tde`) | MySQL `ALTER TABLE … ENCRYPTION='Y'` wrote plaintext `tde_heap` files | `aux_mysql` ran rewritten DDL with `PROCESS_UTILITY_SUBCOMMAND`, skipping `pg_tde`'s `ddl_command_start` event trigger | Use `PROCESS_UTILITY_QUERY`; verified encrypted on disk |
| **R8** | Configuration (TDS + MySQL) | TDS login fails on `scram-sha-256` HBA entries | Babelfish TDS login requires `md5` or `password` HBA rules | Add a database-specific `md5` rule for Babelfish |
{.wide}

## Coexistence matrix and boundaries {#matrix}

Tested on the merged research kernel on 2026-11-07 (EL9 aarch64, `--enable-debug --enable-cassert`):

| Combination | Same instance | Same DB | Same table | Verified behavior and boundaries |
| --- | --- | --- | --- | --- |
| Native PG (nothing preloaded) | ✅ | ✅ | ✅ | 233/233 merged regression, 123/123 isolation; 229/231 match unmodified upstream 18.6 output |
| `aux_mysql` × `pg_tde` | ✅ | ✅ | ✅ | `CREATE TABLE` and `ALTER TABLE … ENCRYPTION='Y'` (with R7 fix) write encrypted `tde_heap` files |
| `aux_mysql` × OrioleDB | ✅ | ✅ | ✅ | `ENGINE=OrioleDB` maps to `orioledb`; `_ci` keys, `ON DUPLICATE KEY UPDATE`, `AUTO_INCREMENT` and transactions pass. No XA or `ALTER TABLE … SET ACCESS METHOD` |
| `aux_mysql` × Babelfish | ✅ | Not advised | — | Ports 5432, 3306 and 1433 run together. Use separate DBs to isolate database-wide casts (47 vs 229) and Babelfish's `md5` HBA rule (R8) |
| `pg_tde` × OrioleDB | ✅ (R1) | ✅ | ❌ | One access method per table. Cross-engine joins work; `pg_tde.wal_encrypt = on` encrypts OrioleDB WAL and survives crash recovery, **but `orioledb_data/` files stay plaintext** |
| `pg_tde` × Babelfish | ✅ | ✅ | ✅ | Explicit `tde_heap` tables encrypt `CREATE TABLE`, `SELECT INTO` and `TRUNCATE`; default AM must stay `heap` (R5) |
| OrioleDB × Babelfish | ✅ (R2–R4) | ✅ | ✅ (explicit) | T-SQL tables on `orioledb` pass DDL and triggers; default AM must stay `heap` (R5) |
| All four preloaded | ✅ | Split DBs | Per above | PG regression, OrioleDB (42/52 vs 41/52 baseline), `pg_tde` (14/14), T-SQL suite and `aux_mysql` suite pass with zero new failures |
{.wide}

> [!IMPORTANT] Babelfish effect on native PostgreSQL roles
> Preloading `babelfishpg_tds` alters 2 upstream regression tests (`privileges`, `create_role`), and initializing Babelfish in any database alters 9 tests across the cluster because Babelfish restricts changes to its login roles. Do not share a Babelfish instance with unrelated native role-management workloads.

## Two candidate bases and rough effort {#conclusion}

All effort figures below are rough estimates for one engineer familiar with PostgreSQL internals from the 2026-11-07 study, not schedule commitments:

| Attribute | **Base-L (ABI-compatible → Mimus 1)** | **Base-F (All four patch sets; Mimus 2 drops OrioleDB)** |
| --- | --- | --- |
| Kernel patches | Stock PG 18.x + 12-file protocol hook + Percona storage patches (add-only wrappers) | Base-L + Babelfish patches (replacing the 12-file hook) + OrioleDB patches + 3 kernel fixups (+30/−10) |
| Capabilities | Native PG, MySQL (`aux_mysql`), `pg_tde`, plus service gateways (Redis, etcd, S3) | Base-L + SQL Server (Babelfish TDS/T-SQL) + OrioleDB |
| Stock PG 18 extension ABI | **Compatible (Level A)**: uses stock PGDG and Pigsty packages unchanged | **Incompatible**: requires rebuilding all extensions; OrioleDB breaks Citus, TimescaleDB and VectorChord builds |
| Initial integration (rough estimate) | ~1–1.5 person-months | ~3–4 person-months to beta with OrioleDB, or ~2–2.5 person-months for Mimus 2 (Babelfish without OrioleDB) |
| Minor-release maintenance (rough estimate) | ~1–2 person-days; can ship the same week as upstream PostgreSQL | ~3–5 person-days, delayed by the slowest fork (on 18.6: Percona +1d, OrioleDB +22d, IvorySQL +22d, Babelfish +48d) |
{.wide}

Mimus adopts **Base-L as Mimus 1**, places Babelfish in **Mimus 2**, and keeps **OrioleDB** and **IvorySQL** as separate flavors. See [Roadmap](/docs/intro/roadmap/).

## Limits of the study {#limits}

- **Platform and build mode**: All builds and tests ran on EL9 aarch64 (GCC 11.5, `--enable-debug --enable-cassert`) on 2026-11-07. Release builds and performance benchmarks were not run. Because PostgreSQL's `configure` omits `--enable-depend` by default, changing `ProtocolExtensionConfig` without a clean build caused a startup crash from stale object files.
- **Unrun suites**: Babelfish's 1,973-case JDBC suite and .NET/Python TDS drivers were not run (T-SQL was tested with a minimal Python TDS 7.4 client); `pg_tde` TAP tests requiring OpenBao / KMIP and OrioleDB logical decoding under WAL encryption were not run on the merged tree.
- **Cross-protocol extension queries**: Using PostGIS, `pgvector`, VectorChord, Citus or TimescaleDB from MySQL or TDS clients was not tested.
