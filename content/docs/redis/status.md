---
title: "Status"
description: "Current candidate, what has been verified on it, known issues and the remaining roadmap."
weight: 80
icon: fa-solid fa-flask-vial
---

## Current candidate {#candidate}

pgredis is at **Release candidate** status. The current candidate is `v0.1.0-rc1` (2026-11-08, commit `11411411d72ab45456904cc602cefbb13b68ff25`): product version `0.1.0`, extension schema `0.54`, ABI `3`, built for PostgreSQL 18.6 on Debian 13 (`amd64` and `arm64`). It is not tagged and not published.

## What has been verified {#verified}

- **On `v0.1.0-rc1` (`11411411d72a`, 2026-11-08):** Debian 13 `amd64` and `arm64` development packages build, and the G5 (`GET`/`SET`) and B1 (single-hot-key `INCR` and `LPUSH`) performance baselines are measured on 4 CPUs / 2 GiB RAM with `fdatasync` ~0.19 ms (`SET` 8,423/s, p50 5.215 ms and `GET` 29,833/s with `synchronous_commit=on`; `SET` 20,056/s and `GET` 32,787/s with `off`; single-key `LPUSH` 2,057/s with `on`, up from 64.6/s before schema `0.54`).
- **Release regression record:** At the `11411411d72a` candidate snapshot, the `v0.1.0-rc1` release regression table and known-issues sign-off (`RC1-REGRESSION-PENDING`, `KNOWN-ISSUES-PENDING`) were not yet recorded.
- **On earlier checkpoints (`715827aa0` on 2026-10-21, `e8cb31f5` on 2026-10-30):** Core SQL/RESP differential suites, seven-client smoke tests, the transactional outbox example (`46/46` checks × 4 profiles), `246,784` mixed-dataset PostgreSQL recovery assertions, and official Redis 7.2.4 external/server test matrices are recorded; see [Compatibility](/docs/redis/compatibility/#testing).

## Known issues {#known-issues}

- Write commands other than plain `GET`/`SET` serialize per database behind a database-level exclusive lock and WAL flush.
- With `synchronous_commit=on`, `SET` p50 is ~5.2 ms (above the original 2 ms target).
- Lua scripting and Functions are unsupported; default Celery and Sidekiq configurations do not start.
- `OBJECT IDLETIME`/`FREQ` heat tracking and exact List layout tracking are disabled by default in schema `0.54`.
- If a PostgreSQL role is disabled with `NOLOGIN` and re-enabled with a new password, an already-authenticated native session returns an unknown-outcome error when it next acquires a backend connection and must run `AUTH` again.

## Roadmap {#roadmap}

Work deferred until after `v0.1.0`:

- Per-key write concurrency (removing the per-database write lock after a full concurrency audit).
- Completion of delivery stages P5 and P6.
- `SET` p50 ≤ 2 ms with `synchronous_commit=on`.
- Full `MIGRATE` coverage, external ACL files, multi-gateway support, and EL / Ubuntu packages.
