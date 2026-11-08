---
title: "Releases"
description: "The release candidate and the acceptance checkpoints before it."
weight: 90
icon: fa-solid fa-tag
---

`pgetcd` has not made a public release. The records below bind every test result and artifact hash to the exact source candidate, platform, and date that produced it.

## Release policy and identifiers {#policy}

Each candidate record specifies its source commit, artifact SHA-256 digests, test platform, and verification scope. A result from an earlier checkpoint does not certify modified source bytes, and a local tag or tarball build does not constitute a public release.

| Identifier | Value in `v0.1.0-rc1` | Meaning |
| --- | --- | --- |
| Gateway product version | `0.1.0` | Reported by `pgetcd --version` and diagnostics `/version` (earlier P1/P2 checkpoints used `0.1.0-p1`) |
| Extension version | `0.1.0` | Installed by `pg_etcd.control` and `pg_etcd--0.1.0.sql` |
| SQL ABI / schema | `1` / `2` | Checked by the gateway via `SELECT etcd._abi()` before opening listeners |
| Advertised `Status.Version` | `3.6.0` | Used for `clientv3` and Kubernetes feature detection; does not claim full etcd 3.6 RPC coverage |
{.wide}

## v0.1.0-rc1 (2026-11-08) {#v0-1-0-rc1}

`v0.1.0-rc1` is a local Git tag on commit `250df4c` (`mvp/v0.1` branch). The release regression ran on commit `7e43446`; commit `250df4c` changes only `README.md`. Neither the tag nor the binary archives have been pushed or published. Follow-up `rc2` work is in progress on `mvp/v0.1` (`fad4d2f`).

### Artifacts and build {#artifacts}

| Archive | SHA-256 |
| --- | --- |
| `pgetcd-0.1.0-linux-amd64.tar.gz` | `463c488e80819e8602a2a33d787f06feea0418db4a734baa9c725e08ed73b6de` |
| `pgetcd-0.1.0-linux-arm64.tar.gz` | `28ec5375b7e8b8e5062ef6e52384e32cb39bbd18ac30948c5d9aadf9bcd77048` |
| `pg_etcd-0.1.0-pg18-linux-amd64.tar.gz` | `049a9c289c9d574c5385f3ea9efe98ea9c6cd7908f4df7c452f1a4fe1e4c6c9a` |
| `pg_etcd-0.1.0-pg18-linux-arm64.tar.gz` | `e407d16986ad2420ee4dde0d2a8040f6c48ee9896e5b8f2fed8597a1bfcd2dc5` |
{.wide}

- **Gateway archives** contain a static `bin/pgetcd` binary built with Go `1.27.3`:
  ```bash
  CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -trimpath -ldflags "-s -w" -o pgetcd ./cmd/pgetcd
  ```
- **Extension archives** contain `lib/pg_etcd.so`, `pg_etcd.control`, and `pg_etcd--0.1.0.sql`, built on the target architecture inside `postgres:18.6` (Debian 13) with `make -C extension`. They require PostgreSQL 18 and `glibc` 2.38 or newer.
- Every archive includes `LICENSE`, `NOTICE`, and installation notes. No RPM, DEB, or OCI container image is published yet.

### Regression results {#regression}

Executed on a clean checkout of commit `7e43446` on 2026-11-08 (Linux amd64: PostgreSQL 18.6 container on Ubuntu 26.04, 32 cores; Linux arm64: `linux/arm64` container on Apple Silicon):

