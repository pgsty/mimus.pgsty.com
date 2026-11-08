---
title: PRD
description: "Mimus product requirements draft v0.1: positioning, users, scope tiers, constraints, kernel options, risks, research, phases and acceptance."
weight: 20
icon: fa-solid fa-file-lines
---

> [!NOTE]
> This page is a working draft written in Chinese and has not been translated yet. Read the
> [Chinese version](/zh/docs/plan/prd/). The outline below matches it, with one line per section.

## Positioning {#positioning}

Mimus is a Pigsty kernel distribution: PostgreSQL 18 with transparent encryption and SQL Server and MySQL
compatibility built in, plus preconfigured extensions and service components, delivered by Pigsty.

## Users and scenarios {#users}

In priority order: TDE compliance, SQL Server migration, MySQL migration, developers who want one database for
several services. The lead scenario is a SQL Server application migrated with TDE.

## Product form {#form}

Kernel, rebuilt extensions, optional service components, RPM and DEB packages, and a Pigsty template, in a new
repository; offered as a commercial edition.

## Scope tiers {#scope}

### Core kernel capabilities {#core}

TDE is required; SQL Server (Babelfish) comes second; MySQL third. Which of them ship first is under research.

### Key extensions {#extensions}

PostGIS, TimescaleDB, DocumentDB and OrioleDB are key; Citus is optional.

### Service components {#services}

Redis, etcd, S3 and a MongoDB gateway, all optional and usable on stock PostgreSQL.

### Non-goals {#non-goals}

Elasticsearch, ClickHouse, Cassandra, Oracle (IvorySQL covers it), Kafka for now, cross-protocol extension mapping,
and performance parity.

## Constraints {#constraints}

Pigsty's HA, backup and monitoring tools must work on the Mimus kernel. The ABI may differ from stock PostgreSQL.

## Kernel options {#kernel-options}

Five combinations from TDE only to the full unified base, with ABI impact, extension impact, minor-release lag and
rough effort. The current lean is TDE + Babelfish + MySQL, with OrioleDB deferred.

## Risks and known conflicts {#risks}

Ten items, including Babelfish temporary objects failing under a `tde_heap` default, Percona's stated incompatibility
with Citus and TimescaleDB, OrioleDB conflicts, and backup tool changes under WAL encryption.

## Research {#research}

### What we already know {#known}

The scope note, unified-base study, ABI measurements, pg_tde upstream study, OpenHalo port and review, and the
component projects' test results.

### To research {#todo}

Eight items, Q1–Q8, starting with fixing Babelfish temporary objects under default encryption.

## Phases {#phases}

Six phases from finishing OpenHalo 18 to adding service components, each with an exit condition and no fixed dates.

## Acceptance {#acceptance}

Seven criteria for the first Mimus 18 preview, covering regressions, encryption, Babelfish, MySQL, key extensions,
Pigsty operations and an independent review.

## Open questions {#open-questions}

Eleven questions for the next round, from naming to whether this section is published.
