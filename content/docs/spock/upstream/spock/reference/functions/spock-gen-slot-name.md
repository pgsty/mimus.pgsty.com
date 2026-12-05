---
title: spock.gen_slot_name()
description: spock.spockgenslotname(dbname name, providernode name, subscription name)
weight: 200
upstream_source: pgedge-spock-20261121
upstream_link: https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/spock_functions/functions/spock_gen_slot_name.md
upstream_modified: true
upstream_ref: d05e2e2b6a82
source_kind: pinned-release-tag
type: docs
---

> The upstream Spock manual covers 6.0.0-beta.2 and includes 5.0 maintenance notes. For deployment, configuration and recovery on Mimus, use [Spock 5.0.15](/docs/spock/).

spock.spock_gen_slot_name()

## SYNOPSIS {#synopsis}

spock.spock_gen_slot_name(dbname name, provider_node name,
subscription name)

## RETURNS {#returns}

The generated replication slot name as a name type.

## DESCRIPTION {#description}

Generates a standardized replication slot name for a Spock subscription.

This function creates a consistent naming convention for replication slots
based on the database name, provider node name, and subscription name. The
generated name follows Spock's internal naming scheme to ensure uniqueness
and traceability.

This function that performs a calculation without accessing the
database or modifying any data. It can be used to predict what slot name
Spock will generate for a given subscription configuration.

## ARGUMENTS {#arguments}

**`dbname`**

The name of the database.

**`provider_node`**

The name of the provider node.

**`subscription`**

The name of the subscription.

## EXAMPLE {#example}

The following example executes the function; the database name is postgres,
the node name is n1, and the subscription name is sub_n2n1:

    postgres=# SELECT spock.spock_gen_slot_name('postgres', 'n1', 'sub_n2n1');
       spock_gen_slot_name
    --------------------------
     spk_postgres_n1_sub_n2n1
    (1 row)

---

[Upstream source](https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/spock_functions/functions/spock_gen_slot_name.md) · `d05e2e2b6a82` · Copyright (c) 2021–2026, pgEdge, Inc.; portions Copyright the PostgreSQL Global Development Group and The Regents of the University of California. [PostgreSQL License](/docs/spock/upstream/about/license/).

[PG.CENTER edition](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/pgedge/spock/reference/functions/spock-gen-slot-name.md)