| Checklist item | Platform | Result | Notes |
| --- | --- | --- | --- |
| `go build ./cmd/...` | amd64, arm64 | Pass | |
| `go vet ./...` | amd64, arm64 | Pass | `0` findings |
| `go test ./...` | amd64, arm64 | Pass | `5,168 PASS / 0 FAIL / 49 SKIP` (skips require external integration fixtures) |
| Extension build and SQL suites | amd64, arm64 | Pass | `0` warnings; 12 P1 SQL suites, P2 KV output suite, and 1,001 persistent Tail calls |
| Watch and gateway race integration | amd64 | Pass | `88 PASS`, including wake and polling fallback cases |
| P1 mixed model audit (`100,000` calls) | amd64 | Pass | 2 mTLS gateways; `100,000` mixed KV calls, `30,011` Lease calls, `20,006` controls across 5,002 windows; `0` unknown outcomes; offline replay, SQL catalog check, and 2-stream Watch audit passed |
| Official etcd client probes | amd64 | `48 PASS / 2 FAIL` | `etcdctl` `3.6.15` and `3.7.2`: both failures are `endpoint health`; `clientv3` `3.6.15` and `3.7.2` Watch suites passed |
| Upstream `k8s.io/apiserver` storage probe | amd64 | Pass | `0.36.4` and `0.37.1` `etcd3` storage passed `65` tests each, including 1.37 `RangeStream` fallback |
| Primary switchover smoke | amd64 | Pass | Crash-stop primary, promote synchronous standby, restart gateway in `1.03 s`; `52/52` acknowledged writes preserved; identity unchanged |
| Archive install smoke | amd64, arm64 | Pass | All 4 archives installed in stock `postgres:18.6`, passed `CREATE EXTENSION`, readiness check, and read/write verification |
{.wide}

During the regression run, 16 Linux P3 tests requiring root or cgroups were isolated behind the `pgetcd_p3` build tag, and 3 Linux-only `go vet` warnings were fixed.

### Performance baseline {#performance}

Measured once on `v0.1.0-rc1` (commit `7e43446`, Linux amd64) using `benchmark` from etcd `v3.6.15` against two gateways and one PostgreSQL 18.6 primary with a same-host synchronous standby (`pool_size = 128` for 64-client runs):

| Test | Throughput (ops/s) | p50 | p99 |
| --- | --- | --- | --- |
| `Put` 256 B, 1 client | `591` | `1.6 ms` | `3.1 ms` |
| `Range` (linearizable), 1 client | `482` | `1.7 ms` | `3.1 ms` |
| `Put` 256 B, 64 clients | `535` | `76 ms` | `632 ms` |
| `Put` 8 KiB, 64 clients | `474` | `67 ms` | `662 ms` |
| `Range` (linearizable), 64 clients | `561` | `115 ms` | `125 ms` |
| `Txn` (4 puts), 64 clients | `357` | `174 ms` | `491 ms` |
| `LeaseKeepAlive`, 64 clients | `992` | `64 ms` | `71 ms` |
{.wide}

### Known issues {#known-issues}

`v0.1.0-rc1` has 8 recorded known issues, including readiness withdrawal when concurrent requests saturate `pool_size` (default `32`), `etcdctl endpoint health` failing on unimplemented `Maintenance.Alarm`, and `glibc` 2.38+ package requirements. See [Status — Known issues](/docs/etcd/status/#known-issues) for the full table and workarounds.

### Upgrade policy {#upgrade}

`v0.1.0-rc1` supports only a fresh schema `2` installation. In-place upgrade migration from earlier development checkpoints is not supported.

## Historical checkpoints {#history}

| Date | Candidate or checkpoint | Summary |
| --- | --- | --- |
| `2026-11-08` | `v0.1.0-rc1` (commit `250df4c`, regression `7e43446`) | First MVP release candidate under Design 0357; Linux amd64/arm64 tarballs and regression checklist completed |
| `2026-10-22` | `root-go1273-20261022` dependency upgrade | Upgraded root checkout to Go `1.27.3`, etcd API/client `3.7.2` (standard `google.golang.org/protobuf` bindings replacing `gogo`), gRPC `1.84.0`, protobuf `1.36.12`, and `grpc-gateway` `2.32.0` while keeping `pgx` `5.11.0`, SQL ABI `1`, and advertised `3.6.0` |
| `2026-10-11` – `2026-11-04` | P3 native runtime and kernel checkpoints | Research series on custom PG wire/TLS, Go runtime accounting, and Linux kernel SLUB accounting; frozen on 2026-11-08 as post-MVP research (see [Frozen native P3 line](/docs/etcd/design/native-line/)) |
| `2026-10-08` | Frozen single-primary checkpoint (`0.1.0-p1`) | Accepted P0 (17 feasibility items), P1 (22 groups, including the 1,000,000-call model/Watch audit), and P2 (20 groups, 8 MiB `p2-kv-response-v1` budget, Kubernetes `1.36.4` and `1.37.1` storage suites, and 446 / 462 selected conformance cases) |
{.wide}
