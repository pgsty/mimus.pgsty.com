---
title: "Status"
description: "MVP goal, checklist results, known issues and the history of local deliveries."
weight: 80
icon: fa-solid fa-flask-vial
---

| Item | Detail |
| --- | --- |
| Protocol status | **MVP in progress** |
| Target release form | Experimental PostgreSQL storage backend merged into Silo and shipped with standard Silo releases (`linux/amd64` and `linux/arm64`, DEB and RPM); no standalone `pgsilo` executable |
| Current candidate | Silo branch `feat/pg-backend` at commit `299378b562395989eb666d048b4f6138be7deb25` (schema 14, upstream sync 2026-10-26) with companion `silo-pkg` at `cc22fd9` |
| Public release | None. Neither the current candidate nor the October 2026 local preview has been merged, tagged or published. |
{.fields}

## MVP goal and release form {#mvp-goal}

Since 2026-11-08, the goal for `pgsilo` is an MVP release candidate that merges into Silo `main` as an **experimental storage backend**. Users start PostgreSQL mode by passing a `postgres://` or `postgresql://` DSN or setting `SILO_PG_DSN` on the standard `silo` binary.

Two prerequisites gate the merge into Silo `main`:

1. **Annotation policy actions in `silo-pkg`**: the server uses four annotation policy actions (`policy.GetObjectAnnotationAction`, `ListObjectAnnotationsAction`, `PutObjectAnnotationAction`, `DeleteObjectAnnotationAction` and their admin counterparts) that currently exist only in a local `silo-pkg` branch (`cc22fd9`). Until those actions are published to the public `silo-pkg` repository, the server does not compile against the public `go.mod` without a local module replacement.
2. **Upstream Silo release sync**: after the current Silo release ships, `feat/pg-backend` will be rebased onto that release tag and re-verified against the 8-item MVP checklist before merging.

