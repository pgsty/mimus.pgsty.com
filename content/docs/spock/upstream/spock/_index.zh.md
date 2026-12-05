---
title: Spock
description: Spock 扩展为 pgEdge Distributed Postgres 与 Enterprise Postgres 提供多主（active-active）复制能力。
weight: 10
upstream_source: pgedge-spock-20261121
upstream_link: https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/index.md
upstream_modified: true
upstream_ref: d05e2e2b6a82
source_kind: pinned-release-tag
translation_status: translated
translation_notice: en
translator: PGSTY 社区
linkTitle: Spock
icon: fa-solid fa-diagram-project
type: docs
---

> 本手册的 Spock 主版本为 6.0.0-beta.2，另收录 5.0 系列维护说明。Mimus 的部署、参数和恢复步骤见 [Spock 5.0.15](/zh/docs/spock/)。

> [!NOTE] 版本说明
> 本版英文来源为 **v6.0.0-beta.2（预发布版）**，固定于 `d05e2e2b6a82`。本页中文已按该版本完成全文译校。部署前请核对[版本与来源](/zh/docs/spock/upstream/about/attribution/)。


Spock 为 pgEdge Distributed Postgres 和 Enterprise Postgres 15、16、17、18 和 19 提供多主（双活）复制。它基于开源项目 pglogical 开发。


> [!NOTE] 欢迎来到 Spock：生生不息，繁荣昌盛！


## 继续阅读 {#continue-reading}

- [常见问题](/zh/docs/spock/upstream/spock/faq/)
- [配置 Spock](/zh/docs/spock/upstream/spock/configuration/)
- [冲突类型](/zh/docs/spock/upstream/spock/conflicts/)
- [无冲突 Delta-Apply 列](/zh/docs/spock/upstream/spock/conflict-avoidance/)
- [创建 Spock 集群：端到端安装指南](/zh/docs/spock/upstream/spock/getting-started/)
- [安装并配置 Spock 扩展](/zh/docs/spock/upstream/spock/installation/)
- [限制与约束](/zh/docs/spock/upstream/spock/limitations/)
- [逻辑复制槽故障切换](/zh/docs/spock/upstream/spock/logical-slot-failover/)
- [pglogical 与 Spock 函数名对照](/zh/docs/spock/upstream/spock/pgl-cheat-sheet/)
- [为 Spock 规划 PostgreSQL 资源](/zh/docs/spock/upstream/spock/sizing/)
- [Spock 发布说明](/zh/docs/spock/upstream/spock/spock-release-notes/)
- [Spock 故障排查](/zh/docs/spock/upstream/spock/troubleshooting/)
- [使用 Spock 创建双节点集群](/zh/docs/spock/upstream/spock/two-node/)
- [升级 Spock 扩展](/zh/docs/spock/upstream/spock/upgrading/)

---

[上游原文](https://github.com/pgEdge/spock/blob/d05e2e2b6a82796d86e3c16ffb0d3fc38b1b329c/docs/index.md) · `d05e2e2b6a82` · Copyright (c) 2021–2026, pgEdge, Inc.; portions Copyright the PostgreSQL Global Development Group and The Regents of the University of California. [PostgreSQL 许可证](/zh/docs/spock/upstream/about/license/)。

中文译校：PGSTY 社区。

[PG.CENTER 双语底本](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/pgedge/spock/_index.zh.md)
