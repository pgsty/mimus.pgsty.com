---
title: "Monitoring"
description: "Health endpoints and the PostgreSQL metrics endpoint."
weight: 50
icon: fa-solid fa-chart-line
---

Monitor `pgsilo` gateways, PostgreSQL, and your backup repository as distinct layers. Health check endpoints control load-balancer routing, `/minio/metrics/v3/pg` exposes gateway-to-PostgreSQL Prometheus metrics, and PostgreSQL system views track physical storage and transaction age.

## Health check endpoints {#health-endpoints}

> [!NOTE]
> The `/minio/health/*` and `/minio/metrics/*` HTTP paths are retained for compatibility with standard S3 load-balancer and Prometheus configurations.

| Endpoint | What it checks | Load-balancer use |
| --- | --- | --- |
| `/minio/health/live` | Gateway process liveness and local request queue | Process liveness check |
| `/minio/health/ready` | Gateway startup initialization and local request queue | General readiness (does not verify PostgreSQL writability) |
| `/minio/health/cluster/read` | PostgreSQL database readability | Read-only gateway pool routing |
| `/minio/health/cluster` | PostgreSQL database writability (`pg_is_in_recovery() = false` and `SILO_PG_READ_ONLY=off`) | Read-write gateway pool routing |
{.wide}

```bash
curl --fail --silent --show-error \
  --cacert /path/to/s3-ca.crt \
  https://s3.example.net:9000/minio/health/cluster/read
curl --fail --silent --show-error \
  --cacert /path/to/s3-ca.crt \
  https://s3.example.net:9000/minio/health/cluster
```

A healthy writable gateway returns HTTP `200` on both endpoints. A healthy read-only standby gateway (`SILO_PG_READ_ONLY=on`) returns `200` on `/minio/health/cluster/read` and `503` on `/minio/health/cluster`. Note that `/minio/health/live` can still return `200` when PostgreSQL is unreachable.

## Prometheus metrics (`/minio/metrics/v3/pg`) {#prometheus-metrics}

The PostgreSQL backend exposes Prometheus metrics at `/minio/metrics/v3/pg` with metric names prefixed by `minio_pg_`. Generate a Prometheus scrape configuration with `mcli` using your administrative alias (`pg-admin`):

```bash
umask 077
mkdir -p "$HOME/.config/pgsilo-monitoring"
mcli admin prometheus generate pg-admin --api-version v3 \
  > "$HOME/.config/pgsilo-monitoring/prometheus-generated.yml"
```

Set `metrics_path` in the generated job to `/minio/metrics/v3/pg` and configure your Prometheus server to trust the gateway's TLS CA. Keep the generated file out of version control because it contains bearer tokens.

| Area | Metric names | Interpretation |
| --- | --- | --- |
| Pool utilization | `minio_pg_pool_acquired_connections`, `minio_pg_pool_max_connections` | Labeled by `pool` (`data`, `control`, `coord`); track saturation per gateway |
| Admission & pool waits | `minio_pg_data_permits_waiters`, `minio_pg_pool_canceled_acquires_total` | Rising waiters indicate concurrent S3 requests hitting the gateway slot ceiling |
| Statistics freshness | `minio_pg_statistics_success`, `minio_pg_statistics_age_seconds` | Verify `statistics_success == 1` before trusting gauge values |
| Database role state | `minio_pg_in_recovery`, `minio_pg_writable` | Reports whether the target PostgreSQL instance is in recovery or writable |
| Annotation reaper | `minio_pg_annotation_garbage_payloads`, `minio_pg_annotation_garbage_bytes` | Unlinked annotation payloads queued for background batch deletion |
| Lifecycle maintenance | `minio_pg_lifecycle_leader`, `minio_pg_lifecycle_errors_total` | Exactly one writable primary gateway should report `lifecycle_leader == 1` |
| Physical DB & WAL size | `minio_pg_database_bytes`, `minio_pg_cluster_wal_bytes_total` | Total PostgreSQL database bytes and cluster-wide WAL bytes |
| Standby replay backlog | `minio_pg_replay_pending_bytes` | Unreplayed WAL bytes on a physical standby (omitted when unavailable) |
| Capacity declaration | `minio_pg_capacity_known` | Always `0` in PostgreSQL mode because PostgreSQL does not report an exclusive S3 disk volume size |
{.wide}

## Logical quota vs. physical PostgreSQL storage {#logical-vs-physical}

- **Billable logical bytes (`billableBytes`)**: counts plaintext object bodies (`size` / `objectsTotalSize`) plus attached annotation bytes (`annotationBytes`) across all committed versions (excluding delete markers). Incomplete multipart uploads do not count toward logical quota until `CompleteMultipartUpload`, even though their uploaded parts already occupy physical table space.
- **Console `Unknown` capacity**: because `minio_pg_capacity_known` is `0`, the web Console displays **Unknown** for total/free drive capacity. `Unknown` does not mean `0 B` free.
- **Physical database size**: `minio_pg_database_bytes` (and `pg_database_size()`) includes co-located application tables, B-tree indexes, TOAST tables, and dead MVCC tuples awaiting `VACUUM`. Deleting objects or unlinking annotations releases logical quota immediately, while physical disk pages become reusable only after background cleanup and PostgreSQL `VACUUM`.

## PostgreSQL inspection queries {#database-checks}

Run these read-only queries with a PostgreSQL monitoring role to inspect connection states, long-running transactions (which hold back `VACUUM`), and total database size:

```sql
SELECT pg_is_in_recovery() AS in_recovery;
SHOW transaction_read_only;

SELECT application_name, state, count(*)
FROM pg_stat_activity
WHERE datname = current_database()
GROUP BY application_name, state
ORDER BY application_name, state;

SELECT pid, application_name, state,
       clock_timestamp() - xact_start AS transaction_age
FROM pg_stat_activity
WHERE datname = current_database() AND xact_start IS NOT NULL
ORDER BY xact_start;

SELECT pg_size_pretty(pg_database_size(current_database())) AS database_size;
```
