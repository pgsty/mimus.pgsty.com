---
title: Introduction
description: What runs on PostgreSQL 19.0, which manual to use and what 19.0.1 has verified.
weight: 10
icon: fa-solid fa-compass
menus:
  main:
    identifier: docs-intro
    parent: docs
    weight: 10
    params:
      icon: fa-solid fa-compass
---

Mimus combines four sets of changes on PostgreSQL 19.0. An application using libpq, a PostgreSQL driver or `psql` connects to the native PostgreSQL server. You can use this entry point on its own, including to administer the extensions.

| You need to… | Start here |
| --- | --- |
| Run PostgreSQL SQL, manage roles or configure client authentication | [PostgreSQL 19 manual](https://www.postgresql.org/docs/19/) |
| Protect selected relations and recover them with their keys | [PG TDE](/docs/tde/) |
| Accept writes in the same database on two nodes | [pgEdge Spock](/docs/spock/) |
| Connect an application with a MySQL driver | [MySQL](/docs/mysql/) |
| Connect a SQL Server client using TDS and T-SQL | [SQL Server](/docs/mssql/) |

For a deployment decision, check the [tested configurations and outstanding release work](/docs/intro/status/). For a source build, identify the [base and matching extensions](/docs/patches/base/).

Choose one compatibility listener per instance. PostgreSQL remains available alongside either MySQL or TDS. [Deployment boundaries](/docs/intro/architecture/#connections)
