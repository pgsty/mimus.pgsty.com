---
title: spock.sub_resync_table
description: The spock.subresynctable() function resynchronizes one existing table.
weight: 200
upstream_source: pgedge-spock-20261121
upstream_link: https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/spock_functions/functions/spock_sub_resync_table.md
upstream_modified: true
upstream_ref: d05e2e2b6a82
source_kind: pinned-release-tag
type: docs
---

> The upstream Spock manual covers 6.0.0-beta.2 and includes 5.0 maintenance notes. For deployment, configuration and recovery on Mimus, use [Spock 5.0.15](/docs/spock/).

The `spock.sub_resync_table()` function resynchronizes one existing table.

## Synopsis {#synopsis}

```sql
spock.sub_resync_table(subscription_name name, relation regclass, truncate boolean DEFAULT true)
```

## Description {#description}

The `spock.sub_resync_table()` function resynchronizes one existing table.

After the resynchronization is scheduled, the function compares the cached
`spock.node` row of the subscription's provider with the provider's own row.
If they differ, it raises a `WARNING` that suggests
[`spock.node_refresh_info()`](/docs/spock/upstream/spock/reference/functions/spock-node-refresh-info/). The check does not
change `spock.node`, and a provider that cannot be reached for the check
produces a `WARNING` without failing the resynchronization.

## Arguments {#arguments}

The function accepts the following arguments:

- `subscription_name` - The name of an existing subscription.
- `relation` - The name of an existing table, optionally schema qualified.
- `truncate` - Truncate the table before synchronization; the default value is
  `true`. Omitting the argument truncates the target table. Pass `false` to keep
  existing rows. In that case, conflicting incoming rows can cause errors.

## Example {#example}

In the following example, the `spock.sub_resync_table()` function 
resynchronizes a table named `public.users` for a subscription named
`sub_n1_n2`:

```sql
SELECT spock.sub_resync_table('sub_n1_n2', 'public.users');
 sub_resync_table
------------------
 t
(1 row)
```

---

[Upstream source](https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/spock_functions/functions/spock_sub_resync_table.md) · `d05e2e2b6a82` · Copyright (c) 2021–2026, pgEdge, Inc.; portions Copyright the PostgreSQL Global Development Group and The Regents of the University of California. [PostgreSQL License](/docs/spock/upstream/about/license/).

[PG.CENTER edition](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/pgedge/spock/reference/functions/spock-sub-resync-table.md)
