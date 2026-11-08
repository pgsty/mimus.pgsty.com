---
title: "MVP goal (v0.1.0)"
description: "The current pgredis goal: completion condition, scope, release list and deferred work for v0.1.0."
weight: 50
date: 2026-11-08
icon: fa-solid fa-flag-checkered
---

## Decision {#decision}

On 2026-11-08 the user approved an MVP release candidate (`v0.1.0-rcN`) as the current pgredis goal. It replaces the earlier completion condition, which required all delivery stages P0–P6 and the PRD goals G1–G6 together. Those stages stay as the roadmap after the MVP. The first candidate under this goal is `v0.1.0-rc1`: local tag on commit `2f8ee8d6a`, packages built from `11411411d`.

The same rules apply to pgredis, pgetcd and pgsilo.

## Rules {#rules}

- **Completion condition:** the goal is complete when a release candidate exists. Then work stops and the user decides the next step. No stage starts automatically.
- **Scope freeze:** only the listed work items and fixes for problems that block the MVP. No new functions, test layers, evidence formats or infrastructure.
- **Proportionate verification:** run only functional and smoke tests that complete in a few minutes; the full release list completes in one or two hours. Long stability or endurance runs, full instrumentation matrices, repeated benchmark rounds, conformance tests that need a large rebuilt environment, and diagnostic batches for rare intermittent problems are not run and are not post-MVP gates. The user asks for them separately if they become necessary.
- **One verification line:** each list item is recorded as pass, fail or not applicable, with the command and the raw output location. A failure is fixed, or listed as a known issue marked blocking or not; the user decides. Dual independent review, full re-validation after each source change, retirement evidence and tests of the test infrastructure are cancelled.
- **Unchanged invariants:** no hidden failures, no runtime branches for test names, no silent exemptions; synchronous commit by default; no replay of a commit with an unknown outcome; permission boundaries.
- **Numbers:** the MVP publishes measured baselines with their environment and promises no SLA.

## Scope of v0.1.0 {#scope}

| Level | Contents |
| --- | --- |
| Supported | String; keyspace, TTL, `SCAN`, `SELECT`; Hash; Set; ZSet; List including blocking pops; `MULTI`/`EXEC`/`WATCH`; Pub/Sub including sharded; subsets of `INFO`, `CONFIG`, `CLIENT`; SQL interface `redis.command` and `redis.command_bin` in the caller's transaction; native authentication with PostgreSQL roles; TLS required on non-loopback listeners |
| Beta | Streams and consumer groups; Bitmap, HyperLogLog, Geo; `DUMP`/`RESTORE`; client tracking; `MONITOR`; Redis ACL mode |
| Not supported | Lua and Functions (so default Celery and Sidekiq configurations do not operate); Cluster, Sentinel, Redis replication; AOF, RDB, `SAVE`, `BGSAVE`, `DEBUG RELOAD`; maxmemory eviction; modules; multiple gateways; Redis 7.4+ commands; exactly-once semantics |
{.wide}

Deployment: PostgreSQL 18 with `pg_redis` in `shared_preload_libraries`, one gateway process, Debian 13 `amd64` and `arm64` packages.

## Work items {#work-items}

1. **No disk writes on the read path:** `OBJECT` access tracking becomes a setting that is off by default, so a plain `GET` writes no WAL.
2. **List append without a full layout rewrite:** push cost does not grow with the list length; `OBJECT ENCODING` for a List becomes an estimate.
3. **One public version:** gateway, packages and documentation report `0.1.0`; the schema version stays visible through the gateway.
4. **Packages and documentation:** Debian 13 packages, quick start, supported/unsupported list, release notes, local tag `v0.1.0-rc1`.

A twelve-hour stability run was first listed as a work item. The user removed it on 2026-11-08; the partial run counts neither as a pass nor as a failure.

## Release list {#release-list}

| Item | Requirement |
| --- | --- |
| Build and unit tests | Gateway `make build`, `make test`; extension build; integration tests without lab-container cases |
| Clients and semantics | Seven-client smoke; SQL/RESP core differential; outbox example |
| Installation | New installation; upgrade from `0.52` to the current schema |
| G5 | Once. With `synchronous_commit=off`, `GET` ≥ 10,000 req/s, `SET` ≥ 5,000 req/s, p50 ≤ 2 ms; with `on`, record only |
| B1 | Hot-key benchmark, once |
| Official tests | Redis 7.2.4 files for the supported scope, once, native RESP2; failures become known issues |
{.wide}

Results for `v0.1.0-rc1` are on the [Status](/docs/redis/status/#verified) page.

## Deferred {#deferred}

1. Per-key write concurrency: remove the per-database serialization of write commands other than `GET`/`SET` ([details](/docs/redis/compatibility/#serialization)). A full concurrency audit comes first.
2. Delivery stages P5 and P6.
3. `SET` p50 ≤ 2 ms with `synchronous_commit=on`.
4. Default Celery and Sidekiq paths; encoding, `DEBUG` and `OBJECT` fidelity; the `MIGRATE` contract; external ACL files; multiple gateways.
5. EL and Ubuntu packages.

Earlier scope decisions stay in effect, for example [persistence and replication scope](/docs/redis/design/persistence-scope/).
