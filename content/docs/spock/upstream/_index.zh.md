---
title: pgEdge 上游手册
linkTitle: pgEdge 套件
description: pgEdge 核心扩展文档索引。
weight: 40
type: docs
sidebar_root_for: self
sidebar_root_link_self: true
cascade:
  type: docs
  theme_color: '#4c4ca6'
  theme_color_dark: '#a5a5f3'
  upstream_source: pgedge
upstream_source: pgedge
upstream_link: https://github.com/pgEdge/spock/tree/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c
icon: fa-solid fa-share-nodes
---

> [!NOTE] pgEdge 上游参考文集
> 本手册的 Spock 主版本为 6.0.0-beta.2，另收录 5.0 系列维护说明。Mimus 的部署、参数和恢复步骤见 [Spock 5.0.15](/zh/docs/spock/)。

四个扩展围绕分布式 PostgreSQL 的具体任务协作。先从 Spock 建立复制，再根据应用需要加入全局 ID、大对象复制与会话保护。

- [Spock](/zh/docs/spock/upstream/spock/) — 多主逻辑复制与冲突处理
- [Snowflake](/zh/docs/spock/upstream/snowflake/) — 分布式唯一 ID
- [LOLOR](/zh/docs/spock/upstream/lolor/) — 大对象逻辑复制
- [SafeSession](/zh/docs/spock/upstream/safesession/) — 按角色限制只读会话
{.cards}

本版英文来源为 Spock v6.0.0-beta.2、LOLOR 1.3.0 开发快照、SafeSession v1.1 和 Snowflake v2.6.1。全套 118 个英文页面均可切换到中文。参见[来源与版本](/zh/docs/spock/upstream/about/attribution/)。

## 开始阅读 {#start}

- [快速开始](/zh/docs/spock/upstream/quick-start/)
- [来源与版本](/zh/docs/spock/upstream/about/attribution/)

[PG.CENTER 双语底本](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/pgedge/_index.zh.md) · [上游原文](https://github.com/pgEdge/spock/tree/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c)
