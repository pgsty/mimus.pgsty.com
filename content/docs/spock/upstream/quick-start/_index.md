---
title: Quick start
description: A reading path for a two-node Spock cluster.
weight: 5
icon: fa-solid fa-rocket
upstream_source: pgedge
upstream_link: https://github.com/pgEdge/spock/tree/4ac1aec2f0807dc7ee806ab99a6e99a4556186df
type: docs
---

> The upstream Spock manual covers 6.0.0-beta.2 and includes 5.0 maintenance notes. For deployment, configuration and recovery on Mimus, use [Spock 5.0.15](/docs/spock/).

Read the installation prerequisites, then follow the complete two-node procedure. Spock requires PostgreSQL server patches, compatible table definitions, and authenticated connections between nodes.

![Two PostgreSQL nodes accept reads and writes, with asynchronous bidirectional Spock replication.](/docs/spock/upstream/assets/images/replication-light.svg)
{width="600" height="388" caption="Two-node replication. Commits complete locally; visibility on the other node depends on replication lag."}

- [Installation prerequisites](/docs/spock/upstream/spock/installation/)
- [End-to-end installation](/docs/spock/upstream/spock/getting-started/)
- [Two-node procedure](/docs/spock/upstream/spock/two-node/)
- [Resource sizing](/docs/spock/upstream/spock/sizing/)
- [Conflict types](/docs/spock/upstream/spock/conflicts/)
- [Limitations](/docs/spock/upstream/spock/limitations/)
{.cards}

[PG.CENTER edition](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/pgedge/quick-start/_index.md) · [Upstream source](https://github.com/pgEdge/spock/tree/4ac1aec2f0807dc7ee806ab99a6e99a4556186df)
