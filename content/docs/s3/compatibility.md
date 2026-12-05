---
title: "Compatibility"
description: "Supported S3 APIs, feature tiers, unsupported features and known differences."
weight: 30
icon: fa-solid fa-list-check
---

This page summarizes the MVP support tiers, protocol boundaries, and behavioral differences between S3 HTTP and the `silo_api` SQL interface in schema 14. For build identifiers and test results, see [Status](/docs/s3/status/).

## MVP support tiers {#support-tiers}

The PostgreSQL backend is planned as an **experimental storage backend** inside Silo. Features are divided into Supported, Preview and Not supported tiers:

| Tier | Scope |
| --- | --- |
| Supported | Single PostgreSQL primary (versions 16–18) with one or more writable gateways (`linux/amd64` and `linux/arm64`) |
| Supported | Bucket and object CRUD, `ListObjects` V1 and V2, object versions and delete markers |
| Supported | Conditional requests, `Range`, `CopyObject`, `UploadPartCopy`, tagging, multipart upload and checksums |
| Supported | Presigned URLs, POST policy uploads and CORS |
| Supported | IAM users, groups, policies and service accounts |
| Supported | SSE-C, and AES256 SSE-S3 with the built-in static KMS |
| Supported | Unified object and relational backup through PostgreSQL physical backup and PITR |
| Preview | SQL transaction API (`silo_api`), PostgreSQL native authorization (`silo_bucket`) and Basic AssumeRole STS |
| Preview | Lifecycle expiration and incomplete-multipart cleanup, Object Lock (retention and legal hold) and hard bucket quotas |
| Preview | Object annotations (`?annotation`), ZIP member extraction (`x-minio-extract`) and read-only hot standby gateways |
| Not supported | SSE-KMS and external KMS; bucket and site replication; remote-tier transitions and restores |
| Not supported | Erasure-coded disk management, drive healing, S2 object compression and external etcd IAM storage |
| Not supported | Objects larger than 1 GiB (default limit 256 MiB), high-throughput workloads and automatic HA failover RPO guarantees |

Preview features ship with the backend, but later releases may change them without compatibility guarantees. The MVP uses the general Silo Console (2.6.0), which does not include an annotation interface.

## Data and protocol boundaries {#boundaries}

| Area | PostgreSQL backend behavior |
| --- | --- |
| PostgreSQL | Version 16 or later; direct connections; ordinary non-superuser database owner for gateways; no PgBouncer transaction pooling |
| S3 object size | Default 256 MiB; configurable at store initialization up to 1 GiB; applies to completed multipart objects as well |
| Streaming | Segmented `bytea` I/O; default segment 8 MiB, configurable from 1 MiB to 64 MiB |
| SQL bodies | Inline read, write and copy up to `min(store limit, 256 MiB)`; bounded `read_object` up to 8 MiB per call |
| Force bucket deletion | Atomically removes all versions, delete markers and unfinished uploads; requires both `s3:DeleteBucket` and `s3:ForceDeleteBucket`; Object Lock buckets return HTTP 405 |
| S3 Select | Parser and execution path present with explicit error responses; not part of the MVP checklist — verify required SQL and serialization formats before relying on it |
| Encryption | SSE-C and AES256 SSE-S3 with the built-in static KMS; SSE-KMS and external KMS requests are rejected |
| IAM and authorization | Persistent users, groups, policies, service accounts and Basic AssumeRole STS; optional `IAM AND PostgreSQL native authorization` |
| Object Lock | Governance retention, compliance retention and legal hold enforced across S3 and SQL mutation paths; SQL has no governance bypass |
| Lifecycle | Current/noncurrent version expiration, expired delete-marker cleanup and incomplete-multipart abort under database leases; transition rules are rejected |
| Bucket quota | Atomic hard quota over committed object bodies plus annotation bytes across versions; unfinished multipart parts are charged upon completion |
| Annotations | Added in schema 13; up to 1,000 UTF-8 payloads of 1 B–1 MiB per parent version; requires unpublished `silo-pkg` policy actions |
| ZIP extraction | Added in schema 13; read-only member `GET`/`HEAD` and `ListObjectsV2` from a single parent snapshot; no persistent member index |
| Notifications | S3 request-path notifications with bounded background delivery; direct SQL writes emit no S3 bucket notifications |

See the [S3 API reference](/docs/s3/reference/s3-api/) for checksum algorithms and headers, and [Storage layout](/docs/s3/reference/storage/) for schema and segment details.

