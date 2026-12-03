---
title: "Base · PostgreSQL 19.0"
description: "Identify the community base, the Mimus revision and the directory requirements recorded by patch 000."
weight: 10
aliases: ["/docs/kernel/pg19/"]
---

## Version identity {#version}

19.0.1 means community PostgreSQL **19.0** (`REL_19_0`, `5c839a2a08b9`) plus **Mimus revision 1**. The frozen nine-patch baseline was merged at `d590878c5b66`, tree `e94b1957f077`. Earlier manual examples used merge `5c4c7d41e0d4`, tree `98c4dca860f0`. Some programs in this build, including `pg_dump --version`, report PostgreSQL 19.0. Keep the build revision and the extension builds with the backup inventory. [PostgreSQL 19 manual](https://www.postgresql.org/docs/19/)

## What 000 shares {#requirements}

Patch 000 adds common code to record features on first use and check requirements when the server starts. Later pairs supply the feature-specific checks. Read `SHOW mimus_required_features` on a running server. An unused cluster starts with an empty list. A cluster that installed an extension can still need its recovery support after application sessions disconnect. Preserve the recorded requirements and provision the matching recovery software.

No extension is needed for native PostgreSQL connections. Start here to [connect with psql](/docs/intro/auth/) or check the [tested platforms](/docs/intro/status/).

## Match the extension sources {#components}

Use `patch/current/series.json` in the 19.0.1 source workspace to identify the kernel and extension trees for the nine-patch baseline. The standard installation prefix is `/usr/mimus-19`. Build each extension with that installation's `bin/pg_config` and headers. The SQL extension version alone cannot identify a local adaptation.

The table lists the frozen baseline. For a current build, `patch/current/increments/series.json` supplies the subsequent steps and the resulting tree for each component. [Build pg_mysql from both manifests](/docs/mysql/quickstart/#build) · [Candidate patches and build identity](/docs/patches/mssql/#tde-increments)

| Component | Source to build | Resulting Git tree |
| --- | --- | --- |
| [pg_tde](/docs/tde/) | `5424c937188c` plus `extensions/pg_tde-spock.diff` from the series directory | `815a286d0cab` |
| [Spock](/docs/spock/) | v5.0.15, `e710faa6fe21` | `8da352a31c41` |
| [pg_mysql](/docs/mysql/quickstart/) | `8ec69332d1bd` plus `extensions/pg_mysql-local.diff` | `020ab9cac5f3` |
| [Babelfish extensions](/docs/mssql/install/) | `99c35f5ebb80` | `7ae1f519a130` |

For pg_tde, prepare the indicated extension sources, then run `meson setup build -Dpg_config=/usr/mimus-19/bin/pg_config` and `meson install -C build` in the extension directory. For Spock, put the matching bin directory first in PATH and run `make PG_CONFIG=/usr/mimus-19/bin/pg_config` followed by `make PG_CONFIG=/usr/mimus-19/bin/pg_config install`. Run the install step with write access to the target prefix.
