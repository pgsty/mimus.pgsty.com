---
title: 简介
description: 从 PostgreSQL 19.0 底座开始，按应用需求选择手册，判断 19.0.1 的验证范围。
weight: 10
icon: fa-solid fa-compass
menus:
  main:
    identifier: docs-intro
    parent: docs
    weight: 10
    params:
      icon: fa-solid fa-compass
---

Mimus 在 PostgreSQL 19.0 上整合四组改动。使用 libpq、PostgreSQL 驱动或 `psql` 的应用直接连原生 PostgreSQL 服务。单独使用这个入口即可办理日常管理，也可以用它配置扩展。

| 你的任务 | 建议先读 |
| --- | --- |
| 写 PostgreSQL SQL、管理角色或配置客户端认证 | [PostgreSQL 19 手册](https://www.postgresql.org/docs/19/) |
| 保护指定表，并用备份和密钥恢复数据 | [PG TDE](/zh/docs/tde/) |
| 让两个节点的同一数据库都能接受写入 | [pgEdge Spock](/zh/docs/spock/) |
| 用 MySQL 驱动连接现有应用 | [MySQL](/zh/docs/mysql/) |
| 用 TDS 客户端连接并执行 T-SQL | [SQL Server](/zh/docs/mssql/) |

部署前先看[验证范围与发行状态](/zh/docs/intro/status/)。自行构建时，先核对[底座与配套扩展](/zh/docs/patches/base/)。

每个实例最多启用一种兼容入口，选择 MySQL 或 TDS 后仍可使用原生 PG。[实例部署范围](/zh/docs/intro/architecture/#connections)
