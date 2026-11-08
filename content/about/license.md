---
title: Licence and attribution
description: The licence of this site's text, the sources it adapts, and the licences and trademarks of the software it describes.
weight: 10
icon: fa-solid fa-scale-balanced
---

## This site {#site}

Text on this site is © 2026 PGSTY & Mimus contributors, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Code samples are provided under the same terms unless a
page says otherwise. The site is built with [OINK](https://oink.pgsty.com/), which keeps its own Apache-2.0
licence.

## Adapted documentation {#adapted}

Parts of the protocol sections adapt the companion documentation of the source projects. Each adapted page names
its source. Changes include reorganization, condensing, translation and corrections against the current
implementation.

| Section | Source | Copyright | Licence |
| --- | --- | --- | --- |
| [MySQL](/docs/mysql/) | OpenHalo 18 README, `aux_mysql` documentation (derived in part from openHalo documentation), and November 2026 port and review notes | PGSTY, Halo Tech Co., Ltd. and openHalo contributors | CC BY 4.0 / GPL-3.0 (source docs) |
| [SQL Server](/docs/mssql/) | Babelfish project website documentation (`babelfish-for-postgresql/babelfish_project_website` @ `f468c5ed`) | Babelfish for PostgreSQL contributors | Apache-2.0 (`LICENSE`) / BSD-3-Clause (`README.md#credits`) |
| [SQL Server](/docs/mssql/), [MongoDB](/docs/mongo/) | Pigsty documentation (`pigsty.io` / `pigsty.cc`, Babelfish, DocumentDB and FerretDB deployment guides) | Feng Ruohang (Vonng) / PGSTY | CC BY-NC 4.0 / Apache-2.0 (adapted by the copyright holder under CC BY 4.0) |
| [Redis](/docs/redis/) | pgredis companion documentation, itself adapted from the Wok documentation (including PRD v2, 2026-10-06, by Ron) | PGSTY and pgredis contributors | CC BY 4.0 |
| [etcd](/docs/etcd/) | pgetcd companion documentation, itself adapted from the Wok documentation | PGSTY and pgetcd contributors | CC BY 4.0 |
| [S3](/docs/s3/) | pgsilo companion documentation | PGSTY & SILO Contributors | CC BY 4.0 |
| [S3](/docs/s3/), general Silo material | Silo documentation, derived in part from the MinIO documentation | MinIO Documentation Team, © 2020–Present MinIO, Inc. | CC BY 4.0 |
| [S3 (`pgs3`)](/docs/s3/pgs3/) | `pgs3` repository documentation | PGSTY and pgs3 contributors | Apache-2.0 / CC BY 4.0 |
| [Introduction](/docs/intro/), [Kernel](/docs/kernel/), [Blog](/blog/) | Mimus scope, OpenHalo 18 port and unified-base research notes, November 2026 | PGSTY | CC BY 4.0 |
{.wide}

## Software {#software}

The documentation licence does not cover the software. Each component keeps its own licence and notices; see
[About](/about/#sources). A distribution that combines GPL-3.0, AGPL-3.0, TSL and BUSL-1.1 components needs a
compliance review first.

## Trademarks {#trademarks}

PostgreSQL is a trademark of the PostgreSQL Community Association of Canada. MySQL is a trademark of Oracle
Corporation. Microsoft and SQL Server are trademarks of Microsoft Corporation. MongoDB is a trademark of MongoDB,
Inc. Redis is a trademark of Redis Ltd. Kafka is a trademark of the Apache Software Foundation. etcd is a project
of the Cloud Native Computing Foundation. MinIO is a trademark of MinIO, Inc. Halo, HaloBase and openHalo are
trademarks of Halo Tech Co., Ltd. Mimus is not affiliated with or endorsed by any of them.
