---
title: "Version and verification"
description: "Product acceptance on Debian 13 amd64, upstream test results and release status as of 5 December 2026."
weight: 20
aliases: ["/docs/intro/roadmap/"]
---

## What was verified {#verified}

The `19.0.1-r4` candidate passed product acceptance on **Debian 13 amd64**. Its OCI image index is `sha256:db9e09fa1c9294f406a53964a6b57c2543f5277743b54b15f509a5448447deae`. [Frozen source identities](/docs/patches/base/#version)

| Scope | Result |
| --- | --- |
| Debian 13 amd64 candidate image | 31/31 product checks, 97/97 preload and installation orders across 12 supported combinations, and 7/7 Spock checks. The release precheck passed with zero waivers. |
| Kernel and backup | All 245 core tests passed on ordinary heap and again on forced `tde_heap`. All 12 physical backups across the candidate and assertion builds passed independent restore and offline page checks. |
| Native kernel | `check-world` passed on Debian 13 amd64 and Ubuntu 26.04 amd64 and arm64. All 36 plain data-directory handoff checks passed. Ubuntu coverage applies to the frozen kernel. |

Four upstream suites returned nonzero exit codes. The failures match the reviewed baselines.

| Upstream suite | Exit code | Result |
| --- | ---: | --- |
| Percona global TDE `installcheck-world` | 2 | 622 SQL and isolation checks passed. TAP had 31 passing groups, 7 failures and 2 with no tests. Failures include ordinary-tool expectations and operations refused on encrypted sources. |
| pg_tde Meson | 4 | 39 passed, 4 failed, 3 skipped. Two tests lacked Perl dependencies, one differed in Unicode alignment and one expected a physical upgrade of an encrypted cluster. |
| pg_tde Meson with live key services | 1 | 43 passed, 1 failed, 2 skipped. The remaining test expected a physical upgrade that Mimus refuses. |
| Spock SQL | 2 | 32/34 passed. `matview` and `autoddl` differed in the order of `DROP CASCADE` notices. The separate TAP run passed 30 groups with 663 assertions, with one PG17-only group skipped. |

Earlier validation on Rocky Linux 10.3 x86-64 with GCC 14.3.1 built and exercised all nine cumulative patches. The four-component tree passed 245 core tests before the pgrx header fix. With that fix, pgrx 0.20.1 passed 790 PG19 tests with 3 upstream-default skips. The earlier two-node study exercised bidirectional MySQL/TDS writes on an encrypted table, subscriber catch-up, conflict resolution and point-in-time recovery with plaintext and encrypted WAL. An earlier Ubuntu arm64 candidate passed core regression in six configurations before Spock integration.

## Choosing this revision {#release}

As of 5 December 2026 the Debian 13 amd64 candidate can proceed to signing. The source branches are pending upload, and the official Git tag and image publication are pending. Plan a trial with your own drivers, schema and backup chain before adopting any feature. Citus and TimescaleDB are outside the supported configuration, including when `pg_tde` is disabled. With encrypted WAL, r4 excludes cascading physical replication and a restarted standby receiving WAL again from the start of a segment (RISK-36). [Backup and recovery](/docs/tde/recovery/) · [Spock failover boundaries](/docs/spock/recovery/)
