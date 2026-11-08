---
title: "Reference"
description: "Parameters, authentication plugins and dialect mappings of the aux_mysql extension."
weight: 40
icon: fa-solid fa-book-bookmark
---

The `aux_mysql` extension is configured through `mysql.*` GUC parameters in `postgresql.conf` and reuses PostgreSQL's authentication verifiers and TLS stack on port 3306.

- [Parameters](/docs/mysql/reference/parameters/)
  Every `mysql.*` GUC setting with its default value, reload or restart context, and behavior across `v18.6` and local post-review commits.
- [Authentication](/docs/mysql/reference/authentication/)
  How `caching_sha2_password` (fast-auth cache, TLS, RSA-OAEP) and `mysql_clear_password` verify against PostgreSQL's `pg_authid` credentials and `pg_hba.conf`.
{.cards}

## Extension schemas {#schemas}

When `aux_mysql` is created in `mysql.database` (default `postgres`), it installs three internal schemas alongside user schemas:

| Schema | Purpose |
| --- | --- |
| `mysql` | Core functions (~1,800), operators (~500), domains (`tinyint`, `mediumint`, `* unsigned`, `binary`, `varbinary`, `year`), collations (`case_insensitive`, `case_sensitive`), and helper routines (`mysql.setval`, `mysql.getenv`). Included at the end of `search_path` for MySQL sessions. |
| `mys_infor_schema` | Compatibility views backing MySQL `information_schema` queries (`TABLES`, `COLUMNS`, `STATISTICS`, `SCHEMATA`, `CHARACTER_SETS`, `COLLATIONS`). |
| `mys_sys` | Target schema for queries against MySQL's `sys` database (mapped by the parser so `aux_mysql` does not collide with the `sys` schema used by Babelfish or IvorySQL). |
{.fields}
