---
title: spock.xact_commit_timestamp_origin()
description: spock.xactcommittimestamporigin (xid xid, OUT timestamp timestamptz, OUT roident oid)
weight: 200
upstream_source: pgedge-spock-20261121
upstream_link: https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/spock_functions/functions/spock_xact_commit_timestamp_origin.md
upstream_modified: true
upstream_ref: d05e2e2b6a82
source_kind: pinned-release-tag
type: docs
---

> The upstream Spock manual covers 6.0.0-beta.2 and includes 5.0 maintenance notes. For deployment, configuration and recovery on Mimus, use [Spock 5.0.15](/docs/spock/).

spock.xact_commit_timestamp_origin()

## SYNOPSIS {#synopsis}

spock.xact_commit_timestamp_origin (xid xid, OUT timestamp timestamptz,
OUT roident oid)

## RETURNS {#returns}

A record containing transaction commit information:

  - timestamp is the commit timestamp of the transaction.
  - roident is the replication origin identifier of the transaction.

## DESCRIPTION {#description}

Returns the commit timestamp and replication origin identifier for a given
transaction ID.

This function queries PostgreSQL's commit timestamp tracking system to
retrieve when a specific transaction was committed and which replication
origin it came from. The replication origin identifies the source node
in a multi-node replication topology, allowing you to trace where
changes originated.

The commit timestamp tracking feature (track_commit_timestamp) must be
enabled in PostgreSQL for this function to return meaningful results.
If commit timestamp tracking is disabled, the function may return NULL
or raise an error.

The replication origin identifier (roident) will be `0` for transactions
committed locally on this node (i.e., not replicated in from another node).
For replicated transactions, it identifies the origin node from which the
changes were received. A `NULL` result for the timestamp or origin means the
origin metadata is unavailable or unknown (for example, because
`track_commit_timestamp` was not enabled at the time of the commit) — `NULL`
is distinct from `0` and does not indicate a local change.

This is a read-only query function that does not modify any data.

## ARGUMENTS {#arguments}

**`xid`**

The transaction ID to query.

## EXAMPLE {#example}

    SELECT * FROM spock.xact_commit_timestamp_origin('12345'::xid);

---

[Upstream source](https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/spock_functions/functions/spock_xact_commit_timestamp_origin.md) · `d05e2e2b6a82` · Copyright (c) 2021–2026, pgEdge, Inc.; portions Copyright the PostgreSQL Global Development Group and The Regents of the University of California. [PostgreSQL License](/docs/spock/upstream/about/license/).

[PG.CENTER edition](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/pgedge/spock/reference/functions/spock-xact-commit-timestamp-origin.md)
