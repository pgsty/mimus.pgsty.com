---
title: "Design"
description: "The decisions that define pgetcd, condensed from its design records."
weight: 100
icon: fa-solid fa-compass-drafting
---

pgetcd's companion repository accumulated 357 dated design and implementation records during development. This section condenses the architectural decisions that govern the current codebase and separates the active MVP scope from post-MVP roadmap and frozen research work.

## Current goal and review {#mvp-goal}

- **[Status review, 2026-11-08](/docs/etcd/design/review-2026-11-08/)** — Where the project stood before the MVP decision: code almost untracked, P3 drifted into kernel accounting, and why the work did not converge; with the outcome up to `v0.1.0-rc2`.
- **[MVP goal (v0.1.0)](/docs/etcd/design/mvp-goal/)** — Approved on 2026-11-08: the `v0.1.0-rcN` release candidate is the only completion condition, with the single-primary scope, the lean release checklist and the rule that verification stays proportionate to an MVP. The current candidate is `v0.1.0-rc2` (commit `81691bc`).
{.cards}

## Core architecture decisions {#core}

- **[PostgreSQL as the authority](/docs/etcd/design/postgresql-authority/)** — Why revisions, transactions, Leases, and event history live in logged PostgreSQL tables under a single meta-row lock rather than sequences or gateway caches (Design 0005).
- **[Certified publication](/docs/etcd/design/certified-publication/)** — Why read requests write a WAL barrier, why responses wait for synchronous `COMMIT`, and why unknown commits are never replayed (Design 0006).
- **[Lease, Watch and history](/docs/etcd/design/lease-watch-history/)** — Why Lease deadlines rebuild with a full TTL on restart, why `NOTIFY` is only a wake hint, and how anchor generations support atomic compaction (Design 0007).
- **[Runtime boundary](/docs/etcd/design/runtime-boundary/)** — Why `pgetcd`, `pgsilo`, and `pgredis` keep separate gateway processes and extensions until shared runtime integration is built (Design 0004).
{.cards}

## Post-MVP roadmap and research {#roadmap}

- **[High availability roadmap](/docs/etcd/design/ha-roadmap/)** — Target 3-node synchronous replication topology, primary fencing requirements, and single-container fault-injection findings (Design 0028, Design 0119).
- **[Recovery design](/docs/etcd/design/recovery/)** — Point-in-time recovery protocol rebasing (`pgetcd-restore`) and per-gateway publication revision journals (Design 0029, Design 0030).
- **[The frozen native line](/docs/etcd/design/native-line/)** — Summary of the 340+ records exploring custom wire stacks, Go runtime accounting, and the Linux shared-kernel accounting boundary (Design 0119, Design 0320, Design 0357).
{.cards}
