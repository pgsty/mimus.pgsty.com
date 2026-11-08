---
title: About
description: Who builds Mimus, where its parts come from, and what the name means.
type: docs
icon: fa-solid fa-circle-info
sidebar_root_for: self
sidebar_root_menu: false
menus:
  main:
    identifier: about
    weight: 30
cascade:
  type: docs
  footer_style: slim
---

Mimus is a PGSTY project. It brings together work that already exists as separate projects into one PostgreSQL
base, and documents how the pieces fit. PGSTY also maintains [Pigsty](https://pigsty.io/), the PostgreSQL
distribution that packages most of these components today.

## Source projects {#sources}

| Part | Project | Licence |
| --- | --- | --- |
| Protocol hook, MySQL | [pgsty/openhalo](https://github.com/pgsty/openhalo) (OpenHalo 18, a fork of openHalo) | PostgreSQL License (hook); GPL-3.0 (`aux_mysql`) |
| SQL Server | [Babelfish for PostgreSQL](https://github.com/babelfish-for-postgresql) | Apache-2.0, PostgreSQL License |
| Transparent encryption | [percona/pg_tde](https://github.com/percona/pg_tde) and Percona's kernel patches | MIT |
| MongoDB | [microsoft/documentdb](https://github.com/microsoft/documentdb), [FerretDB](https://github.com/FerretDB/FerretDB) | MIT, Apache-2.0 |
| Redis | pgredis (`pgredis` gateway, `pg_redis` extension) | Apache-2.0 |
| etcd | pgetcd (`pgetcd` gateway, `pg_etcd` extension) | Apache-2.0 |
| S3 | pgsilo, the PostgreSQL backend of [Silo](https://silo.pgsty.com/); [pgsty/pgs3](https://github.com/pgsty/pgs3) | AGPL-3.0-or-later; Apache-2.0 |

pgredis, pgetcd and pgsilo have no public repositories yet.

## The name {#name}

*Mimus* is the mockingbird genus. Its best-known member, *Mimus polyglottos*, the northern mockingbird, is named
for the many songs it imitates. Mimus is still a working name.
