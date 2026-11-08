---
title: "Reference"
description: "Configuration, SQL API, S3 API, authorization, annotations, ZIP and storage."
weight: 50
icon: fa-solid fa-book-bookmark
---

This section documents the configuration variables, SQL functions, HTTP endpoints, authorization rules, and storage semantics of the `pgsilo` PostgreSQL backend (schema 14). For installation steps, see [Installation](/docs/s3/operations/install/). For component responsibilities, see [Architecture](/docs/s3/architecture/).

## Reference pages {#pages}

| Page | Coverage |
| --- | --- |
| [Configuration](/docs/s3/reference/configuration/) | `SILO_PG_*` variables, connection pools, concurrent request queueing, TLS, region selection, and persistent store settings |
| [SQL API](/docs/s3/reference/sql-api/) | Signatures, return columns, transaction rules, and `SQLSTATE` codes for all 11 public `silo_api` functions (Preview) |
| [S3 API](/docs/s3/reference/s3-api/) | Bucket and object operations, multipart uploads, conditional requests, notifications, service accounts, and STS |
| [Authorization](/docs/s3/reference/authorization/) | Database owner vs. SQL application roles vs. S3 IAM, plus `iam_and_pg` joint authorization (Preview) |
| [Annotations](/docs/s3/reference/annotations/) | Named UTF-8 text attachments on object versions, custom IAM actions, conditional parent checks, and copy directives (Preview) |
| [ZIP extraction](/docs/s3/reference/zip/) | Read-only virtual member access via `x-minio-extract: true`, snapshot isolation, and archive resource bounds (Preview) |
| [Storage layout](/docs/s3/reference/storage/) | Segment layout, version lifecycles, Object Lock, SSE encryption, hard bucket quotas, and PostgreSQL space reclamation |
| [Compatibility](/docs/s3/compatibility/) | Supported S3 operations, MVP vs. Preview classification, hard limits, and unsupported MinIO/EC features |
{.wide}
