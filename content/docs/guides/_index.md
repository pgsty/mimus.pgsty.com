---
title: How-to Guides
linkTitle: How-to Guides
description: Task-oriented operational playbooks for instance planning, client authentication, backups, extensions, and replication failover.
weight: 20
icon: fa-solid fa-screwdriver-wrench
cascade:
  theme_color: '#245f94'
  theme_color_dark: '#7eb6eb'
---

Use these task-oriented guides when planning deployments, configuring authentication, rehearsing backups, building extensions, or operating active-active clusters.

- [Instance profiles, ports and authentication](/docs/guides/instance-planning/) — Select your listener profile, assign non-colliding ports, and verify native and compatibility authentication.
- [Backup, restore and encrypted recovery](/docs/guides/backup-and-recovery/) — Run physical backups, preserve historical encryption keys, restore DocumentDB archives, and stay within WAL limits.
- [Build extensions, run REPACK and validate workloads](/docs/guides/extensions/) — Compile C and Rust (`pgrx`) modules against Mimus `pg_config`, reorganize encrypted tables safely, and test client SQL.
- [Conflict resolution and standby failover](/docs/guides/failover-and-conflicts/) — Configure deterministic conflict rules, monitor Spock replication lag, and rehearse physical standby promotion.
{.cards}
