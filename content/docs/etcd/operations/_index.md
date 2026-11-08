---
title: "Operations"
description: "Monitor, troubleshoot and build pgetcd."
weight: 60
icon: fa-solid fa-gears
---

Operational guides for running, diagnosing, and building `pgetcd` and `pg_etcd`:

- [Monitoring](/docs/etcd/operations/monitoring/) — Diagnostics HTTPS endpoints (`/livez`, `/readyz`, `/health`, `/version`, `/metrics`), Prometheus gauges, graceful shutdown, and single-primary switchover rules.
- [Troubleshooting](/docs/etcd/operations/troubleshooting/) — Startup, mTLS, readiness, capacity, and unknown-`COMMIT` recovery procedures, plus workarounds for `v0.1.0-rc1` known issues.
- [Build from source](/docs/etcd/operations/build/) — Repository layout, pinned toolchain and dependencies, build commands, and verification suites.
