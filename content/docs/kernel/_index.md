---
title: Kernel
description: "PostgreSQL 18 with a protocol hook and storage patches; ABI rules and extensions."
weight: 20
icon: fa-solid fa-microchip
menus:
  main:
    identifier: docs-kernel
    parent: docs
    weight: 20
    params:
      icon: fa-solid fa-microchip
---

The Mimus kernel follows one rule: **add, never change**. A patch may add hooks, add fields at the end of
kernel-private structures and add new functions. It may not reorder public structures, change existing function
signatures or renumber parse nodes. That rule keeps stock PGDG and Pigsty extension packages working.

## Composition {#composition}

| Part | Size | ABI effect | In Mimus 1 |
| --- | --- | --- | --- |
| Generic protocol hook | 12 files, +357/−18 | one field at the end of `ClientSocket` (postmaster-internal); no signature change; node numbers unchanged | yes |
| Percona storage patches for `pg_tde` | about 650 lines, 20 commits | one internal structure (`SMgrRelationData`), two signatures (`heap_create`, `mdcreate`); can be rewritten as add-only | yes |
| Babelfish kernel patches | 93 headers | 31 structure changes including `FuncExpr`, `ParseState`, `Port`; node numbers changed | Mimus 2 only |
| OrioleDB patches | — | 23 structure changes, 11 signature changes, 1 function removed | no; separate flavor |

Measured with libabigail `abidiff` against stock PostgreSQL 18.6 / 18.4 builds with identical configure options.

## Where each source lives {#sources}

- Protocol hook and `aux_mysql`: [github.com/pgsty/openhalo](https://github.com/pgsty/openhalo), tag `v18.6`.
- `pg_tde`: the Percona Server for PostgreSQL patch set and [percona/pg_tde](https://github.com/percona/pg_tde).
- Babelfish: [babelfish-for-postgresql](https://github.com/babelfish-for-postgresql).
- OrioleDB: [orioledb/orioledb](https://github.com/orioledb/orioledb).
