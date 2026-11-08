---
title: "Build from source"
description: "Toolchain, pinned versions and build commands."
weight: 30
icon: fa-solid fa-hammer
---

This page describes the `pgetcd` repository layout, pinned build dependencies, release build commands, and verification suites for `v0.1.0-rc2` (commit `81691bc`). To start a local development tenant after building, see [Quick start](/docs/etcd/quickstart/).

## Repository layout {#sources}

| Path | Responsibility |
| --- | --- |
| `cmd/pgetcd` | Gateway binary entry point (`--tenant-config`, `--version`, and internal test modes) |
| `internal/gateway`, `internal/watch` | etcd v3 gRPC service handlers, Watch session multiplexing, and bounded event delivery |
| `internal/pgstore`, `internal/pgprobe` | Certified SQL publication pool, transaction boundaries, and PostgreSQL state probes |
| `internal/tenant`, `internal/tenantservice`, `internal/transport` | Tenant JSON validation, readiness lifecycle, and mTLS listeners |
| `extension/pg_etcd.c`, `extension/pg_kvcore` | C/PGXS PostgreSQL extension, revision/Txn engine, `_tail_v2`, and Lease background workers |
| `versions.lock.json`, `go.mod`, `go.sum` | Pinned upstream reference versions and Go module checksums |
| `tests/`, `scripts/` | SQL suites, official client probes, Watch race tests, and historical gate checkers |
{.wide}

## Toolchain and pinned versions {#versions}

The root build (`v0.1.0-rc2`; dependencies upgraded on 2026-10-22 in `root-go1273-20261022`) requires the following versions:

| Component | Pinned version | Notes |
| --- | --- | --- |
| Go | `1.27.3` | Static gateway compilation (`CGO_ENABLED=0`) |
| PostgreSQL | `18.6` (`REL_18_6`) | Server headers (`postgresql-server-dev-18`) and `pg_config` for PGXS |
| etcd Go API and `clientv3` | `v3.7.2` | Uses standard `google.golang.org/protobuf` bindings |
| gRPC / protobuf | `v1.84.0` / `v1.36.12` | Upstream generated protobuf bindings are consumed directly; `protoc` is not required for builds |
| `pgx` | `v5.11.0` | PostgreSQL wire driver and connection pool |
| Reference servers (test only) | etcd `v3.6.15`, `v3.7.2`; Kubernetes `v1.36.4`, `v1.37.1` | Locked in `versions.lock.json` for differential and storage probes |
{.wide}

## Build commands {#build}

### Gateway (`pgetcd`) {#build-gateway}

Build a development binary for the local host:

```bash
go build -o .cache/docs-dev/pgetcd ./cmd/pgetcd
```

Build a reproducible static Linux binary (used for the `v0.1.0-rc1` and `v0.1.0-rc2` archives on `amd64` and `arm64`):

```bash
CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -trimpath -ldflags "-s -w" -o pgetcd ./cmd/pgetcd
CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build -trimpath -ldflags "-s -w" -o pgetcd ./cmd/pgetcd
```

### PostgreSQL extension (`pg_etcd`) {#build-extension}

Compile and install the C/PGXS extension against your target PostgreSQL 18 installation:

```bash
make -C extension PG_CONFIG=/path/to/postgresql/bin/pg_config
make -C extension PG_CONFIG=/path/to/postgresql/bin/pg_config install
```

This installs `lib/pg_etcd.so`, `share/extension/pg_etcd.control`, and `share/extension/pg_etcd--0.1.0.sql`. To build inside a clean Debian 13 container (`postgres:18.6`), install `build-essential` and `postgresql-server-dev-18` first and run `make -C extension`. Note that binaries compiled on Debian 13 require `glibc` 2.38 or newer; compile directly on the target distribution when targeting EL8/EL9, Debian 12, or Ubuntu 22.04.

## Verification commands {#verification}

| Command | Scope |
| --- | --- |
| `go build ./cmd/...` | Compile gateway and helper commands |
| `go vet ./...` | Static analysis across all non-isolated packages (`0` findings in `v0.1.0-rc2`, commit `81691bc`) |
| `go test ./...` | Unit and package tests (`5,176 PASS / 0 FAIL / 49 SKIP` in `v0.1.0-rc2`, commit `81691bc`, Linux amd64; integration tests without active fixtures skip cleanly) |
| `make -C extension PG_CONFIG=...` | Compile `pg_etcd.so` with zero warnings |
| `python3 tests/sql/run-p1-native.py` | Spin up an isolated temporary PostgreSQL cluster and run the SQL ABI test suites |
| `python3 tests/sql/run-p1-multidb.py` | Verify 8-database Lease worker supervision and tenant isolation on a temporary cluster |
{.wide}

> [!NOTE]
> The repository also contains `make p0-gate`, `make p1-gate`, and `make p2-gate` targets that audit archived evidence from the 2026-10-08 frozen candidate, as well as P3 native/cgroup tests isolated behind `-tags pgetcd_p3`. For `v0.1.0-rcN`, follow the lean release regression checklist described in [Status](/docs/etcd/status/#regression).
