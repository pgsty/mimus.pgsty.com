---
title: "Version and verification"
description: "Mainline integration, platform-specific tests and formal release status as of 2 December 2026."
weight: 20
aliases: ["/docs/intro/roadmap/"]
---

## What was verified {#verified}

| Scope | Result |
| --- | --- |
| Source | All nine patches are on main. The current 401 tree adds a header fix for generating pgrx bindings to the earlier four-component tree. [Current source identities](/docs/patches/base/#version) |
| Rocky Linux 10.3 x86-64, GCC 14.3.1 | Each cumulative patch built, installed, initialized a cluster and ran a SQL read/write check. The four-component tree before the header fix passed 245 core regression tests. |
| Two-node research test on the preceding four-component tree | Bidirectional MySQL/TDS writes through Spock on an encrypted table. Separate tests covered subscriber catch-up, conflict resolution and point-in-time recovery with plaintext and encrypted WAL. |
| Current 401 extension SDK, Rocky Linux 10.3 x86-64 | Against the rebuilt target headers, the pgrx 0.20.1 PG19 suite passed 790 tests, with 0 failures and 3 upstream-default skips. |
| Ubuntu arm64 | An earlier candidate passed core regression in six configurations. Its results predate the current Spock integration. |

## Choosing this revision {#release}

As of 2 December 2026 the integrated source is available for evaluation. Formal x86-64 qualification against release artifacts and release tagging are outstanding. Plan a trial with your own drivers, schema and backup chain before adopting any feature. Citus and TimescaleDB are outside the supported configuration, including when `pg_tde` is disabled. [Backup and recovery](/docs/tde/recovery/) · [Spock failover boundaries](/docs/spock/recovery/)
