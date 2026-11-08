---
title: "Releases"
description: "The release candidate and the development checkpoints that led to it."
weight: 90
icon: fa-solid fa-tag
---

`pgredis` has no published public release yet. The first release candidate is `v0.1.0-rc1` (2026-11-08, commit `11411411d72ab45456904cc602cefbb13b68ff25`), which packages product version `0.1.0`, extension schema `0.54`, and C ABI `3` for PostgreSQL 18.6. Earlier version numbers (`0.1` through `0.54`) identify extension schema migrations and source checkpoints rather than public releases.

## Release candidate v0.1.0-rc1 {#v0-1-0-rc1}

- **Status:** Release candidate (not tagged and not publicly published at commit `11411411d72ab45456904cc602cefbb13b68ff25`, 2026-11-08)
- **Product / Schema / ABI:** `0.1.0` / extension `0.54` / ABI `3`
- **Target database:** PostgreSQL `18.6` (`18.6-1.pgdg13+1`) on Debian 13 (trixie)

### Candidate packages {#rc1-packages}

{.wide}
| File | Platform | Size (bytes) | SHA-256 |
| --- | --- | --- | --- |
| `pgredis-0.1.0-pg18.6-debian13-amd64.tar.gz` | Debian 13 `x86_64`, glibc 2.41 | `9,321,730` | `d72fdcb4f40d429e5b650d0671105c923db7ceb4425b50f68d45eea0d61e2ba8` |
| `pgredis-0.1.0-pg18.6-debian13-arm64.tar.gz` | Debian 13 `aarch64`, glibc 2.41 | `8,574,419` | `4dcc546ef4c0562eb0b69500c0bbb43f664c3b955259ccde92900ef52e269cd7` |

### Key changes in schema 0.54 {#rc1-changes}

- **Trigger-maintained list length cache (`redis._list_length`):** `LLEN`, `LPUSH`, `RPUSH`, and insertion-gap lookups read one cached length row per list key instead of running `SELECT count(*)` across `redis._list`. Statement triggers on `redis._list` maintain the cache across all write paths, and `pg_restore` rebuilds it automatically.
- **Fast index paths for `LINDEX` and `LINSERT`:** Non-negative `LINDEX` queries scan `(kid, pos)` forward, negative indices scan backward with `DESC` and a positive `OFFSET`, and `LINSERT` checks `EXISTS` before reading the neighbor position.
- **Diagnostic tracking GUCs disabled by default:** `pg_redis.object_heat_tracking` and `pg_redis.list_layout_tracking` now default to `off` so ordinary reads and list writes skip extra metadata updates unless `OBJECT FREQ`, `OBJECT IDLETIME`, or layout diagnostics are explicitly enabled.

### Performance baseline {#rc1-performance}

Measured on commit `11411411d72ab45456904cc602cefbb13b68ff25` (Linux `arm64`, Docker 4 CPUs / 2 GiB RAM, no swap, 60 s per command, `synchronous_commit=on` unless noted):

{.wide}
| Profile | Command | Throughput (ops/s) | p50 (ms) | p95 (ms) | p99 (ms) | Errors |
| --- | --- | --- | --- | --- | --- | --- |
| G5 (`1` client, pipeline `1`, `synchronous_commit=on`) | `SET` | `6,348.78` | `0.155` | `0.214` | `0.296` | `0` |
| G5 (`1` client, pipeline `1`, `synchronous_commit=on`) | `GET` | `8,997.96` | `0.107` | `0.146` | `0.211` | `0` |
| G5 (`1` client, pipeline `1`, `synchronous_commit=off`) | `SET` | `6,881.57` | `0.143` | `0.196` | `0.273` | `0` |
| G5 (`1` client, pipeline `1`, `synchronous_commit=off`) | `GET` | `8,935.75` | `0.108` | `0.147` | `0.211` | `0` |
| B1 (`50` clients, pipeline `16`, `synchronous_commit=on`) | `SET` | `20,443.47` | `35.127` | `59.244` | `78.119` | `0` |
| B1 (`50` clients, pipeline `16`, `synchronous_commit=on`) | `GET` | `141,284.72` | `4.817` | `11.010` | `15.991` | `0` |

### Regression and known issues {#rc1-known-issues}

At the `11411411d72ab45456904cc602cefbb13b68ff25` release-notes snapshot, the `v0.1.0-rc1` regression table is not yet recorded; see [Compatibility](/docs/redis/compatibility/) and [Status](/docs/redis/status/) for the dated test runs on earlier commits (`aade9dfa0` through `307381847`). Known gaps in `v0.1.0-rc1`:

