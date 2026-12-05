---
title: "Conflicts, monitoring and catch-up"
description: "Choose how concurrent writes converge and diagnose a stalled subscription."
weight: 20
---

## Design for concurrent writers {#conflicts}

With `last_update_wins` and commit-timestamp tracking, a conflicting ordinary value follows the newer commit timestamp. Synchronize the node clocks. A later timestamp can discard a business change. Assign writers disjoint keys when possible and use a non-deferrable primary key for updates and deletes. Two independent sequences can allocate the same ID. Additional unique constraints can also reject an incoming row.

The `balance` column in the [example](/docs/spock/two-nodes/) logs its previous value. Delta Apply combines the remote change with the current local balance. In the two-node test, both sides started at 100 and committed increments of 7 and 13 while disconnected from apply. Both finished at 120. Ordinary text columns retained the winning writer’s value. Choose this policy for additive quantities. Test domain constraints such as overdraft limits separately. [Spock conflict handling](https://github.com/pgEdge/spock/blob/v5.0.15/docs/conflicts.md)

## Observe each direction {#monitor}

```sql
SELECT subscription_name, status FROM spock.sub_show_status();
SELECT slot_name, active, confirmed_flush_lsn,
       pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained
FROM pg_replication_slots WHERE plugin = 'spock_output';
SELECT relname, conflict_type, conflict_resolution, local_timestamp, remote_timestamp
FROM spock.resolutions ORDER BY id DESC LIMIT 10;
SELECT count(*) FROM spock.exception_log;
```

A subscription reports its receiver state; the provider slot shows whether a consumer is attached and how much WAL is being retained. Compare successive LSNs while generating known writes. Use `spock.resolutions` (with `save_resolutions` on) to inspect resolved conflicts and the exception log and server log to investigate apply errors. Verify the row values on both databases.

A subscriber in the integration test stopped, restarted and caught up from retained WAL. If progress stalls, check connectivity, receiver logs, slot validity, schema equality and available disk space. Preserve a needed slot while diagnosing it. An invalidated slot or missing WAL may require a new consistent copy of the data. Coordinate the authoritative copy and reconcile writes on both sides before reseeding.

## Schema changes {#ddl}

This setup uses matching, manually created objects with automatic DDL replication off. Pause writes on both nodes, let subscriptions catch up and coordinate schema changes. Temporary and unlogged tables are outside the replication set. Evaluate dialect-specific DDL, sequence allocation and multi-subscription recovery in the application’s own rehearsal. [Spock limitations](https://github.com/pgEdge/spock/blob/v5.0.15/docs/limitations.md)

The upstream 6.0 manual introduces `spock.node_report()` and `spock.event_history_size`. The 5.0.15 extension sources used by Mimus do not define either interface. Use `spock.sub_show_status()` and the replication-slot queries above on this build. [Upstream 6.0 monitoring changes](/docs/spock/upstream/spock/spock-release-notes/#node-monitoring)
