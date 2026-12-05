---
title: Mimus
description: A PostgreSQL 19.0 kernel with table encryption, bidirectional replication, MySQL and SQL Server connectivity.
layout: landing
sections:
- type: hero
  class: mimus-hero
  title_lines:
  - Mimus 19.0.1
  lead: A PostgreSQL 19.0 kernel with table encryption, bidirectional replication, MySQL and SQL Server connectivity.
  note: Choose MySQL or TDS per instance. The 19.0.1-r4 candidate passed product acceptance on Debian 13 amd64. Formal release is pending.
  note_icon: fa-solid fa-code-branch
  actions:
  - label: Start with the introduction
    url: docs/intro/
    style: primary
  - label: Check the tested scope
    url: docs/intro/status/
    style: ghost
- type: cards
  class: mimus-protocols
  title: Choose a manual
  columns: 4
  link_label: Read manual
  items:
  - title: PG TDE
    desc: Run encrypted tables on Mimus and consult the full Percona pg_tde reference.
    url: docs/tde/
    icon: fa-solid fa-lock
  - title: pgEdge Spock
    desc: Set up Spock 5.0.15 on Mimus and browse all four pgEdge extension manuals.
    url: docs/spock/
    icon: fa-solid fa-arrows-rotate
  - title: MySQL
    desc: Connect a MySQL application through the OpenHalo-derived extension.
    url: docs/mysql/
    icon: fa-solid fa-fish
  - title: SQL Server
    desc: Use Babelfish to connect a TDS client and run T-SQL.
    url: docs/mssql/
    icon: fa-solid fa-terminal
---
