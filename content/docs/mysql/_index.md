---
title: MySQL
description: "MySQL protocol and dialect from OpenHalo 18: aux_mysql on a protocol hook."
weight: 30
icon: fa-solid fa-fish
sidebar_root_for: self
menus:
  main:
    identifier: docs-mysql
    parent: docs
    weight: 30
    params:
      icon: fa-solid fa-fish
cascade:
  theme_color: '#00627a'
  theme_color_dark: '#57b8cf'
---

MySQL applications, drivers and the `mysql` CLI connect on port 3306; PostgreSQL clients connect on 5432; both
work on the same tables. The implementation is **OpenHalo 18**: PostgreSQL 18.6, a generic protocol hook, and the
`aux_mysql` extension that carries the MySQL protocol, dialect and semantics.

| Item | Detail |
| --- | --- |
| Status | **Development preview.** Source published as [pgsty/openhalo](https://github.com/pgsty/openhalo) tag `v18.6`. An adversarial review on 2026-11-07 found release blockers; fixes are in progress. |
| Port | 3306 (`mysql.port`) |
| Reported version | `5.7.32-log` (`mysql.halo_mysql_version`) |
| Kernel | PostgreSQL 18.6 + protocol hook (12 files, +357/−18); no catalog or parse-node change; stock PGDG extensions load |
| Extension | `aux_mysql`, preloaded and created automatically in `mysql.database` |
| Licence | hook: PostgreSQL License; `aux_mysql`: GPL-3.0, derived from openHalo. Builds that include it are GPL-3.0. |
{.fields}

## How MySQL maps onto PostgreSQL {#mapping}

- **Connections** are ordinary PostgreSQL backends: they count against `max_connections`, appear in
  `pg_stat_activity` and follow `pg_hba.conf`.
- **Databases**: a MySQL database is a schema inside `mysql.database` (default `postgres`). Keep PostgreSQL
  applications in other databases, because the extension adds global casts to that one.
- **Passwords**: `caching_sha2_password` is checked against the PostgreSQL SCRAM or MD5 verifier, so one password
  serves both protocols.
- **Storage options**: `ENGINE=` maps to a table access method of that name; `ENCRYPTION='Y'` maps to `tde_heap` when
  `pg_tde` is installed. `AUTO_INCREMENT` becomes an identity column.
- **Semantics**: string columns are case-insensitive by default, `/` returns DECIMAL, a failing statement inside a
  transaction rolls back only itself.

## Try it {#try}

```bash
mysql -h 127.0.0.1 -P 3306 -u postgres
```

```sql
create database app;  use app;
create table t (id int auto_increment primary key, name varchar(20));
insert into t(name) values ('Alice'), ('bob');
select * from t where name = 'ALICE';
```

The same rows are visible from PostgreSQL as `app.t` in database `postgres`.

## Known gaps {#gaps}

- `SHOW WARNINGS`, `SHOW ERRORS`, `SHOW STATUS`, `SHOW VARIABLES LIKE`; `information_schema` is partial, which
  affects GUI tools and ORMs.
- More than 64 writing statements in one transaction overflow the subtransaction cache while statement-level
  rollback is on.
- `bigint unsigned` stops at 2^63−1; no zero dates; no stored procedures, `KILL`, `COM_CHANGE_USER` or Unix socket.
- PostgreSQL MVCC differs from InnoDB locking reads for a concurrent delete and insert of the same key.

## Source and credit {#source}

OpenHalo 18 is maintained by PGSTY as a fork of [openHalo](https://www.openhalo.org/). The MySQL grammar and the
`aux_mysql` function library come from openHalo up to upstream commit `90fc8d7`. Halo, HaloBase and openHalo are
trademarks of Halo Tech Co., Ltd. See [Licence and attribution](/about/license/#adapted).
