---
title: "ABI impact"
description: "Why carrying Babelfish's kernel patches gives Mimus its own ABI and extension build matrix, and why Babelfish is in Mimus 2."
weight: 30
icon: fa-solid fa-scale-balanced
---

Babelfish keeps its TDS wire handler and T-SQL parser in loadable extensions, but those extensions rely on deep modifications to the PostgreSQL kernel. As soon as a `postgres` binary carries Babelfish's kernel patches—whether or not `babelfishpg_tds` is preloaded—its binary interface (ABI) is no longer compatible with stock PostgreSQL.

For the full kernel-wide comparison across all forks, see [ABI compatibility](/docs/kernel/abi/).

## What Babelfish changes in the kernel {#changes}

Against upstream PostgreSQL 18.6 (`REL_18_6`, commit `724edf9b`), Babelfish 6.2 (`BABEL_6_2_STABLE__PG_18_6`, commit `6ba0d062`) modifies 263 code files and 5 build files in `src/` (+14,000/−721 lines), touching **93 header files** and adding 143 hooks.

On 2026-11-07 (EL9 aarch64, `--enable-debug --enable-cassert`), libabigail's `abidiff` compared the Babelfish 6.2 `postgres` binary against stock PostgreSQL 18.6 built with the same `configure` flags (see [Measurements with abidiff](/docs/kernel/abi/#abidiff)):

| Category | Babelfish 6.2 measurement | Examples and mechanism |
| --- | --- | --- |
| Public struct and enum layouts | **31 structs changed** | Adds fields to `FuncExpr` (+3), `SelectStmt` (+8), `CoalesceExpr`, `CreateStmt`, `InsertStmt`, `UpdateStmt`, `DeleteStmt`, `ViewStmt`, `ResTarget`, `ParseState`, `CachedPlanSource`, `TriggerDesc` and GUC structs; inserts `protocol_config` into the middle of `Port`, shifting 30 subsequent fields (`remote_host`, `user_name` and others) |
| Parse-tree `NodeTag` guard | **Changed (`479` → `480`)** | Inserts a new `NodeTag` before the end of the enum in `src/backend/nodes/gen_node_support.pl`, shifting `T_OidList` from `472` to `473` (see [The NodeTag guard](/docs/kernel/abi/#nodetag)) |
| Exported function signatures | **5 leaf changes** (`abidiff`); 10 parameter-count changes across headers/files | Adds a `Relation` parameter to `HeapTupleSatisfiesVisibility`, `HeapTupleSatisfiesUpdate`, `HeapTupleSatisfiesVacuum` and `HeapTupleSatisfiesVacuumHorizon` |
{.wide}

Why does this break precompiled extensions?

- **Smaller node allocations and shifted offsets**: an extension compiled against stock PostgreSQL 18 headers calls `makeNode(FuncExpr)` or reads `MyProcPort->user_name` using stock sizes and field offsets, reading or writing past the expected fields in a Babelfish backend (see [Kernel requirement vs implementation choice](/docs/kernel/abi/#need-vs-choice)).
- **Renumbered `NodeTag` constants**: any precompiled C or Rust (`pgrx`) extension that checks `IsA(node, OidList)` or inspects `NodeTag` values against stock enum numbers compares against `472` while the Babelfish kernel tags `T_OidList` as `473`.

## Effect on stock and rebuilt extensions {#extensions}

On 2026-11-07, 11 stock PGDG and Pigsty PostgreSQL 18 extension packages were installed into a Babelfish 6.2 instance, followed by source rebuilds for failing extensions (see [Extension matrix](/docs/kernel/extensions/#stock-matrix) and [Source rebuild results](/docs/kernel/extensions/#rebuild)):

| Extension | Stock PG 18 package on Babelfish 6.2 | Rebuilt from source against Babelfish 6.2 headers |
| --- | --- | --- |
| Citus 14.3 (C) | **Crashes** (`list->type == T_List` assertion / parse-node layout mismatch) | **Passes** after renaming 1 conflicting `static` function (`check_log_statement`, exported by Babelfish) |
| `pg_search` (ParadeDB, Rust/pgrx) | **Fails** (`PgList does not contain oids` from `T_OidList` `472` → `473`) | **Not verified** (source download blocked by sandbox policy; expected to pass once pgrx regenerates `NodeTag` bindings) |
| VectorChord (`vchord`, Rust/pgrx) | Passes smoke test | **Rebuilds cleanly** with pgrx `0.19.3` and passes tests |
| PostGIS 3.6, `pgvector` 0.8, TimescaleDB 2.31, `pg_cron`, `orafce`, `vchord_bm25`, `pg_graphql`, `pgs3` | Pass smoke test | Not rebuilt separately (no API signature conflict hit) |
{.wide}

Two conclusions follow from these tests:

1. **Passing a smoke test does not make a stock binary safe.** PostGIS or `pgvector` passed only because the smoke queries did not touch a shifted field in `Port`, `ParseState` or `SelectStmt` or a renumbered `NodeTag`. Every extension shipped for a Babelfish-based kernel must be compiled against that kernel's headers.
2. **Babelfish largely preserves source compatibility (Level B).** Unlike OrioleDB—which alters `TableAmRoutine` and `index_fetch_tuple` signatures so Citus, TimescaleDB and VectorChord fail to compile without source rewrites—extensions generally compile against Babelfish headers with zero or minimal source edits (see [Compatibility levels A and B](/docs/kernel/abi/#levels)).

## Release-cadence impact {#cadence}

Including Babelfish in the kernel also ties Mimus releases to Babelfish's upstream rebase schedule:

- **Minor releases**: after PostgreSQL 18.6 was released on 2026-08-11, Percona followed in **+1 day** (`2026-08-12`) and OrioleDB in **+22 days** (`2026-09-02`), while Babelfish's 18.6 rebase landed after **+48 days** (`2026-09-28`).
- **Major releases**: as of November 2026 (with PostgreSQL 19 at RC1), Babelfish has no PostgreSQL 19 branch (see [PostgreSQL 19 readiness](/docs/kernel/pg19/)).

## The two-step decision: Mimus 1 and Mimus 2 {#decision}

Because of the ABI break and release-cadence coupling, Mimus separates its roadmap into two steps (see [Roadmap](/docs/intro/roadmap/#babelfish-decision)):

1. **Mimus 1 (Level A binary compatible)**: carries only the 12-file protocol hook and Percona's storage patches (with add-only wrappers). It keeps `$last_nodetag_no = 479` and zero public struct layout changes, reuses stock PGDG and Pigsty PostgreSQL 18 extension packages unchanged, and ships PostgreSQL, MySQL, Redis, etcd and S3 on the same minor-release cadence as upstream PostgreSQL.
2. **Mimus 2 (adds SQL Server / Babelfish)**: merges Babelfish's kernel patches and `ProtocolExtensionConfig` into the kernel tree. Mimus 2 accepts its own ABI, builds its own extension package matrix across supported Linux distributions and architectures, and tracks Babelfish's release cadence.
