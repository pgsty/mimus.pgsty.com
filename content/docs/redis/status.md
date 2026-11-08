---
title: "Status"
description: "Current candidate, what has been verified on it, known issues and the remaining roadmap."
weight: 80
icon: fa-solid fa-flask-vial
---

## Current candidate {#candidate}

pgredis is at **Release candidate** status. The current candidate is `v0.1.0-rc1`: product version `0.1.0`, extension schema `0.54`, ABI `3`, for PostgreSQL 18.6 on Debian 13 (`amd64` and `arm64`).

- The packages were built on 2026-11-08 from commit `11411411d72ab45456904cc602cefbb13b68ff25`.
- The local tag `v0.1.0-rc1` points to commit `2f8ee8d6a`. Its product files are identical to `11411411d`; it adds only the release regression record. The `main` branch is at `2d313bc7c`.
- The tag exists only in a local repository. There is no remote repository, no published tag and no public download.

The current goal and the release list are in [MVP goal (v0.1.0)](/docs/redis/design/mvp-goal/).

## Release regression on v0.1.0-rc1 {#verified}

All results are from the packages built from `11411411d` and were recorded on 2026-11-08. Functional items ran in Debian 13 containers with PostgreSQL 18.6 (PGDG); G5 and B1 ran in a 4 CPU / 2 GiB container on an AMD Ryzen AI MAX+ 395 host with `fdatasync` about 0.19 ms.

| Item | Result |
| --- | --- |
| Gateway `make build` and `make test`; extension build | Pass |
| Integration tests without lab-container cases | 302 pass, 55 skip, 3 fail. The same 3 tests failed before this release |
| Seven-client smoke (native and Redis ACL × RESP2/RESP3; `ioredis` RESP2 only) | 338/338 checks pass |
| SQL/RESP core differential (Linux-built Redis 7.2.4 reference) | 5,187/5,187 in each of four RESP profiles; 5,151/5,151 in each of two SQL profiles |
| Transactional outbox example (native and Redis ACL × RESP2/RESP3) | 46/46 checks in each profile |
| New installation and upgrade from schema `0.52` to `0.54` | Pass on `amd64` and `arm64`; every key's `DUMP` and absolute expiry are unchanged after the upgrade |
| G5 (`SET`/`GET`, 50 clients, no pipeline) | `synchronous_commit=off`: `SET` 20,056 req/s, p50 1.527 ms; `GET` 32,787 req/s, p50 0.775 ms. `on`: `SET` 8,423 req/s, p50 5.215 ms; `GET` 29,833 req/s, p50 0.807 ms |
| B1 (one hot key) | `on`: `INCR` 2,469 req/s, `LPUSH` 2,057 req/s. `off`: `INCR` 6,207 req/s, `LPUSH` 4,902 req/s |
| Official Redis 7.2.4 subset (20 files, native RESP2, excluded tags for replication, Redis persistence, `DEBUG`, maxmemory, large memory and local process) | 1,090 pass, 6 fail, 4 files stop early, 79 excluded by tag |
{.wide}

The stability run, sanitizer builds and Go race checks are not part of the MVP release list. Results on earlier checkpoints are in [Compatibility](/docs/redis/compatibility/#testing).

## Known issues {#known-issues}

None of these issues blocks the release candidate.

- Write commands other than plain `GET`/`SET` take a database-level exclusive lock and keep it until commit, including the WAL flush. Writes to different keys wait in line; see [per-database serialization](/docs/redis/compatibility/#serialization).
- With `synchronous_commit=on`, the `SET` p50 is about 5.2 ms, above the original 2 ms target.
- Lua scripting and Functions are not supported. Default Celery and Sidekiq configurations do not operate.
- `OBJECT IDLETIME`/`FREQ` access tracking and exact List layout tracking are off by default; see [object metadata and List encoding](/docs/redis/compatibility/#object-metadata).
- After a role is disabled with `NOLOGIN` and enabled again with a new password, an authenticated native session returns an unknown-outcome error when it next needs a new backend connection. The client must run `AUTH` again.
- Official tests: a `PUBLISH` right after `UNSUBSCRIBE`/`PUNSUBSCRIBE` without arguments can still count the old subscriber (2 failures); `INFO` with several sections in one request differs from Redis (2 failures); `CLIENT LIST` and `CLIENT INFO` fields differ from Redis (2 failures). The `multi`, `pubsub` and `introspection` files stop at Lua cases, and `introspection-2` stops at `OBJECT IDLETIME`.

## Roadmap {#roadmap}

Work deferred until after `v0.1.0`, in priority order:

1. Per-key write concurrency: remove the per-database write lock after a full concurrency audit.
2. Delivery stages P5 and P6.
3. `SET` p50 ≤ 2 ms with `synchronous_commit=on`.
4. Default Celery and Sidekiq paths; encoding, `DEBUG` and `OBJECT` fidelity; the `MIGRATE` contract; external ACL files; multiple gateways; EL and Ubuntu packages.
