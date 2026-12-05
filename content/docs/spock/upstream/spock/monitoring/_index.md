---
title: Monitoring the Configuration and Health of Your Cluster
description: 'The Spock extension provides several ways you can monitor data health in your Postgres cluster:'
weight: 80
upstream_source: pgedge-spock-20261121
upstream_link: https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/monitoring/index.md
upstream_modified: true
upstream_ref: d05e2e2b6a82
source_kind: pinned-release-tag
linkTitle: Monitoring
icon: fa-solid fa-book-open
type: docs
---

> The upstream Spock manual covers 6.0.0-beta.2 and includes 5.0 maintenance notes. For deployment, configuration and recovery on Mimus, use [Spock 5.0.15](/docs/spock/).

The Spock extension provides several ways you can monitor data health in your Postgres cluster:

* You can [query informational tables](/docs/spock/upstream/spock/monitoring/spock-info/) in the `spock` schema to review information about your cluster configuration and status.
* The [status views](/docs/spock/upstream/spock/monitoring/node-monitoring/) `spock.node_status`, `spock.subscription_status`, `spock.worker_status`, `spock.slot_status` and `spock.events` give a complete picture of a node without reading the server log.
* The Spock extension's [Lag Tracking](/docs/spock/upstream/spock/monitoring/lag-tracking/) utility allows you to review node-specific metrics for replication lag.
* Use Spock's [Sync Event](/docs/spock/upstream/spock/monitoring/spock-sync-event/) utility to watch for a specific transaction to replicate.
* Use the [ACE (Active Consistency Engine)](https://docs.pgedge.com/platform/ace) to evaluate cluster health.

---

[Upstream source](https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/monitoring/index.md) · `d05e2e2b6a82` · Copyright (c) 2021–2026, pgEdge, Inc.; portions Copyright the PostgreSQL Global Development Group and The Regents of the University of California. [PostgreSQL License](/docs/spock/upstream/about/license/).

[PG.CENTER edition](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/pgedge/spock/monitoring/_index.md)
