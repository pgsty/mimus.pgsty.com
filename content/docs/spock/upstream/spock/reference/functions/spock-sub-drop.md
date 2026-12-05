---
title: spock.sub_drop()
description: spock.subdrop (subscriptionname name, ifexists boolean)
weight: 200
upstream_source: pgedge-spock-20261121
upstream_link: https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/spock_functions/functions/spock_sub_drop.md
upstream_modified: true
upstream_ref: d05e2e2b6a82
source_kind: pinned-release-tag
type: docs
---

> The upstream Spock manual covers 6.0.0-beta.2 and includes 5.0 maintenance notes. For deployment, configuration and recovery on Mimus, use [Spock 5.0.15](/docs/spock/).

spock.sub_drop()

## SYNOPSIS {#synopsis}

spock.sub_drop (subscription_name name, ifexists boolean)

## RETURNS {#returns}

The OID of the dropped subscription.

## DESCRIPTION {#description}

Disconnects and removes a subscription from the cluster.

This function terminates the replication connection for the specified
subscription and removes all associated metadata from the Spock catalogs. It
does not affect data that has already been replicated to the subscriber.

If ifexists is set to false (default), an error is raised when the specified
subscription does not exist. If ifexists is true, the function returns
successfully without error.

Returns NULL if any argument is NULL.

This command must be executed by a superuser.

## ARGUMENTS {#arguments}

**`subscription_name`**

The name of the existing subscription to remove.

**`ifexists`**

If true, do not raise an error when the subscription does not exist.
Default is false.

## EXAMPLE {#example}

    SELECT spock.sub_drop('sub_n2_n1');

    SELECT spock.sub_drop('sub_n2_n1', true);

---

[Upstream source](https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/spock_functions/functions/spock_sub_drop.md) · `d05e2e2b6a82` · Copyright (c) 2021–2026, pgEdge, Inc.; portions Copyright the PostgreSQL Global Development Group and The Regents of the University of California. [PostgreSQL License](/docs/spock/upstream/about/license/).

[PG.CENTER edition](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/pgedge/spock/reference/functions/spock-sub-drop.md)
