---
title: MongoDB
description: "MongoDB wire protocol through DocumentDB and a stateless gateway; planned."
weight: 50
icon: fa-solid fa-leaf
sidebar_root_for: self
menus:
  main:
    identifier: docs-mongo
    parent: docs
    weight: 50
    params:
      icon: fa-solid fa-leaf
cascade:
  theme_color: '#16683b'
  theme_color_dark: '#62c98f'
---

MongoDB drivers and tools connect to a stateless gateway on port 27017. The gateway translates the MongoDB wire
protocol into calls to the **DocumentDB** extensions, which store BSON documents in PostgreSQL tables and implement
MongoDB query operators as SQL functions. Mimus has not integrated this yet; the parts already run on stock
PostgreSQL.

| Item | Detail |
| --- | --- |
| Status | **Planned (P2).** Pigsty already ships a `mongo` configuration template: PostgreSQL 18, the `documentdb` extensions and a FerretDB application. |
| Port | 27017 |
| Gateway | FerretDB, or DocumentDB's own gateway; the choice is open |
| Extensions | `documentdb_core`, `documentdb` (and related DocumentDB extensions) |
| Kernel patch | none expected; not yet tested on the Mimus kernel |
| Licence | DocumentDB: MIT; FerretDB: Apache-2.0 |
{.fields}

## Questions before integration {#questions}

- Which gateway Mimus ships by default, and how it is deployed and monitored next to the other gateways.
- Whether the DocumentDB extensions load unchanged on the Mimus kernel (preload libraries, `pg_cron` dependency).
- How MongoDB users and roles map onto PostgreSQL roles in the [unified authentication](/docs/intro/auth/) design.
- Which MongoDB features stay out of scope. These come from the DocumentDB and FerretDB compatibility lists.

## Source and credit {#source}

DocumentDB is developed at [documentdb/documentdb](https://github.com/documentdb/documentdb) (originally opened at
[microsoft/documentdb](https://github.com/microsoft/documentdb)); FerretDB at
[FerretDB/FerretDB](https://github.com/FerretDB/FerretDB). Deployment and extension notes in this section are adapted
from the [Pigsty documentation](https://pigsty.io/docs/conf/mongo/) (© PGSTY, CC BY 4.0 / Apache-2.0). MongoDB is a
trademark of MongoDB, Inc.; Mimus is not affiliated with MongoDB, Inc. See
[Licence and attribution](/about/license/#adapted).
