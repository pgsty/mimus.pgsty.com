---
title: 快速开始
description: Spock 双节点集群的阅读路径。
weight: 5
icon: fa-solid fa-rocket
upstream_source: pgedge
upstream_link: https://github.com/pgEdge/spock/tree/4ac1aec2f0807dc7ee806ab99a6e99a4556186df
type: docs
---

> 本手册的 Spock 主版本为 6.0.0-beta.2，另收录 5.0 系列维护说明。Mimus 的部署、参数和恢复步骤见 [Spock 5.0.15](/zh/docs/spock/)。

先阅读安装前提，再按完整教程配置两个节点。Spock 需要 PostgreSQL 内核补丁；两端必须准备一致的表结构，并允许节点间认证连接。

![两个 PostgreSQL 节点都接受读写，Spock 在节点之间异步双向复制。](/docs/spock/upstream/assets/images/replication-light.svg)
{width="600" height="388" caption="双节点复制示意。提交在本地完成；另一节点可见的时间取决于复制延迟。"}

- [安装前提](/zh/docs/spock/upstream/spock/installation/)
- [从安装到复制验证](/zh/docs/spock/upstream/spock/getting-started/)
- [双节点操作](/zh/docs/spock/upstream/spock/two-node/)
- [资源估算](/zh/docs/spock/upstream/spock/sizing/)
- [冲突类型](/zh/docs/spock/upstream/spock/conflicts/)
- [使用限制](/zh/docs/spock/upstream/spock/limitations/)
{.cards}

[PG.CENTER 双语底本](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/pgedge/quick-start/_index.zh.md) · [上游原文](https://github.com/pgEdge/spock/tree/4ac1aec2f0807dc7ee806ab99a6e99a4556186df)
