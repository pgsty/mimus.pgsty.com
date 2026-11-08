---
title: Introduction
description: "What Mimus is, how protocols reach PostgreSQL, what is verified, and the roadmap."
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

**Mimus is one PostgreSQL kernel that speaks the languages of several databases and services, on the same data.**

"Language" has three layers, and each layer enters the system in a different way:

| Layer | Meaning | Examples | How it is added |
| --- | --- | --- | --- |
| Protocol | How a client connects | PostgreSQL, MySQL, TDS, Redis, etcd, S3 | session protocols: kernel protocol hook; service protocols: gateway |
| Dialect | What a client says once connected | PostgreSQL SQL, MySQL SQL, T-SQL, Oracle functions, GraphQL | extensions: grammar, functions, types, rewrites |
| Capability | What the data can do | GIS, vectors, full-text search, distribution, time series, encryption | extensions |

The kernel opens a door only for session protocols. Everything else is an extension or a gateway that reaches
PostgreSQL through ordinary SQL. [Architecture](/docs/intro/architecture/) explains the split.

Mimus is a working name. Today its parts ship as separate projects: OpenHalo 18 for MySQL, Babelfish for SQL
Server, pgredis, pgetcd and pgsilo for Redis, etcd and S3. These pages describe how they fit together and what is
still unverified.
