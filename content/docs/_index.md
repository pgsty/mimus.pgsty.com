---
title: Documentation
linkTitle: Docs
description: Tutorials, operational how-to guides, architecture concepts, reference matrices, and per-protocol manuals for Mimus on PostgreSQL 19.0.
weight: 10
type: docs
icon: fa-solid fa-book
sidebar_root_for: self
sidebar_root_link_self: true
no_list: true
outputs: [HTML, RSS, print, markdown, LLMSFULL]
cascade:
  type: docs
---

Mimus unifies multiple wire protocols, transparent storage encryption, multi-master replication, and the PostgreSQL extension ecosystem on a single **PostgreSQL 19.0** foundation. The manual is organized into four quadrants, followed by dedicated capability and protocol guides.

## Four quadrants {#quadrants}

{{< cards >}}
{{< card title="Tutorials" link="/docs/tutorials/" icon="fa-solid fa-graduation-cap" badge="Start here" >}}
Runnable step-by-step labs: build Mimus from source, share a table across MySQL and psql, encrypt a table, and wire up two writable nodes.
{{< /card >}}
{{< card title="How-to Guides" link="/docs/guides/" icon="fa-solid fa-screwdriver-wrench" badge="Operations" >}}
Task-oriented playbooks for instance profiles, authentication, physical backup and key custody, native REPACK, and failover.
{{< /card >}}
{{< card title="Concepts & Architecture" link="/docs/concepts/" icon="fa-solid fa-diagram-project" badge="Design" >}}
Why session protocols use kernel hooks while high-concurrency services use gateways, and how isolation rules and feature locks work.
{{< /card >}}
{{< card title="Reference" link="/docs/reference/" icon="fa-solid fa-table-list" badge="Specs" >}}
Protocol and port matrix, GUC parameter tables, 19.0.1-r4 acceptance data, and the 000–401 kernel patch manifest.
{{< /card >}}
{{< /cards >}}

## Core engine capabilities {#capabilities}

{{< cards >}}
{{< card title="PG TDE" link="/docs/tde/" icon="fa-solid fa-lock" badge="pg_tde 2.3" >}}
Transparent encryption for heap tables, B-tree indexes, TOAST data, and cluster WAL via local file, Vault, or KMIP keys, plus the upstream Percona manual.
{{< /card >}}
{{< card title="pgEdge" link="/docs/spock/" icon="fa-solid fa-network-wired" badge="Spock 5.0.15" >}}
Asynchronous multi-master logical replication across writable PostgreSQL 19 nodes with deterministic conflict rules, plus Spock, LOLOR, SafeSession, and Snowflake manuals.
{{< /card >}}
{{< /cards >}}

## Wire protocols and gateways {#protocols}

{{< cards >}}
{{< card title="MySQL" link="/docs/mysql/" icon="fa-solid fa-fish" badge="3306 · Verified" >}}
OpenHalo session protocol hook and `pg_mysql 1.0` mapping MySQL databases directly onto PostgreSQL schemas.
{{< /card >}}
{{< card title="MSSQL" link="/docs/mssql/" icon="fa-solid fa-server" badge="1433 · Verified" >}}
Babelfish for PostgreSQL serving TDS logins and T-SQL procedures, including encrypted permanent tables.
{{< /card >}}
{{< card title="MongoDB" link="/docs/mongo/" icon="fa-solid fa-leaf" badge="27017 · Verified" >}}
Single-node DocumentDB 1.2 storing BSON collections in PostgreSQL tables behind a standalone MongoDB gateway.
{{< /card >}}
{{< card title="Redis" link="/docs/redis/" icon="fa-solid fa-bolt" badge="6379 · RC" >}}
`pgredis` Go gateway and `pg_redis` extension allowing Redis 7 commands to join SQL transactions.
{{< /card >}}
{{< card title="etcd" link="/docs/etcd/" icon="fa-solid fa-circle-nodes" badge="2379 · RC" >}}
`pgetcd` gRPC gateway and `pg_etcd` extension keeping revisions, Watches, and Leases in PostgreSQL tables.
{{< /card >}}
{{< card title="S3" link="/docs/s3/" icon="fa-solid fa-bucket" badge="9000 · MVP" >}}
`pgsilo` object backend on Silo storing object segments, versions, and IAM policies inside PostgreSQL.
{{< /card >}}
{{< card title="Kafka" link="/docs/kafka/" icon="fa-solid fa-bars-staggered" badge="9092 · Explore" >}}
Open architectural design notes on mapping partitioned logs and consumer offsets onto PostgreSQL.
{{< /card >}}
{{< card title="Protocol Matrix" link="/docs/reference/matrix/" icon="fa-solid fa-compass" badge="5432 · Native" >}}
Compare all eight protocols side by side, including native PostgreSQL 5432, kernel requirements, and licenses.
{{< /card >}}
{{< /cards >}}
