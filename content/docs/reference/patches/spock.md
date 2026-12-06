---
title: "200 / 201 · pgEdge"
description: "Preserve old column values and commit metadata for conflict resolution and replay."
weight: 30
aliases: ["/docs/patches/spock/"]
---

## Upstream replication support {#upstream}

200 imports PG19 patches 015, 025, 030, 035 and 090 from Spock 5.0.15. The apply worker can use a column’s previous value to merge concurrent increments. When a conflicting local row wins but its numeric value must still change, the worker can write a new row version and preserve the original timestamp and origin. Upstream patch 030 added a separate `CommitTs/SUBTRANS_TS` WAL record (`0x20`) for this history. [Spock PG19 patches](https://github.com/pgEdge/spock/tree/v5.0.15/patches/19)

## Recovery support {#replay}

201 records the cluster requirement when `CREATE EXTENSION spock` succeeds. In r4, 201 writes the surviving subtransaction timestamp and origin overrides in the same WAL record as the transaction’s `COMMIT`. The matching kernel replays them even on a recovery instance without logical workers. Archives containing the earlier `0x20` record require their original recovery environment. Preloading the extension on the writable nodes enables replication. Before activating it, upgrade every physical standby and PITR environment that may have to replay a new record. Use `pg_waldump` for plaintext WAL or the paired `pg_tde_waldump` and keys for encrypted WAL.

For node setup, conflict handling and rollback decisions, see the [pgEdge manual](/docs/spock/).
