---
title: pgEdge · Spock
description: Set up bidirectional logical replication with Spock 5.0.15 and understand its recovery boundary.
weight: 40
icon: fa-solid fa-arrows-rotate
menus:
  main:
    identifier: docs-spock
    parent: docs
    weight: 40
    params:
      icon: fa-solid fa-arrows-rotate
---

Spock 5.0.15 replicates selected tables between writable PostgreSQL databases. Each node can commit locally and receive the other node’s changes asynchronously. Plan how to identify rows, arbitrate concurrent writes and recover each node before you put a table in a replication set.

1. [Create two nodes and two subscriptions](/docs/spock/two-nodes/). Start with one copy of the initial data.
2. [Choose a conflict policy and monitor apply](/docs/spock/operations/). Check both directions.
3. [Prepare standbys, PITR and rollback](/docs/spock/recovery/). Some conflict resolutions generate WAL that older kernels cannot replay.

The integrated replication component is Spock. The Mimus tests exercised two nodes, including encrypted tables and access through the MySQL and TDS clients. Deployment automation, routing and other pgEdge products require their own evaluation. [200 / 201 kernel changes](/docs/patches/spock/) · [Upstream Spock](https://github.com/pgEdge/spock)

## pgEdge extension manuals {#upstream}

The [PG.CENTER collection](/docs/spock/upstream/) covers four extensions. The r4 image uses Spock 5.0.15 at `e710faa6fe21`. It also includes LOLOR 1.2.3 and Snowflake 2.6.1. Use the three Mimus guides above to operate that version.

| Manual | Upstream reference | Purpose |
| --- | --- | --- |
| [Spock](/docs/spock/upstream/spock/) | 6.0.0-beta.2 plus 5.0 maintenance notes | Multi-master replication, conflicts, SQL API |
| [LOLOR](/docs/spock/upstream/lolor/) | 1.3.0 development snapshot | Logical replication of large objects |
| [SafeSession](/docs/spock/upstream/safesession/) | 1.1 | Enforce read-only sessions by role |
| [Snowflake](/docs/spock/upstream/snowflake/) | 2.6.1 | Generate distributed 64-bit identifiers |
