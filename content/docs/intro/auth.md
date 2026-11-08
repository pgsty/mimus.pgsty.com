---
title: Authentication and roles
description: How each protocol authenticates today, and the open questions for mapping them onto PostgreSQL roles.
weight: 35
icon: fa-solid fa-key
---

> [!WARNING] Open design question
> Mimus has no unified authentication design yet. This page records how each source project authenticates today
> and what a design has to decide. None of it has been tested together.

## What each protocol does today {#today}

| Protocol | Credential | Checked against | Notes |
| --- | --- | --- | --- |
| PostgreSQL | SCRAM-SHA-256, MD5, certificates | `pg_hba.conf`, `pg_authid` | native |
| MySQL | `caching_sha2_password` over TLS or RSA; `mysql_clear_password` on request | the PostgreSQL SCRAM or MD5 verifier and `pg_hba.conf` | one password serves both protocols |
| SQL Server (TDS) | SQL Server login | PostgreSQL roles created by Babelfish | needs an `md5` HBA rule; `scram-sha-256` rules are rejected |
| Redis | `AUTH` / `HELLO AUTH` | PostgreSQL LOGIN roles and passwords (default `native` mode) | command access through `redis._read()`, `_write()`, `_admin()`; Redis ACL mode is Beta |
| etcd | client certificate (mTLS) | exact URI SAN, usually `spiffe://pgetcd/tenant/<t>` | one gateway process, database and role per tenant; no etcd Auth RPCs |
| S3 | SigV4 access keys, STS | S3 IAM stored in PostgreSQL | optional `iam_and_pg` mode also requires the bound PostgreSQL role's privileges |

## Questions a design must answer {#questions}

- **One identity or several**: whether every protocol user is a PostgreSQL role, and how etcd tenants and S3 access
  keys relate to roles.
- **Where policy lives**: `pg_hba.conf` covers the session protocols. Gateways check credentials themselves; a design
  must say which rules they share.
- **Password formats**: TDS needs MD5 while the rest of PostgreSQL prefers SCRAM. Mixing both on one cluster has
  security costs.
- **Revocation**: how a revoked role or rotated password reaches open gateway sessions, which today notice it at the
  next check.
- **Audit**: how a request is attributed to a person when it arrives through a gateway's pooled connection.