- `XAUTOCLAIM` returns its next start ID in `0-0` format when the queue is drained, whereas Redis 7.2.4 returns `"0-0"` / `0-0` with subtle cursor differences in one reference assertion (`99/101` in `unit/type/stream-cgroups`).
- `XINFO GROUPS` reports `lag` from stream length rather than tracking deleted entries after `XDEL`.
- In the official `unit/tracking` suite (`54/58`), an earlier rejected `EVAL` call leaves a tracking client enabled across the subsequent count check.
- Lua scripting (`EVAL`, `FUNCTION`, `SCRIPT`), Cluster (`CLUSTER`), and Sentinel (`SENTINEL`) remain unimplemented and return explicit errors.

## Schema and checkpoint history {#history}

{.wide}
| Schema | Summary of changes |
| --- | --- |
| `0.1` | Initial `redis._keyspace` and `redis._string` tables; SQL `redis.command` entry point. |
| `0.2` – `0.6` | Added `redis._hash`, `redis._list` (sparse `bigint` positions), `redis._set`, `redis._zset`, and `redis._stream` / `redis._stream_group` / `redis._stream_pel`. |
| `0.7` – `0.11` | Added `redis._hll` (HyperLogLog), `redis._bitmap`, `redis._pubsub_session` / `redis._pubsub_event`, `redis._blocked` (blocking command queue), and `redis._watch` / `redis._transaction_session`. |
| `0.12` – `0.18` | Stream consumer group metadata refinements (`last_delivered_id`, `entries_read`, `stream_group_ready` trigger) and blocking wake triggers. |
| `0.19` – `0.26` | Added `redis._slowlog` and `redis._slowlog_config`, `redis._stats` command statistics, and `redis._debug_control` for deterministic test controls. |
| `0.27` – `0.33` | Added binary-safe `redis.command_bin`, capability marker functions (`redis._read`, `redis._write`, `redis._admin`), and C ABI `2`/`3` binary dispatch (`redis._dispatch`, `redis._dispatch_single`). |
| `0.34` – `0.39` | Added object metadata columns (`updated_at`, `idle_offset_seconds`, `lfu_counter`, `encoding_override`), postmaster epoch fencing on session tables, and strict privilege revocation on internal `redis._*` objects. |
| `0.40` | Added persistent Redis ACL tables (`redis._acl_user` with SHA-256 name digest and `redis._acl_log`) registered with `pg_extension_config_dump`. |
| `0.41` | Added opt-in ACL service role bindings (`redis._acl_service`) and lease-backed ACL sessions (`redis._acl_session`) cascaded to transactions, Pub/Sub, and blocking waits. |
| `0.42` | Added client-side caching state (`redis._tracking_client`, `_tracking_key`, `_tracking_prefix`, `_tracking_pending`) and blocking tracking routes. |
| `0.43` – `0.44` | Added `MONITOR` cursor table (`redis._monitor_client`) backed by the shared-memory ring, and persistent `tracking-table-max-keys` configuration (`redis._tracking_config`). |
| `0.45` – `0.47` | Added `latency-tracking-info-percentiles` in `redis._slowlog_config`, monotonic `position` ordering and `redis._acl_config` (`acllog-max-len`), and `client-output-buffer-limit` persistence (`redis._output_config`). |
| `0.48` – `0.49` | Added persistent `requirepass` (for the Redis `default` user) and `acl-pubsub-default` (`pubsub_allchannels`) columns to `redis._acl_config`. |
| `0.50` | Converted `redis._acl_service` primary key to portable `regrole` (`role_identity`) with pre-upgrade reconciliation checks for `pg_dump` / `pg_restore`. |
| `0.51` | Scoped the `stream_group_ready` trigger on `redis._keyspace` with `WHEN (OLD.kind='x')` so non-Stream updates and deletes skip PL/pgSQL trigger execution. |
| `0.52` | Added `reply_before` queue boundary column and partial index on `redis._blocked` to order tracking notifications around resumed blocking replies (`BLMOVE`). |
| `0.53` | Added `pause_cron` column to `redis._debug_control` for transactional `DEBUG PAUSE-CRON` maintenance control and bounded notification draining. |
| `0.54` | Added statement-trigger-maintained `redis._list_length` cache table for $O(1)$ `LLEN` and push replies (`v0.1.0-rc1`). |
