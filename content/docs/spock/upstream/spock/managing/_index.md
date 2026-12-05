---
title: Managing a Spock Installation
description: 'The Spock extension is a powerful addition to any PostgreSQL installation; management features of
  the Spock extension allow you to seamlessly:'
weight: 60
upstream_source: pgedge-spock-20261121
upstream_link: https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/managing/index.md
upstream_modified: true
upstream_ref: d05e2e2b6a82
source_kind: pinned-release-tag
linkTitle: Managing replication
icon: fa-solid fa-book-open
type: docs
---

> The upstream Spock manual covers 6.0.0-beta.2 and includes 5.0 maintenance notes. For deployment, configuration and recovery on Mimus, use [Spock 5.0.15](/docs/spock/).

The Spock extension is a powerful addition to any PostgreSQL installation; management features of the Spock extension allow you to seamlessly:

* [replicate partitioned tables](/docs/spock/upstream/spock/managing/partition-mgmt/).
* create logical [row-based data filters](/docs/spock/upstream/spock/managing/filtering/).
* set a cluster to [READ-ONLY mode](/docs/spock/upstream/spock/managing/read-only/); this restricts non-superusers to read-only operations, while superusers can still perform both read and write operations.
* use a [trigger](/docs/spock/upstream/spock/managing/repset-trigger/) to manage replication set membership.
* use [Snowflake sequences](/docs/spock/upstream/spock/managing/snowflake/) for sequence management in a distributed cluster.
* use [the Lolor extension](/docs/spock/upstream/spock/managing/lolor/) to replicate large objects.
* enable [automatic DDL replication](/docs/spock/upstream/spock/managing/spock-autoddl/).

---

[Upstream source](https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/managing/index.md) · `d05e2e2b6a82` · Copyright (c) 2021–2026, pgEdge, Inc.; portions Copyright the PostgreSQL Global Development Group and The Regents of the University of California. [PostgreSQL License](/docs/spock/upstream/about/license/).

[PG.CENTER edition](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/pgedge/spock/managing/_index.md)
