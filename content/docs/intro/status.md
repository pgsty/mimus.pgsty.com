---
title: Verification status
description: What has been tested on which build, what failed, and what has not been tested at all.
weight: 40
icon: fa-solid fa-flask-vial
---

Kernel results come from EL9 aarch64, debug + cassert builds, in November 2026. Each protocol section carries its
own detailed status: [MySQL](/docs/mysql/status/), [SQL Server](/docs/mssql/status/), [Redis](/docs/redis/status/),
[etcd](/docs/etcd/status/) and [S3](/docs/s3/status/). A result applies only to the build it names.

## Verified {#verified}

| Area | Result | Build |
| --- | --- | --- |
| [Protocol hook](/docs/kernel/protocol-hook/) | PostgreSQL regression 231/231 on 18.6. Ported to 19rc1 with one conflict: 239/239 | `pg18-*`, `pg19-*` patches |
| [Hook on other forks](/docs/mysql/design/other-kernels/) | MySQL suite passes on IvorySQL 5.6, OrioleDB, Percona 18.4.2 and Babelfish 6.2 kernels | research builds |
| [MySQL protocol](/docs/mysql/compatibility/) | `caching_sha2_password` over TLS and RSA, prepared statements and the binary protocol, `autocommit=0`, main semantic differences; Go, Java and Python drivers and sysbench run | OpenHalo 18 development tree |
| [TDS beside MySQL](/docs/mssql/status/#coexistence) | both ports in one instance, each suite passes. Keep them in separate databases; Babelfish's database needs its own `md5` HBA rule | research base |
| [Four kernel capabilities at once](/docs/kernel/unified-base/) | MySQL, TDS, OrioleDB and `pg_tde` preloaded in one instance; no new failures in any suite | research base |
| Native behaviour | with nothing loaded, 229 of the 231 upstream regression outputs are identical (2 differ in an error message and in `pg_stat_io` rows) | research base |
| [Stock extension packages](/docs/kernel/extensions/) | PostGIS, pgvector, Citus, TimescaleDB, `pg_cron`, VectorChord, `vchord_bm25`, `pg_search`, `pg_graphql`, `pgs3`, `orafce` load unchanged on PostgreSQL 18.6 with the protocol hook | PGDG / Pigsty PG 18 packages |

## Failed or blocked {#failed}

| Area | Result |
| --- | --- |
| [OpenHalo 18 release baseline](/docs/mysql/status/) | An adversarial review of tag `v18.6` (2026-11-07) rejected it as a stable baseline: a backend crash on `ALTER TABLE … AUTO_INCREMENT` for a partitioned table, AUTO_INCREMENT moving backwards, a sequence-lock deadlock, and a race between the extension auto-creation worker and restores. Fixes are in progress. |
| [Babelfish ABI](/docs/mssql/abi/) | Babelfish changes structure layouts and parse-node numbers (`T_OidList` 472 → 473). Stock Citus crashed and stock `pg_search` failed on a Babelfish kernel. |
| [OrioleDB ABI](/docs/kernel/orioledb/) | pgvector, VectorChord, `pg_search`, Citus and TimescaleDB crash with stock packages; VectorChord does not compile against the merged base. |
| [MySQL on PG 19](/docs/kernel/pg19/) | the `aux_mysql` extension has 47 compile errors against 19rc1. |

## Not verified {#unverified}

1. **Extension capabilities across protocols**: whether MySQL and TDS clients can read PostGIS geometry and pgvector
   vectors, use operators such as `<->` and `@@@` from MySQL or T-SQL syntax, or reach Citus distributed tables and
   TimescaleDB hypertables. This is the core promise of Mimus. It has not been tested.
2. **Full extension rebuild with Babelfish in the kernel**: only 5 C and 6 Rust or other extensions were sampled;
   only Citus and VectorChord were rebuilt.
3. **Babelfish's own test suites**: the JDBC suite (1,973 cases), .NET and Python TDS drivers have not run.
4. **Redis, etcd and S3 gateways on a Mimus kernel**: `pg_redis` and `pg_etcd` regressions on the patched kernel,
   end-to-end gateway tests, and the choice between pgsilo and `pgs3`.
5. **Unified authentication**: MySQL `caching_sha2_password`, TDS login (md5 HBA only), Redis ACL, etcd mTLS
   tenants and S3 SigV4 each have their own scheme. See [Authentication](/docs/intro/auth/).
6. **High availability**: behaviour of each protocol port during a Patroni switchover, HAProxy service definitions,
   read-only behaviour on replicas.
7. **Performance**: the cost of the protocol hook itself and each protocol's throughput against native PostgreSQL.
8. **Packaging matrix**: only EL9 aarch64 so far; 8 more distributions × 2 architectures remain.
9. **PostgreSQL 19**: only the kernel hook is ported; Babelfish and OrioleDB have no PG 19 branch.
10. **Licence compliance** for a merged distribution with GPL-3.0, AGPL-3.0, TSL and BUSL components.
