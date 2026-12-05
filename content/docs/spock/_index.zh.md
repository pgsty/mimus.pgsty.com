---
title: pgEdge · Spock
description: 配置 Spock 5.0.15 双向逻辑复制，理解冲突及恢复边界。
weight: 40
icon: fa-solid fa-arrows-rotate
menus:
  main:
    identifier: docs-spock
    parent: docs
    weight: 40
    params:
      icon: fa-solid fa-arrows-rotate
---

Spock 5.0.15 在可写的 PostgreSQL 数据库间复制指定表。一端可以本地提交，并异步收到另一端的变更。把表加入复制集前，需要先确定行标识、并发写入的裁决规则以及各节点的恢复方式。

1. [建两个节点与两条订阅](/zh/docs/spock/two-nodes/)，初始数据只复制一次。
2. [配置冲突策略并监控应用进度](/zh/docs/spock/operations/)，分别核对两个方向。
3. [准备备库、定点恢复与回退](/zh/docs/spock/recovery/)。部分冲突裁决会生成旧内核无法重放的 WAL。

本版集成的双向复制组件为 Spock。Mimus 的双节点实测包括加密表及 MySQL、TDS 客户端访问。部署自动化、路由和其他 pgEdge 产品需另行评估。[200 / 201 内核改动](/zh/docs/patches/spock/) · [Spock 上游](https://github.com/pgEdge/spock)

## pgEdge 扩展手册 {#upstream}

[PG.CENTER 文集](/zh/docs/spock/upstream/)涵盖四个扩展。r4 镜像使用 Spock 5.0.15，冻结提交为 `e710faa6fe21`，还包含 LOLOR 1.2.3 和 Snowflake 2.6.1。部署该版 Spock 请使用上面的三份 Mimus 指南。

| 手册 | 上游文档版本 | 用途 |
| --- | --- | --- |
| [Spock](/zh/docs/spock/upstream/spock/) | 6.0.0-beta.2，附 5.0 维护说明 | 多主复制、冲突处理、SQL API |
| [LOLOR](/zh/docs/spock/upstream/lolor/) | 1.3.0 开发快照 | 大对象逻辑复制 |
| [SafeSession](/zh/docs/spock/upstream/safesession/) | 1.1 | 按角色强制只读会话 |
| [Snowflake](/zh/docs/spock/upstream/snowflake/) | 2.6.1 | 生成分布式 64 位标识符 |
