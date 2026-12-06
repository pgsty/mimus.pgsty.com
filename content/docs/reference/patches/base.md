---
title: "Base · PostgreSQL 19.0"
description: "Identify the community base, the Mimus revision and the directory requirements recorded by patch 000."
weight: 10
aliases: ["/docs/patches/base/", "/docs/kernel/pg19/"]
---

## Version identity {#version}

19.0.1 means community PostgreSQL **19.0** (`REL_19_0`, `5c839a2a08b9`) plus **Mimus revision 1**. In `19.0.1-r4`, the final patch commit `7af97b6707f5` and the integration commit `0d8a551aa121` in `pgsty/mimus` have the same tree, `07fbb73680de`. The candidate was built from that tree. Some programs in this build, including `pg_dump --version`, report PostgreSQL 19.0. Keep the build revision and the extension builds with the backup inventory. [PostgreSQL 19 manual](https://www.postgresql.org/docs/19/)

## What 000 shares {#requirements}

Patch 000 adds common code to record features on first use and check requirements when the server starts. Later pairs supply the feature-specific checks. Read `SHOW mimus_required_features` on a running server. An unused cluster starts with an empty list. A cluster that installed an extension can still need its recovery support after application sessions disconnect. Preserve the recorded requirements and provision the matching recovery software.

No extension is needed for native PostgreSQL connections. Start here to [connect with psql](/docs/guides/instance-planning/#auth) or check the [tested platforms](/docs/reference/verification/).

## Match the extension sources {#components}

The r4 freeze records the nine kernel layers and the extension inputs in `patch/series.json` (format 8, patch repository commit `4089ead024de`). The kernel layers are `000`, `100`, `101`, `200`, `201`, `300`, `301`, `400` and `401`, in that order. The standard installation prefix is `/usr/mimus-19`. Build each extension with that installation’s `bin/pg_config` and headers. The SQL extension version alone cannot identify a local adaptation.

For a MySQL installation, the `mimus/` checkout already contains the integrated kernel. The sibling `pg_mysql/` checkout supplies the complete extension. [Build from the two source repositories](/docs/mysql/quickstart/#build)

| Component | Source to build | Resulting Git tree |
| --- | --- | --- |
| [pg_tde](/docs/tde/) | `pg_tde/` at `5424c937188c` plus `ext-pg-tde-` patches `000`, `002`, `007`, `008`, `009`, `010` in manifest order | `c62d1e2dceae` |
| [pgEdge (Spock)](/docs/spock/) | `spock/` at 5.0.15, frozen commit `e710faa6fe21126d898fa660e9b6dc8ed0da9438` | `8da352a31c41` |
| [pg_mysql](/docs/mysql/quickstart/) | `pg_mysql/` at `1e631f9802c5` | `53dd9be3e87b` |
| [Babelfish extensions](/docs/mssql/install/) | `babelfish/babelfish_extensions/` at `99c35f5ebb80` plus `ext-babelfish-` patches `001`, `004`, `010`, `011`, `012`, `013`, `014` | `891436a7f948` |

The single-node DocumentDB build starts from `documentdb-1.2-0.tar.gz` (SHA-256 `72069b5b0b48d571dd01b2e9ff587fc56e66762c7ecefecc76e9a7335e46dd6e`). The candidate applies `ext-documentdb-001-extension-config-dump.patch` so a logical archive includes the collection metadata. Its separate gateway is version 1.2.0. [Gateway and restore scope](/docs/concepts/architecture/#documentdb)

For pg_tde, prepare the indicated extension sources with `subprojects/libkmip` at `1bf36d7ecdb8`, then run `meson setup build -Dpg_config=/usr/mimus-19/bin/pg_config` and `meson install -C build` in the extension directory. For Spock, put the matching bin directory first in PATH and run `make PG_CONFIG=/usr/mimus-19/bin/pg_config` followed by `make PG_CONFIG=/usr/mimus-19/bin/pg_config install`. Run the install step with write access to the target prefix.
