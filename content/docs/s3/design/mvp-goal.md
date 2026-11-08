---
title: "MVP goal"
description: "The 2026-11-08 goal: ship pgsilo as an experimental Silo backend, with a release checklist sized for an MVP."
weight: 80
icon: fa-solid fa-flag-checkered
---

| Field | Value |
| --- | --- |
| Date | 2026-11-08, approved by the user |
| Applies to | Silo branch `feat/pg-backend` from `299378b` onward; current candidate `1d387725c` |
| Replaces | The completion criteria of the original development goal (stages 0–5 up to a GA-level release candidate, including a 72-hour endurance run) and the 2026-10-08 local delivery freeze |
| Status | Current |
{.fields}

## Decision {#decision}

The only completion criterion is an **MVP release candidate**. When it is reached, work stops and the result is reported; later phases do not start automatically. The stages and the GA-level release candidate of the original goal remain a roadmap after the MVP, not a completion criterion.

The reasons are recorded in [Status review and baseline](/docs/s3/design/review-2026-11-08/): by 2026-11-08 the feature work was broad, but no single commit carried complete runtime evidence, and a GA-level gate set kept the testing from closing.

## Release form {#release-form}

- `pgsilo` merges into Silo `main` as an **experimental PostgreSQL storage backend** and ships with standard Silo releases. A `postgres://` or `postgresql://` DSN, or `SILO_PG_DSN`, selects PostgreSQL mode.
- There is no standalone `pgsilo` executable and no SQL-only release. An extension-only release was rejected: the project has no PostgreSQL extension, because the gateway installs and migrates the schema itself.
- The frozen local delivery `3c7fdc03` stays an internal ARM64 preview and is not published.

## Support tiers {#tiers}

| Tier | Scope |
| --- | --- |
| Supported | One PostgreSQL primary with one or more writable gateways; PostgreSQL 16–18; `linux/amd64` and `linux/arm64` |
| Supported | Bucket and object CRUD, `ListObjects` V1/V2, versions and delete markers, conditional requests, `Range`, copy, tagging, multipart upload, checksums, presigned URLs, POST policy, CORS |
| Supported | IAM users, groups, policies and service accounts; SSE-C and static-key SSE-S3; object backup through PostgreSQL backup and PITR |
| Preview | SQL transaction API, PostgreSQL native authorization, STS, lifecycle, Object Lock, quotas, annotations and ZIP extraction, hot standby gateways |
| Not supported | SSE-KMS and external KMS, replication, tiering, erasure-coded disk management, S2 compression, etcd IAM, objects above 1 GiB, high-throughput workloads, RPO guarantees under automatic HA |
{.wide}

The MVP uses the general Silo Console, without an annotation interface. Preview features ship with the release but may change without compatibility guarantees. The current tier table is on [Compatibility](/docs/s3/compatibility/#support-tiers).

## Working principles {#principles}

1. **Scope freeze.** Only the listed work items and fixes for MVP-blocking problems. No new features, test layers, evidence formats or infrastructure.
2. **Proportional verification.** Only functional and smoke tests that finish in minutes; the whole release checklist finishes in one to two hours. Long-running stability or endurance runs, full instrumentation matrices, repeated benchmark rounds, consistency tests that need a large external environment to be rebuilt, and diagnostic campaigns for rare intermittent failures are not done and are not gates after the MVP. The user raises them separately if needed.
3. **Honest results.** Each check is recorded as pass, fail or not applicable, with the command and the location of the raw output. A failure is fixed or listed as a known issue with a statement of whether it blocks; the user decides. Failures are never hidden or silently waived.
4. **Performance.** The MVP publishes measured baseline numbers and the test environment. There is no SLA, and performance does not block the release.
5. **Authorization.** Local commits with DCO sign-off are allowed. Pushing, merging into Silo `main`, publishing packages or images, and deploying sites each need separate approval.

## Release checklist {#checklist}

The checklist runs in full once the release candidate is frozen; during development only the items affected by a change run.

| # | Item |
| --- | --- |
| 1 | `internal/pgstore` tests on PostgreSQL 18 and on PostgreSQL 16 |
| 2 | Regular Silo unit tests (`go test`, no race detector) to show that erasure-coded mode did not regress |
| 3 | `mint` core once over HTTPS (covers SSE-C) |
| 4 | Ceph `s3-tests`, 195 pinned cases |
| 5 | Client smoke: `mcli`, AWS CLI v2, `boto3`, AWS SDK for Go v2 |
| 6 | Reduced performance smoke that takes minutes; numbers are recorded only |
| 7 | General Silo Console 2.6.0 smoke against PostgreSQL mode |
| 8 | Runtime smoke on `linux/amd64` |
{.wide}

Items 2, 3 and 6 were narrowed on 2026-11-08 from an earlier draft that asked for race-enabled regression, `mint` full over both HTTP and HTTPS, and a 20-minute mixed preflight.

## Merge prerequisites {#prerequisites}

1. The current Silo release is published. `feat/pg-backend` is then synced to that release tag; upstream changes to files the backend also modifies, and new `ObjectOptions` semantics such as `DeleteAllVersions`, are implemented or explicitly rejected in PostgreSQL mode; the checklist runs again.
2. The four annotation policy actions the server uses are published in the public `silo-pkg`, coordinated with the Server and Console releases, or handled another way. This needs the user's approval.
3. The user decides the merge.

## Work items {#work-items}

| # | Work item | State on 2026-11-08 |
| --- | --- | --- |
| 1 | Restore a working source checkout of `feat/pg-backend` that contains no unpublished Silo `main` commits, and repair broken build paths | Done |
| 2 | Set up a lean test environment with PostgreSQL and gateways; rebuild the pinned `mint` and Ceph inputs | Done |
| 3 | Run the release checklist on `299378b` to catch problems from the October upstream sync | Done; see [Status](/docs/s3/status/#baseline). Two fixes followed in `ca158fb6` and `1d387725c` |
| 4 | Sync to the Silo release and rerun the checklist | Waiting for the Silo release |
| 5 | Release engineering (formal version string, `amd64`/`arm64` builds, DEB and RPM) and release notes stating the experimental status, tiers, `mint` fixture revisions and not-applicable cases | Not started |
{.wide}

## Deferred beyond the MVP {#deferred}

- Automatic high availability: define the scope and the validation when it is needed.
- The brief HTTP 503 window after an IAM change on another gateway, and Python client throughput.
- The annotation interface in the general Console, and promoting Preview features to Supported.
- Objects above 1 GiB, higher throughput, multi-architecture container images, and running the test harness in CI.
