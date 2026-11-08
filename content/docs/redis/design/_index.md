---
title: "Design"
description: "Design decisions behind pgredis."
weight: 100
icon: fa-solid fa-compass-drafting
---

These notes record the core architectural choices and scope boundaries of pgredis:

- [One semantic core](/docs/redis/design/semantic-core/) — why all Redis command semantics execute inside the `pg_redis` PostgreSQL 18 C extension while the Go gateway handles protocol and session transport.
- [Persistence and replication scope](/docs/redis/design/persistence-scope/) — why PostgreSQL WAL, backup and replication replace Redis AOF, RDB and `REPLICAOF`, and how the 55 upstream test cases that depend on Redis-native persistence or replication are handled.
- [MIGRATE connections](/docs/redis/design/migrate/) — how `MIGRATE` resolves target hosts via libc `getaddrinfo`, classifies connection versus write-stage errors, and interacts with database locks and SQL rollback.

For the current `v0.1.0-rc1` candidate scope and deferred post-MVP items, see [Status](/docs/redis/status/#roadmap).
