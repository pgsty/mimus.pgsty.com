---
title: "Status"
description: "Current candidate, its test results, known issues and what remains for the MVP."
weight: 80
icon: fa-solid fa-flask-vial
---

`pgetcd` is in **Release candidate** status. On 2026-11-08 the project approved Design 0357, making the MVP release candidate `v0.1.0-rcN` the sole current completion target and freezing P3 high-availability and native runtime work as post-MVP roadmap.

## Current candidate {#candidate}

| Item | Detail |
| --- | --- |
| Status | **Release candidate** |
| Local tag | `v0.1.0-rc1` on commit `250df4c` (branch `mvp/v0.1`); regression executed on commit `7e43446` (differs from `250df4c` only in `README.md`) |
| Publication state | Local tag and local tarballs only; nothing is pushed or published |
| Follow-up work | `rc2` work is in progress on `mvp/v0.1` (including commit `fad4d2f` to reserve a readiness check slot); all numbers below bind strictly to `v0.1.0-rc1` |
| Toolchain and base | Go `1.27.3` (`CGO_ENABLED=0`), etcd API/client `3.7.2`, gRPC `1.84.0`, `pgx` `5.11.0`, PostgreSQL `18.6` |
| SQL ABI and schema | Product version `0.1.0`, extension `0.1.0`, SQL ABI `1`, schema `2`, advertised etcd version `3.6.0` |
{.fields}

## Release regression results {#regression}

The `v0.1.0-rc1` regression ran on 2026-11-08 on a clean checkout of commit `7e43446`. The Linux amd64 environment used a PostgreSQL 18.6 container on Ubuntu 26.04 (32 cores); the Linux arm64 environment used a `linux/arm64` container on Apple Silicon.

