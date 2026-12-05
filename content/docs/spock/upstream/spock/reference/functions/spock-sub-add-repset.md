---
title: spock.sub_add_repset()
description: spock.subaddrepset (subscriptionname name, replicationset name)
weight: 200
upstream_source: pgedge-spock-20261121
upstream_link: https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/spock_functions/functions/spock_sub_add_repset.md
upstream_modified: true
upstream_ref: d05e2e2b6a82
source_kind: pinned-release-tag
type: docs
---

> The upstream Spock manual covers 6.0.0-beta.2 and includes 5.0 maintenance notes. For deployment, configuration and recovery on Mimus, use [Spock 5.0.15](/docs/spock/).

spock.sub_add_repset()

## SYNOPSIS {#synopsis}

spock.sub_add_repset (subscription_name name, replication_set name)

## RETURNS {#returns}

  - true if the replication set was successfully added.

  - Raises an ERROR if the subscription does not exist, the replication
    set is already attached, or the call has invalid parameters or
    insufficient privileges.

## DESCRIPTION {#description}

Adds a replication set to an existing subscription.

This function modifies a subscription to begin receiving changes from an
additional replication set on the provider node. The subscription will start
consuming events from the newly added replication set immediately.

This operation does not perform data synchronization. It only activates the
consumption of future events from the replication set. If you need to
synchronize existing data from the replication set, you must handle that
separately.

This function writes metadata into the Spock catalogs.

Returns NULL if any argument is NULL.

This command must be executed by a superuser.

## ARGUMENTS {#arguments}

**`subscription_name`**

The name of an existing subscription.

**`replication_set`**

The name of the replication set to add to the subscription.

## EXAMPLE {#example}

The following example adds a replication set named audit_only to a 
subscription named sub_n2_n1:

    postgres=# SELECT spock.sub_add_repset('sub_n2_n1', 'audit_only');
    -[ RECORD 1 ]--+--
    sub_add_repset | t

---

[Upstream source](https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/spock_functions/functions/spock_sub_add_repset.md) · `d05e2e2b6a82` · Copyright (c) 2021–2026, pgEdge, Inc.; portions Copyright the PostgreSQL Global Development Group and The Regents of the University of California. [PostgreSQL License](/docs/spock/upstream/about/license/).

[PG.CENTER edition](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/pgedge/spock/reference/functions/spock-sub-add-repset.md)
