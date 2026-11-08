---
title: "ABI compatibility"
description: "Which patches break binary compatibility with stock PostgreSQL, measured with abidiff, and the add-only rule."
weight: 30
icon: fa-solid fa-scale-balanced
---

A PostgreSQL extension is compiled against the headers of a specific server build. If a kernel patch changes structure sizes, shifts field offsets, alters exported function signatures or renumbers parse-tree node tags, precompiled PGDG and Pigsty extension packages can crash or misbehave when loaded into that server.

## Measurements with abidiff {#abidiff}

On 2026-11-07 (EL9 aarch64, `--enable-debug --enable-cassert`), stock PostgreSQL 18.6 and 18.4 were built with the same `configure` flags as each fork, and libabigail's `abidiff` compared the resulting `postgres` binaries for leaf changes in types and function signatures.

| Kernel variant | Struct layout changes | Function signature changes | `NodeTag` guard | Stock PG 18 extension packages |
| --- | --- | --- | --- | --- |
| Protocol hook | 1: `ClientSocket` appends `protocol_id` (postmaster-internal) | 0 | Unchanged (`479`) | All tested packages pass |
| Percona 18.4.2 (`pg_tde` patches) | 1: `SMgrRelationData` (removes internal `md` fields) | 2: `heap_create`, `mdcreate` add a parameter | Unchanged (`479`) | All pass (TimescaleDB missing symbol is an 18.4 vs 18.6 minor-version difference) |
| OrioleDB (`patches18` on 18.6) | 23 | 11 changed, 1 function removed | Unchanged (`479`) | `pgvector`, VectorChord, `pg_search`, Citus and TimescaleDB crash |
| Babelfish 6.2 (on 18.6) | 31, including `FuncExpr`, `SelectStmt`, `ParseState`, `Port`, GUC structs | 5 | Changed (`479` → `480`) | Citus crashes; `pg_search` fails |
| Merged research base (Percona 18.6.1 + OrioleDB + Babelfish) | 55 | 31 changed, 1 removed | Changed (`479` → `480`) | Crashes and build failures; see [Extension matrix](/docs/kernel/extensions/) |
{.wide}

## The NodeTag guard {#nodetag}

PostgreSQL pins the number of the last parse-tree node tag in `src/backend/nodes/gen_node_support.pl`:

```perl
my $last_nodetag_no = 479;
```

If a patch inserts a new `NodeTag` before the end of the enum, every subsequent tag shifts and the build stops unless `$last_nodetag_no` is bumped.

- The protocol hook, Percona and OrioleDB keep `$last_nodetag_no = 479`.
- Babelfish bumps `$last_nodetag_no` to `480`. Adding a node type shifts `T_OidList` from `472` to `473`. Any precompiled C or Rust extension that inspects node tags against the stock enum values breaks at runtime: Citus hits a `list->type == T_List` assertion failure, and `pg_search` fails with `PgList does not contain oids`.

## Kernel requirement vs implementation choice {#need-vs-choice}

Whether a feature must break the ABI depends on what it asks of the kernel. Diff sizes below compare non-test `src/` files against the matching upstream PostgreSQL release.

| Capability | Patch size (`src/`) | Struct changes | Signature changes | Underlying kernel need | Can it be zero-break? |
| --- | --- | --- | --- | --- | --- |
| MySQL (protocol hook) | 12 files, +357/−18 | 1 | 0 | A connection handoff point: listen on an extra port and delegate handshake, command loop, parser entry and output to an extension | Yes; already has zero impact on extensions |
| TDE (Percona patches) | 33 files, ~+650/−250 | 1 | 2 | Intercept data-file and WAL reads/writes; pass the old `RelFileLocator` when rewriting a relation | Yes; rough estimate of 1–2 person-days to restore old wrappers and struct layout |
| OrioleDB | 214 files, +5.6k/−1.5k | 23 | 11 + 1 removed | Replace TID row identifiers, add CSN/undo MVCC and index-organized tables | Possible only by adding a parallel `_ext` interface set (see [OrioleDB](/docs/kernel/orioledb/)) |
| Babelfish | 258 files, +12.9k/−0.7k | 31 | 5 | Alter SQL semantics across parse, analysis and execution nodes (`FuncExpr`, `SelectStmt`, `Port`) | Difficult without redesigning how T-SQL state attaches to nodes |
{.wide}

Even for the same capability, design choices change the ABI result:

- The Mimus protocol hook appends `int protocol_id` to `ClientSocket` (`libpq-be.h`), which exists only between `postmaster.c`, `launch_backend.c` and `backend_startup.c`. If literal zero struct change is required on non-Windows builds (without `EXEC_BACKEND`), the postmaster can store the protocol ID in a global variable before `fork()`.
- Babelfish's protocol interface inserts `protocol_config` into the middle of `Port`, shifting 30 subsequent fields (`remote_host`, `user_name` and others) that extensions read through `MyProcPort`.
- For future MySQL semantics in Mimus, the rule is to add global hook pointers, `ExtensibleNode` entries or sidecar tables keyed by node pointer rather than adding fields to existing parse nodes.

## Compatibility levels A and B {#levels}

The November 2026 ABI study defines two compatibility targets for kernel patches:

| Level | Meaning | Rule for kernel patches | Rough effort for OrioleDB (estimate, not a commitment) |
| --- | --- | --- | --- |
| **Level B: source compatible** | Extensions compile against the Mimus kernel without source changes | Never delete or change the signature of an existing function or callback; expose new parameters through `*_ext` functions and dispatch in the executor by table access method | 2–4 person-weeks (assuming familiarity with OrioleDB internals) |
| **Level A: binary compatible** | Stock PGDG and Pigsty extension packages load without recompilation | All of Level B, plus no layout changes to public structures: append fields only at the end of kernel-private structures, place new shared-memory fields (`PGPROC`, `ReplicationSlot`) in sidecar arrays, and register extended access-method callbacks in sidecar tables | 2–3 person-months, plus ongoing rebase maintenance if upstream OrioleDB does not merge the compatibility layer |
{.wide}

Mimus 1 requires **Level A**. It carries only the protocol hook (already Level A) and the Percona storage patches (which reach Level A after restoring `heap_create`, `mdcreate` and `SMgrRelationData`; see [Storage patches for pg_tde](/docs/kernel/storage-patches/#add-only)). Babelfish stays in Mimus 2, which accepts its own ABI and extension build matrix; OrioleDB stays a separate flavor.

## Enforcing the add-only rule {#enforcement}

To keep Mimus 1 at Level A across minor releases:

1. Run `abidiff` in CI on every kernel change against the matching stock PostgreSQL version. Public structures and exported functions must show zero leaf changes; any exception requires an explicit allowlist entry and justification.
2. Keep `$last_nodetag_no = 479` unchanged in `src/backend/nodes/gen_node_support.pl`.
3. Run the smoke test suite across the [Extension matrix](/docs/kernel/extensions/) before each release.

> [!NOTE] Boundaries of the ABI analysis
> - **Binary coexistence does not mean cross-feature interoperability.** Even on a Level A or Level B kernel, heap-oriented extensions do not automatically support OrioleDB tables, and accessing PostgreSQL extensions from MySQL or TDS clients has not been tested.
> - **Design vs prototype.** The Level A/B rewrites for the Percona and OrioleDB patches are design analyses derived from `abidiff` output and source inspection on 2026-11-07; they have not been implemented or tested as prototypes yet.