| Check | Platform | Result | Detail |
| --- | --- | --- | --- |
| `go build ./cmd/...` | amd64, arm64 | Pass | Static gateway binary builds cleanly |
| `go vet ./...` | amd64, arm64 | Pass | `0` findings |
| `go test ./...` | amd64, arm64 | Pass | `5,168 PASS / 0 FAIL / 49 SKIP` (skips are integration tests that require dedicated fixtures) |
| Extension build and SQL suites | amd64, arm64 | Pass | `0` compiler warnings; 12 P1 SQL suites, P2 KV output suite, and 1,001 persistent Tail calls |
| Watch and gateway race integration | amd64 | Pass | `88 PASS`, including wake and polling fallback cases |
| P1 mixed model audit | amd64 | Pass | `100,000` mixed calls, `30,011` Lease calls, and `20,006` controls across 2 mTLS gateways and 5,002 windows; `0` unknown outcomes |
| Official `etcdctl` 3.6.15 / 3.7.2 probes | amd64 | `48 PASS / 2 FAIL` | Both failures are `endpoint health` (`Maintenance.Alarm` is unimplemented in `rc1`) |
| Official `clientv3` 3.6.15 / 3.7.2 Watch | amd64 | Pass | Watch creation, filtering, progress, and reconnect pass |
| `k8s.io/apiserver` 0.36.4 / 0.37.1 storage probe | amd64 | Pass | `65` tests pass per version, including the 1.37 `RangeStream` fallback |
| Primary switchover smoke | amd64 | Pass | Crash-stop primary, promote synchronous standby, restart gateway in `1.03 s`; `52/52` acknowledged writes preserved |
| Package install smoke | amd64, arm64 | Pass | All 4 `tar.gz` archives install on stock `postgres:18.6`, pass `CREATE EXTENSION`, readiness check, and read/write test |
| Kubernetes conformance | — | Not run | Outside the MVP checklist; see [previous frozen candidate](#frozen-candidate) |
{.wide}

> [!IMPORTANT]
> The primary switchover smoke test verifies only the manual operator procedure (promote synchronous standby, update `PGETCD_DSN`, restart gateway). `pgetcd` `v0.1.0-rc1` does not provide automatic fencing or switchover response consistency.

## Performance baseline {#performance}

Measured once on `v0.1.0-rc1` (commit `7e43446`, Linux amd64) with two gateways, one PostgreSQL 18.6 primary, and one synchronous standby on the same host using the `benchmark` tool from etcd `v3.6.15`. All 64-client runs used `pool_size = 128` to avoid Known Issue 1. These numbers are baseline observations, not an SLA.

| Workload | Throughput (ops/s) | p50 latency | p99 latency |
| --- | --- | --- | --- |
| `Put` 256 B, 1 client | `591` | `1.6 ms` | `3.1 ms` |
| `Range` (linearizable), 1 client | `482` | `1.7 ms` | `3.1 ms` |
| `Put` 256 B, 64 clients | `535` | `76 ms` | `632 ms` |
| `Put` 8 KiB, 64 clients | `474` | `67 ms` | `662 ms` |
| `Range` (linearizable), 64 clients | `561` | `115 ms` | `125 ms` |
| `Txn` (4 puts), 64 clients | `357` | `174 ms` | `491 ms` |
| `LeaseKeepAlive`, 64 clients | `992` | `64 ms` | `71 ms` |
{.wide}

## Known issues in v0.1.0-rc1 {#known-issues}

| # | Issue | Impact and workaround |
| --- | --- | --- |
| 1 | Gateway marks itself not ready under load | The once-per-second readiness check shares `pool_size` publication slots and the metadata lock with client requests. When concurrent requests reach `pool_size` (default `32`), the check times out after 1 s and the gateway returns `Unavailable: tenant is not ready`, forcing Watch streams to reconnect. Workaround in `rc1`: set `pool_size` above peak concurrency and cap `max_rpc_connections`. |
| 2 | `etcdctl endpoint health` reports unhealthy | `endpoint health` calls `Maintenance.Alarm`, which returns `Unimplemented` in `rc1`. Use `etcdctl endpoint status` or `/readyz` on the diagnostics port instead. |
| 3 | Kubernetes conformance not run for `rc1` | Full conformance requires an external cluster harness outside the lean MVP verification scope; `rc1` ran the 65-test `k8s.io/apiserver` storage probes for `0.36.4` and `0.37.1` instead. |
| 4 | Extension binary packages require `glibc` 2.38+ | Prebuilt extension tarballs target Debian 13 / Ubuntu 24.04+ and PostgreSQL 18. Older distributions (EL8/EL9, Debian 12, Ubuntu 22.04) must compile from source; no RPM or DEB packages exist yet. |
| 5 | Throughput is ~550 ops/s including reads | Reads acquire the `etcd.meta` lock, write a publication barrier, and wait for synchronous `COMMIT`. With 64 clients, `Put` p99 is ~`0.6 s`. |
| 6 | Historical SQL/P2 test drivers need path patches | `tests/sql/run-p1-native.py` still checks the old P1 2 MiB output limit and macOS `.dylib` suffix, and the P2 driver hard-codes Homebrew paths. |
| 7 | Limited readiness logging and stale startup banner | `rc1` does not log readiness transitions, and its startup log line still prints `"P1 incomplete"`. |
| 8 | Narrower arm64 test coverage | `linux/arm64` ran Go unit tests, extension SQL suites, and tarball install smoke; Watch race integration, benchmark, and switchover smoke ran on `linux/amd64` only. |
{.wide}

## Previous frozen candidate (2026-10-08) {#frozen-candidate}

Before the Go `1.27.3` root dependency refresh, the frozen candidate of 2026-10-08 (`0.1.0-p1`, Go `1.27.1`, PostgreSQL `18.6`) completed the initial P0 (17 items), P1 (22 groups), and P2 (20 groups) acceptance gates:

- **P1 mixed model audit**: `1,000,000` mixed KV and Lease operations with an independent model and two-stream Watch audit on one primary.
- **P2 Kubernetes storage suites**: `1,219 PASS / 0 FAIL / 8 SKIP` on `1.36.4` and `1,196 PASS / 9 FAIL / 4 SKIP` on `1.37.1` (all 9 failures in `1.37.1` were in declared unsupported `RangeStream` and physical `Compact` tests).
- **P2 selected Kubernetes conformance**: `446` passed cases on `1.36.4` and `462` passed cases on `1.37.1`, with 0 runtime skips.

Those results define the MVP API scope but do not certify the newer `v0.1.0-rc1` root binary.

## Post-MVP roadmap {#roadmap}

The following items are outside the `v0.1.0` MVP and remain on the post-MVP roadmap:

- **MVP+1 HTTP/JSON gateway and Patroni DCS support**: add the HTTP/JSON gateway paths required by Patroni's `etcd3` client and validate Patroni on a separate PostgreSQL cluster.
- **Production HA and fencing (P3)**: epoch fencing, synchronous standby promotion gates, and offline PITR protocol recovery (`pgetcd-restore` and `PGETCD_REVISION_JOURNAL`; see [HA roadmap](/docs/etcd/design/ha-roadmap/) and [Offline protocol recovery](/docs/etcd/design/recovery/)).
- **Frozen native P3 research line**: custom PostgreSQL wire/TLS stack, Go runtime memory accounting, and Linux kernel SLUB accounting (see [Frozen native P3 line](/docs/etcd/design/native-line/)).
