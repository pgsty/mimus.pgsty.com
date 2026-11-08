---
title: "Design"
description: "Why MySQL became an extension, how it runs on other kernels, and how OpenHalo 18 differs from 1.0."
weight: 100
icon: fa-solid fa-compass-drafting
---

OpenHalo 18 replaces openHalo 1.0's ~320-file PostgreSQL 14 kernel fork with a 12-file generic protocol hook and the `aux_mysql` extension on PostgreSQL 18.6.

- [From openHalo 1.0](/docs/mysql/design/from-openhalo-1/)
  What openHalo 1.0 changed in the PostgreSQL 14 kernel, why rebasing that fork onto PostgreSQL 18 was rejected, and how `aux_mysql` moves the dialect and semantics out of the core engine.
- [On other kernels](/docs/mysql/design/other-kernels/)
  How the protocol hook and `aux_mysql` were verified on IvorySQL 5.6, OrioleDB, Percona Server for PostgreSQL 18.4.2 and Babelfish 6.2, and how `ENGINE=` and `ENCRYPTION='Y'` map to table access methods.
- [Protocol hook](/docs/kernel/protocol-hook/)
  Kernel-level design of the 12-file protocol hook (`+357/−18` lines) shared in the Mimus kernel section.
{.cards}