See [Compatibility](/docs/s3/compatibility/#support-tiers) for the Supported, Preview and Not supported feature tiers.

## Current candidate and 2026-11-08 baseline {#baseline}

On 2026-11-08, the 8-item MVP pre-release checklist was executed against `feat/pg-backend` at `299378b562395989eb666d048b4f6138be7deb25` (schema 14, built with Go 1.27.3) against PostgreSQL 18.6 and PostgreSQL 16.15 containers (`fsync=on`, `synchronous_commit=on`). Seven items passed and one item had a single failing unit test:

| # | Checklist item | Status | Result on `299378b` (2026-11-08) |
| --- | --- | --- | --- |
| 1 | `internal/pgstore` kernel tests on PG 18 and PG 16 | **Pass** | 185 top-level / 326 total tests pass on both PostgreSQL 18.6 and 16.15 (`-race`, 0 skip) |
| 2 | Silo `cmd` and erasure-coded regression tests | **Fail (1 test)** | In a non-root Linux container with `-race`: 1,506 of 1,507 top-level tests pass (8 skip) and 1 fails (`TestPGIAMPolicyReadersKeepCompleteSnapshot`); host `internal/...` (excluding `pgstore`) passes 511 top-level tests (4 skip) |
| 3 | `mint` over HTTP and HTTPS | **Pass** | Core: HTTP 614 pass / 6 NA, HTTPS 644 pass / 6 NA. Full: HTTP 872 pass / 8 NA, HTTPS 947 pass / 7 NA, 0 fail (one transient container-to-host dial timeout in HTTP `minio-go` `testBucketNotification` passed 185/185 on rerun) |
| 4 | Ceph `s3-tests` (195 pinned cases) | **Pass** | 195/195 pass in 191.6 s (`ceph/s3-tests@5522d1c`) |
| 5 | Client smoke (`mcli`, AWS CLI v2 2.37.9, `boto3` 1.43.108, Go SDK) | **Pass** | CRUD, 64 MiB multipart, cross-segment `Range`, 256 MiB boundary read-back, and `EntityTooLarge` at 256 MiB + 1 B all pass |
| 6 | Reduced performance smoke | **Recorded** | Baseline numbers recorded below; performance has no SLA gate in the MVP |
| 7 | General Silo Console 2.6.0 smoke | **Pass** | API and browser sign-in, bucket creation and listing, 3 MiB object upload, download SHA verification and delete all pass |
| 8 | `linux/amd64` runtime smoke | **Pass (emulated)** | `linux/amd64` binary passed all 4 client smoke suites and the 256 MiB boundary check under Docker Desktop `x86_64` emulation on Apple Silicon (not tested on native `amd64` hardware) |

## Baseline performance smoke (2026-11-08) {#performance-20261108}

The 2026-11-08 smoke test ran a `darwin/arm64` gateway (`299378b`) on an 18-core Apple Silicon macOS host against PostgreSQL 18.6 in a Docker Desktop VM over port forwarding, using `aws-sdk-go-v2` on the same host with default checksums and zero retries. These numbers come from a Docker Desktop port-forwarded setup and cannot be compared with the October 2026 Lima VM benchmark in the historical section below.

| Workload | Default pool (`SILO_PG_MAX_CONNS=32`) | Expanded pool (`SILO_PG_MAX_CONNS=72`) |
| --- | --- | --- |
| 1 KiB PUT / GET p50 | 7.92 ms / 5.77 ms | 6.08 ms / 5.68 ms |
| 1 MiB PUT / GET p50 | 21.9 ms / 12.6 ms | 21.0 ms / 10.9 ms |
| 64 MiB PUT / GET median | 95.8 MB/s / 234.6 MB/s | 82.9 MB/s / 155.1 MB/s |
| 64-worker 4 KiB PUT (single bucket / spread) | Immediate HTTP 429 responses (exceeds 32-connection budget) | 350.6 ops/s / 469.1 ops/s (0 errors) |
| `ListObjectsV2` (1,000 keys) p50 | 10.4 ms | 14.1 ms |

## Known issues {#known-issues}

| Issue | Impact and status |
| --- | --- |
| `TestPGIAMPolicyReadersKeepCompleteSnapshot` fails (5/5) | Added in commit `ba40455` during the October upstream sync without being run. `pgstore.PutSystem` advances the database revision, and `ListPolicies` / `ListPolicyDocs` force a full snapshot reload at the latest database revision rather than merging single records. Runtime behavior matches `3c7fdc03`; the test assertion awaits adjustment. |
| Immediate HTTP 429 above 32 concurrent requests | With the default `SILO_PG_MAX_CONNS=32` (4 control, 2 coordination, 26 data), `pgAPIRequestBudget` rejects requests above 32 concurrent operations with HTTP 429 (`SlowDown`) instead of queuing. Raise `SILO_PG_MAX_CONNS` (and PostgreSQL `max_connections`) when running higher client concurrency. |
| Brief HTTP 503 after IAM modifications | When one gateway updates IAM state, requests can briefly return HTTP 503 while IAM caches refresh across gateways. Clients should retry HTTP 503 responses. |
| Console 2.6.0 `/api/v1/admin/site-replication` returns HTTP 500 | PostgreSQL mode does not implement site replication and returns `NotImplemented`. Other Console pages are unaffected. |
| Lifecycle worker log noise under load | Under peak load, the background lifecycle scanner logs a one-time lease query timeout or `"lifecycle policy changed"` message while lease takeover and epoch progression continue normally. |
| Version string reports `DEVELOPMENT.GOGET` | Local development builds do not inject release linker flags; formal release builds will inject the Silo version string. |
| Unpublished `silo-pkg` annotation actions | Building from source requires the four annotation policy actions in `silo-pkg` (`cc22fd9`) until they are published upstream. |

## Deferred beyond the MVP {#after-mvp}

- Defining and validating automatic high-availability failover and its RPO boundaries.
- Smoothing the brief HTTP 503 window during cross-gateway IAM cache refreshes.
- Merging the annotation interface into the general Silo Console and promoting Preview features to Supported status.
- Raising the 1 GiB object size ceiling, improving multi-client throughput, and publishing multi-architecture container images.

## Historical local delivery (2026-10-08) {#history}

Before the MVP plan was adopted on 2026-11-08, an internal schema 14 preview was frozen locally on 2026-10-08 (recorded at `2026-10-07T22:16:50Z`). That build is ARM64-only and will **never** be pushed, merged, tagged, published or deployed.

| Component | Commit / artifact (`2026-10-08` frozen preview) |
| --- | --- |
| Silo server | `3c7fdc03a27740526e9e6d8b1987a3ed00691948` (schema 14, built with Go 1.27.1) |
| Embedded Console | `3c4469d47a62526e008e25b8d415f2912f76a919` (custom build with annotation UI) |
| `silo-pkg` | `58686c71b9bc70d77ec945488548c140c0f776b0` |
| Pigsty integration | `5633285b2b8d40321e458026abe2656944674ed3` (unpublished local branch) |
| Local ARM64 artifacts | `silo-linux-arm64`, `silo-darwin-arm64`, `silo_20261007153132.0.0-1PGSTY_arm64.deb`, `silo-postgresql-source.tar.gz` |

What the October 2026 validation on `3c7fdc03` and its preceding schema 13/14 candidates (`dca464e5`, `7cfea651`) established:

- **Functional suites**: Mint full HTTP (872 pass / 8 NA) and HTTPS (947 pass / 7 NA), Ceph `s3-tests` (195/195), 18 configured feature checks, two 10,000-part multipart runs, 32 application integration checks, 28 Console checks (including SQL, usage and TLS), 5 multi-gateway checks, 7 PITR checks, 11 Basic AssumeRole STS checks (including 900-second natural expiration), and 10 Pigsty v7 checks. Core kernel tests passed on PostgreSQL 16.15, 17.11 and 18.6.
- **Mixed recovery preflight (`3c7fdc03`)**: 1,208.363 active seconds, 24,186 mixed operations, 8 recovery scenarios passed, 418 verified objects, 0 request errors.
- **3-round benchmark in a Lima Linux VM (`3c7fdc03`)**: Silo and PostgreSQL 18 shared 4 vCPUs and 8,000,000,000 bytes of memory on a local SSD (`fsync=on`, `synchronous_commit=on`, `SILO_PG_MAX_CONNS=72`), with a separate 4-vCPU / 2 GiB client boundary. Using a 64-worker AWS Go SDK v2 client for the concurrent 4 KiB PUT cases and the pinned Python client for the remaining cases, all 3 rounds (27 rows, 204,024 measured requests, 123,482 mixed operations, 0 errors) passed:
  - `hot` (single bucket, 64 workers, 4 KiB PUT): **806.963**, **660.593**, **736.328** ops/s across Rounds 1–3.
  - `spread` (spread buckets, 64 workers, 4 KiB PUT): **1500.231**, **1249.699**, **1400.237** ops/s across Rounds 1–3.
  - Earlier 3-round runs on the same `3c7fdc03` candidate that used the Python client for concurrent 4 KiB PUT failed 4 of 27 rows (`hot` 528.203 / 498.072 / 485.675 ops/s and `spread` 537.303 / 476.434 / 493.809 ops/s against the 500 ops/s target).
- **72-hour endurance run (`3c7fdc03`) — Canceled, not passed**: stopped at the user's request after approximately **4.05 hours** (14,562.377 active seconds, 287,912 operations, 0 request errors). Final post-run verification never executed, and the run is **not** recorded as a 72-hour pass.
