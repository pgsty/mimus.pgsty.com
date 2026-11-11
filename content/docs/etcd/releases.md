---
title: "Releases"
description: "The release candidate and the acceptance checkpoints before it."
weight: 90
icon: fa-solid fa-tag
---

`pgetcd` has not made a public release. The records below bind every test result and artifact hash to the exact source candidate, platform, and date that produced it.

## Release policy and identifiers {#policy}

Each candidate record specifies its source commit, artifact SHA-256 digests, test platform, and verification scope. A result from an earlier checkpoint does not certify modified source bytes, and a local tag or tarball build does not constitute a public release.

| Identifier | Value in `v0.1.0-rc2` | Meaning |
| --- | --- | --- |
| Gateway product version | `0.1.0` | Reported by `pgetcd --version` and diagnostics `/version` (earlier P1/P2 checkpoints used `0.1.0-p1`) |
| Extension version | `0.1.0` | Installed by `pg_etcd.control` and `pg_etcd--0.1.0.sql` |
| SQL ABI / schema | `1` / `2` | Checked by the gateway via `SELECT etcd._abi()` before opening listeners |
| Advertised `Status.Version` | `3.6.0` | Used for `clientv3` and Kubernetes feature detection; does not claim full etcd 3.6 RPC coverage |
{.wide}

## v0.1.0-rc2 (2026-11-08) {#v0-1-0-rc2}

`v0.1.0-rc2` is a local Git tag on commit `81691bc` (branch `main`); the verification ran on that commit. It replaces `v0.1.0-rc1`. The repository has no remote; neither the tag nor the archives are published. An earlier local rc2 tag on `feead4d`, with only the first readiness fix, was never pushed and was replaced the same day.

### Changes since rc1 {#rc2-changes}

- **Readiness under load** (commits `fad4d2f`, `db0577b`): the readiness check uses a reserved slot that only the readiness monitor uses. Client requests that find every publication slot busy wait up to 5 s instead of failing at once; no SQL starts while they wait. The number of slots and connections is unchanged. The gateway logs each readiness change.
- **`Maintenance.Alarm`** (commit `81691bc`): the list query returns an empty list under a certified header, so `etcdctl endpoint health` reports healthy. Activation and deactivation return `Unimplemented`.

### Artifacts {#rc2-artifacts}

| Archive | SHA-256 |
| --- | --- |
| `pgetcd-0.1.0-linux-amd64.tar.gz` | `5353e1dec969a24bf0e620ac5b38aa155c8b9bb69dd9ed1efcbd9b27d167a3c8` |
| `pgetcd-0.1.0-linux-arm64.tar.gz` | `c8715c4e5f0f1474546e04ba6d2dc49112f1501b1934b11c3675b8c57e99cc84` |
| `pg_etcd-0.1.0-pg18-linux-amd64.tar.gz` | `3b7686da13211898de044b04fd38e1a4ca96be443b8039116f559756b10d9b07` |
| `pg_etcd-0.1.0-pg18-linux-arm64.tar.gz` | `caae1311fd9e55b1356d003140b92b7a9d85001b249eb5cc68e2cb150c196a64` |
{.wide}

Contents, build commands and the `glibc` 2.38 requirement are the same as for [rc1](#artifacts). The extension source has not changed since rc1.

### Verification results {#rc2-regression}

The lean checklist of the [MVP goal](/docs/etcd/design/mvp-goal/#checklist) ran on 2026-11-08 on a clean checkout of `81691bc` (Linux amd64, PostgreSQL 18.6 container, default `pool_size = 32`): Go build, vet and `5,176 PASS / 0 FAIL / 49 SKIP` tests; extension SQL suites; `89 PASS` Watch and gateway race integration; `etcdctl` probes `50 PASS / 0 FAIL`; a few-minute concurrency test at 64 and 128 clients with `0` refused requests and `0` readiness withdrawals; the primary switchover smoke; and the archive install smoke on amd64 and arm64. The P1 audit was not repeated and Kubernetes conformance is outside the MVP verification scope. [Status](/docs/etcd/status/#regression) has the table, the performance numbers and the known issues.

## v0.1.0-rc1 (2026-11-08) {#v0-1-0-rc1}

> [!NOTE]
> Superseded by [v0.1.0-rc2](#v0-1-0-rc2), which fixes known issues 1 and 2 below.

`v0.1.0-rc1` is a local Git tag on commit `250df4c` (`mvp/v0.1` branch). The release regression ran on commit `7e43446`; commit `250df4c` changes only `README.md`. Neither the tag nor the binary archives have been pushed or published. The `mvp/v0.1` branch has since been renamed `main`.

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

`v0.1.0-rc1` had 8 recorded known issues. The first two, readiness withdrawal when concurrent requests filled `pool_size` (default `32`) and `etcdctl endpoint health` failing on the unimplemented `Maintenance.Alarm`, are fixed in rc2. The others, such as the `glibc` 2.38+ package requirement, carry over; [Status](/docs/etcd/status/#known-issues) lists the current rc2 issues.

### Upgrade policy {#upgrade}

`v0.1.0-rc1` and `v0.1.0-rc2` support only a fresh schema `2` installation; they share the schema, SQL ABI and extension, so moving from rc1 to rc2 replaces only the gateway binary. In-place upgrade migration from earlier development checkpoints is not supported.

## Historical checkpoints {#history}

| Date | Candidate or checkpoint | Summary |
| --- | --- | --- |
| `2026-11-08` | `v0.1.0-rc2` (commit `81691bc`) | Readiness under load fixed, `Alarm` list query added; lean verification under the MVP goal |
| `2026-11-08` | `v0.1.0-rc1` (commit `250df4c`, regression `7e43446`) | First MVP release candidate under Design 0357; Linux amd64/arm64 tarballs and regression checklist completed |
| `2026-11-11` | Unreleased root dependency refresh | Go `1.27.4`, etcd API/client `v3.7.3`, gRPC `v1.85.0`, `pgx` `v5.12.0` and selected supporting modules; build, test and vet passed on macOS arm64; no tag or archives |
| `2026-10-22` | `root-go1273-20261022` dependency upgrade | Upgraded root checkout to Go `1.27.3`, etcd API/client `3.7.2` (standard `google.golang.org/protobuf` bindings replacing `gogo`), gRPC `1.84.0`, protobuf `1.36.12`, and `grpc-gateway` `2.32.0` while keeping `pgx` `5.11.0`, SQL ABI `1`, and advertised `3.6.0` |
| `2026-10-11` – `2026-11-04` | P3 native runtime and kernel checkpoints | Research series on custom PG wire/TLS, Go runtime accounting, and Linux kernel SLUB accounting; frozen on 2026-11-08 as post-MVP research (see [Frozen native P3 line](/docs/etcd/design/native-line/)) |
| `2026-10-08` | Frozen single-primary checkpoint (`0.1.0-p1`) | Accepted P0 (17 feasibility items), P1 (22 groups, including the 1,000,000-call model/Watch audit), and P2 (20 groups, 8 MiB `p2-kv-response-v1` budget, Kubernetes `1.36.4` and `1.37.1` storage suites, and 446 / 462 selected conformance cases) |
{.wide}