## Region and CORS behavior {#region-and-cors}

All gateways, client signatures and `CreateBucket` location constraints must use the same effective region (see [Configuration](/docs/s3/reference/configuration/#region-selection)). Notification ARNs include the effective region: `arn:minio:sqs:us-east-1:<target-id>:webhook` when set to `us-east-1`, or `arn:minio:sqs::<target-id>:webhook` when the region is empty.

When a request includes `Origin`, an explicit `Access-Control-Request-Method` header selects only the bucket CORS response headers; it does not alter the HTTP method, signature verification, IAM or native authorization. Bucket CORS responses include `Origin` and `Access-Control-Request-Method` in `Vary` (and `Access-Control-Request-Headers` on preflight responses). Rejected preflight requests return HTTP 403 with `AccessForbidden`.

## Differences from erasure-coded mode {#ec-differences}

PostgreSQL mode has no local object volumes, erasure sets, drive quorum, parity tuning, drive healing, pool expansion or decommissioning. PostgreSQL manages durability and replication. Do not reuse an erasure-coded configuration unchanged.

A gateway does not own exclusive physical disk capacity. Logical object usage, physical database size and cluster-wide WAL are separate metrics. The Console and monitoring endpoints report physical capacity as `Unknown` when unavailable or unauthorized rather than reporting zero or claiming the entire database disk as Silo capacity.

A writable gateway connected to the primary runs the background maintenance worker that reclaims unlinked annotation bodies. Unlinking releases logical quota immediately while physical deletion completes asynchronously. Read-only standby gateways do not run this worker.

## Consistency and availability boundaries {#consistency}

Object publication, multipart completion, quota accounting and retention checks execute inside PostgreSQL transactions. Separate S3 HTTP requests are separate transactions. Direct SQL via `silo_api` can modify business tables and S3 objects atomically inside a single Read Committed transaction.

Each gateway opens at most 32 PostgreSQL connections by default (4 control, 2 coordination, 26 data). Above 32 concurrent S3 API requests on a gateway, additional requests queue for up to `SILO_PG_QUEUE_TIMEOUT` (5 s by default) and then receive **HTTP 503 `SlowDown`**, starting with `1d387725c` (2026-11-08). Earlier builds, including `299378b` and `3c7fdc03`, reject them at once with **HTTP 429 `TooManyRequests`**. See [Configuration](/docs/s3/reference/configuration/#concurrency) for sizing.

Standby gateway reads can observe replication lag or be canceled by PostgreSQL recovery conflicts. If a client loses its connection during commit, the application must verify whether the write succeeded. Restoring a logical `pg_dump` into a new cluster does not preserve role-OID authorization mappings; see [Backup and restore](/docs/s3/operations/backup/).

## Choosing between S3 and SQL {#s3-vs-sql}

| Requirement | S3 HTTP | Public SQL API (`silo_api`) |
| --- | --- | --- |
| Atomic transaction with business rows | Separate HTTP requests cannot join a SQL transaction | Commits or rolls back together in one Read Committed transaction (Preview) |
| Identity | S3 IAM, optionally combined with PostgreSQL bucket privileges (`AND`) | PostgreSQL `session_user`, function grants and `silo_bucket` ACL (`SET ROLE` rejected) |
| Object size | Segmented streaming up to the store limit (256 MiB default, 1 GiB max) | Inline bodies capped at `min(store limit, 256 MiB)`; `read_object` returns at most 8 MiB per call |
| Encryption | SSE-C and static-key AES256 SSE-S3 | Ciphertext reads and copies are rejected; default-encrypted buckets reject SQL writes |
| Retention and legal hold | Full S3 management APIs and explicit governance bypass | Enforces the same retention and legal hold rules; no management or bypass parameters |
| Annotations | Dedicated `?annotation` CRUD and list APIs | No annotation CRUD; plaintext `copy_object` can retain source annotations if authorized |
| Bucket notifications | Emits configured S3 bucket events | Emits no S3 bucket events; use a transactional outbox table in SQL |
| Force bucket deletion | Supported with `s3:ForceDeleteBucket` (except on Object Lock buckets) | `drop_bucket` only drops empty buckets |
| Listing | Full `ListObjects` V1/V2 and `ListObjectVersions` parameters | `list_objects` uses prefix and key-cursor pagination, returning at most 1,000 rows |
{.wide .expand}
