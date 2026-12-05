---
title: "Releases"
description: "The release candidate and the development checkpoints that led to it."
weight: 90
icon: fa-solid fa-tag
---

`pgredis` has no published release. The first release candidate is `v0.1.0-rc1`: product version `0.1.0`, extension schema `0.54`, ABI `3`, for PostgreSQL 18.6. Earlier version numbers (`0.1` to `0.53`) identify extension schema migrations and source checkpoints, not releases.

## Release candidate v0.1.0-rc1 {#v0-1-0-rc1}

- **Status:** Release candidate. The local tag `v0.1.0-rc1` points to commit `2f8ee8d6a` (2026-11-08). It is not pushed and not published.
- **Package source:** commit `11411411d72ab45456904cc602cefbb13b68ff25`. The tagged commit has the same product files and adds the release regression record.
- **Product / schema / ABI:** `0.1.0` / `0.54` / `3`
- **Target database:** PostgreSQL 18.6 from PGDG on Debian 13 (trixie)

### Candidate packages {#rc1-packages}

The archives exist only as local build output. There is no download location.

{.wide}
| File | Platform | Size (bytes) | SHA-256 |
| --- | --- | --- | --- |
| `pgredis-0.1.0-pg18.6-debian13-amd64.tar.gz` | Debian 13 `x86_64` | `9,321,730` | `d72fdcb4f40d429e5b650d0671105c923db7ceb4425b50f68d45eea0d61e2ba8` |
| `pgredis-0.1.0-pg18.6-debian13-arm64.tar.gz` | Debian 13 `aarch64` | `8,574,419` | `4dcc546ef4c0562eb0b69500c0bbb43f664c3b955259ccde92900ef52e269cd7` |
{.wide .expand}

### Key changes in schema 0.54 {#rc1-changes}

- **List length cache (`redis._list_length`):** `LLEN`, the `LPUSH`/`RPUSH` replies and insertion-gap lookups read one cached length per list instead of counting every element. Statement triggers on `redis._list` maintain the cache from the rows actually inserted and deleted. The upgrade fills the cache for existing lists. The cache is not dumped: restoring the `redis._list` rows rebuilds it through the triggers, and a missing cache row falls back to counting.
- **Fidelity tracking off by default:** `pg_redis.object_heat_tracking` and `pg_redis.list_layout_tracking` default to `off`. A plain `GET` writes no WAL, and List writes do not rewrite the full listpack/quicklist layout. See [object metadata and List encoding](/docs/redis/compatibility/#object-metadata).
- **One product version:** the gateway log, `HELLO`, `pgredis -version` and INFO `pgredis_version` report `0.1.0`. INFO adds `pgredis_schema_version`.

### Performance baseline {#rc1-performance}

Measured on 2026-11-08 with the `amd64` package built from `11411411d`: a container with 4 CPUs, 2 GiB of memory and no swap on an AMD Ryzen AI MAX+ 395 host; PostgreSQL 18.6; `fdatasync` about 0.19 ms. The load is `redis-benchmark` from Redis 7.2.4 with 50 clients, no pipeline, 10,000 random keys, 128-byte values and 50,000 requests per test; the gateway pool size is 4. Each test ran once. These numbers are a baseline, not an SLA.

{.wide}
| Test | Command | `synchronous_commit=on` | `synchronous_commit=off` |
| --- | --- | --- | --- |
| G5 | `SET` | 8,423 req/s, p50 5.215 ms | 20,056 req/s, p50 1.527 ms |
| G5 | `GET` | 29,833 req/s, p50 0.807 ms | 32,787 req/s, p50 0.775 ms |
| B1 (one hot key) | `INCR` | 2,469 req/s, p50 19.2 ms | 6,207 req/s, p50 7.0 ms |
| B1 (one hot key, list grows to 50,000) | `LPUSH` | 2,057 req/s, p50 23.6 ms | 4,902 req/s, p50 9.4 ms |
{.wide}

With `off`, G5 meets the original targets (`GET` ≥ 10,000 req/s, `SET` ≥ 5,000 req/s, p50 ≤ 2 ms). With `on`, `GET` meets them and `SET` does not. Before schema `0.54`, single-hot-key `LPUSH` measured 64.6 req/s (`on`) in the same environment.

### Regression and known issues {#rc1-known-issues}

The release regression table is on the [Status](/docs/redis/status/#verified) page. Known issues in `v0.1.0-rc1`, none of which blocks the candidate:

- Write commands other than plain `GET`/`SET` serialize per database until commit and WAL flush; see [per-database serialization](/docs/redis/compatibility/#serialization).
- With `synchronous_commit=on`, the `SET` p50 is about 5.2 ms.
- No Lua or Functions; default Celery and Sidekiq configurations do not operate.
- `OBJECT IDLETIME`/`FREQ` and exact List encoding need the tracking settings turned on.
- After `NOLOGIN` and a password change, an authenticated native session must run `AUTH` again.
- Official tests: 6 failures (`PUBLISH` after argument-less unsubscribe, multi-section `INFO`, `CLIENT LIST`/`CLIENT INFO` fields), and 4 files that stop at Lua or `OBJECT IDLETIME` cases.

## Schema and checkpoint history {#history}

Each schema version has an upgrade script `extension/pg_redis--<from>--<to>.sql`. The table lists the tables and columns that each step adds.

{.wide}
| Schema | Adds |
| --- | --- |
| `0.1` – `0.5` | `redis._keyspace`, then `redis._hash`, `redis._set`, `redis._list` and `redis._zset` |
| `0.6` – `0.11` | `WATCH` and `EXEC` state (`_watch`, `_exec_context`, `_auth_ticket`), `_mutation_stats`, blocking (`_blocked`, `_block_keys`, `_ready`), Pub/Sub (`_pubsub_session`, `_pubsub_subscription`, `_pubsub_message`), `_notify_config` |
| `0.12` – `0.16` | Streams: `_stream`, `_stream_entry`, `_stream_config`, `_stream_node`, `_stream_radix`, `_stream_group`, `_stream_consumer`, `_stream_pel` |
| `0.17` – `0.29` | `_runtime_identity`, object metadata (`_object_heat`, `_object_config`, `_object_shared_heat`, `_object_reference`, `_object_encoding`, `_encoding_config`), `_transaction_session`, `_debug_control`, `_auth_key_ticket`, `_hll_config` |
| `0.30` – `0.39` | `_client_pause_control`, `_slowlog_config`, columns on existing tables |
| `0.40` – `0.41` | Redis ACL: `_acl_user`, `_acl_log`, `_acl_service`, `_acl_session` |
| `0.42` – `0.44` | Client tracking (`_tracking_client`, `_tracking_key`, `_tracking_prefix`, `_tracking_pending`, `_tracking_config`) and `_monitor_client` |
| `0.45` – `0.49` | `_acl_config`, `_output_config`, latency percentiles, `requirepass` and `acl-pubsub-default` columns |
| `0.50` – `0.51` | No new tables or columns |
| `0.52` | `redis._blocked.reply_before` |
| `0.53` | `redis._debug_control.pause_cron` (`DEBUG PAUSE-CRON`) |
| `0.54` | `redis._list_length` and its two statement triggers (`v0.1.0-rc1`) |
