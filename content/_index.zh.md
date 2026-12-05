---
title: Mimus
description: 基于 PostgreSQL 19.0 的内核，集成表加密、双向逻辑复制，以及 MySQL 和 SQL Server 接入。
layout: landing
sections:
- type: hero
  class: mimus-hero
  title_lines:
  - Mimus 19.0.1
  lead: 基于 PostgreSQL 19.0 的内核，集成表加密、双向逻辑复制，以及 MySQL 和 SQL Server 接入。
  note: 每个实例可选 MySQL 或 TDS。19.0.1-r4 候选版已通过 Debian 13 amd64 产品验收，正式版尚待发布。
  note_icon: fa-solid fa-code-branch
  actions:
  - label: 阅读简介
    url: docs/intro/
    style: primary
  - label: 查看验证范围
    url: docs/intro/status/
    style: ghost
- type: cards
  class: mimus-protocols
  title: 按任务选择手册
  columns: 4
  link_label: 阅读手册
  items:
  - title: PG TDE
    desc: 在 Mimus 上加密和恢复数据，查阅 Percona pg_tde 完整手册。
    url: docs/tde/
    icon: fa-solid fa-lock
  - title: pgEdge Spock
    desc: 配置 Spock 5.0.15 双节点复制，查阅 pgEdge 四个扩展的手册。
    url: docs/spock/
    icon: fa-solid fa-arrows-rotate
  - title: MySQL
    desc: 了解 MySQL 客户端如何通过源自 OpenHalo 的扩展访问数据库。
    url: docs/mysql/
    icon: fa-solid fa-fish
  - title: SQL Server
    desc: 了解 TDS 客户端如何通过 Babelfish 连接和执行 T-SQL。
    url: docs/mssql/
    icon: fa-solid fa-terminal
---
