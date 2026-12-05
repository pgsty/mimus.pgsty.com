---
title: Adding a Node to a Replicating Cluster
description: 'There are several tools and scripts you can use to add a node to a cluster; the way that you choose
  should depend on the use and state of your cluster:'
weight: 70
upstream_source: pgedge-spock-20261121
upstream_link: https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/modify/index.md
upstream_modified: true
upstream_ref: d05e2e2b6a82
source_kind: pinned-release-tag
linkTitle: Changing the cluster
icon: fa-solid fa-book-open
type: docs
---

> The upstream Spock manual covers 6.0.0-beta.2 and includes 5.0 maintenance notes. For deployment, configuration and recovery on Mimus, use [Spock 5.0.15](/docs/spock/).

There are several tools and scripts you can use to add a node to a cluster; the way that you choose should depend on the use and state of your cluster:

* **Use Z0DAN to Add or Remove a Node with Zero Downtime**

[Z0DAN](/docs/spock/upstream/spock/modify/zodan/) is a spock utility that provides scripts that you can use to seamlessly add or remove a node from your cluster with zero downtime.

* **Use pgBackRest to Add a Node to a Replicating Cluster with Minimal Downtime**

[pgBackRest](/docs/spock/upstream/spock/modify/add-node-pgbackrest/) is an open-source tool that you can use to add a node to a replicating cluster with minimal interruption.

---

[Upstream source](https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/modify/index.md) · `d05e2e2b6a82` · Copyright (c) 2021–2026, pgEdge, Inc.; portions Copyright the PostgreSQL Global Development Group and The Regents of the University of California. [PostgreSQL License](/docs/spock/upstream/about/license/).

[PG.CENTER edition](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/pgedge/spock/modify/_index.md)
