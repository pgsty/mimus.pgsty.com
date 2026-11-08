---
title: 设计
description: Mimus 的架构决策记录：每个决定的背景、备选方案、依据与代价，以及仍未决定的问题。
weight: 100
icon: fa-solid fa-pen-ruler
no_list: true
menus:
  main:
    identifier: docs-design
    parent: docs
    weight: 100
    params:
      icon: fa-solid fa-pen-ruler
---

本栏目记录 Mimus 的架构决定，每篇一条，固定分为六部分：

- **背景**：要解决什么问题；
- **决定**：选了什么；
- **考虑过的方案**：还有哪些选择，为什么没选；
- **依据**：实测数据和出处；
- **代价**：选了它要付出什么；
- **未决**：还没定的部分。

[简介](/docs/intro/)栏目讲 Mimus 现在是什么样，本栏目讲它为什么是这样。

> [!NOTE]
> 依据里的数字来自 2026 年 11 月的研究构建：EL9 aarch64，debug + cassert，以冒烟测试为主。它们只对注明的构建成立，不代表其他平台，也不代表性能。工作量都是研究阶段的粗估，不是承诺。Mimus 是工作名，目前没有任何以此命名的发布。

## 决定一览 {#log}

| 编号 | 决定 | 状态 |
| --- | --- | --- |
| D1 | [一个底座，能力按需加载](/docs/design/one-base/) | 已采纳 |
| D2 | [会话型协议走内核钩子，服务型协议走网关](/docs/design/protocol-access/) | 已采纳 |
| D3 | [MySQL 兼容：协议钩子加扩展，不移植 openHalo 内核](/docs/design/mysql-hook/) | 已采纳 |
| D4 | [内核补丁只加不改，用 abidiff 守住 ABI](/docs/design/add-only/) | 已采纳（CI 未接入） |
| D5 | [透明加密：自带 Percona 补丁，不等上游](/docs/design/tde/) | 已采纳（改写未做） |
| D6 | [Babelfish 与 IvorySQL 留在底座之外](/docs/design/babelfish-ivorysql/) | Mimus 1 已采纳；Mimus 2 待定 |
| D7 | [OrioleDB：独立分支，或改写为只加不改](/docs/design/orioledb/) | 待定 |
| D8 | [统一底座：试过能跑，但不作为方向](/docs/design/unified-base/) | 否决（保留为研究） |
| D9 | [扩展生态：三档兼容与核心扩展集](/docs/design/extensions/) | 已采纳 |
| D10 | [版本节奏：先 OpenHalo 18，再 Mimus 18，再 PG 19](/docs/design/cadence/) | 已采纳 |
| D11 | [仍未决定的问题](/docs/design/open-questions/) | — |
{.wide}

## 状态说明 {#status}

- **已采纳**：按此执行；推翻它需要新的证据。
- **建议**：研究给出了推荐，尚未执行。
- **待定**：有多个可行方案，取决于下文写明的条件。
- **否决**：评估过，不采用；研究成果保留，供以后复查。

## 讨论经过 {#history}

这些决定是在 2026 年 11 月的几轮研究和讨论中形成的，顺序如下：

1. **起点。** Pigsty 分别打包十多种 PostgreSQL 内核分支，每种各自维护一个内核。MySQL 兼容（openHalo）停在 PG 14，SQL Server 兼容（Babelfish）的 Pigsty 模板停在 PG 17。
2. **MySQL 拆成小补丁加扩展。** 把 openHalo 写进 PG 14 内核的 MySQL 兼容，改造成 PG 18 上一个通用协议钩子加一个扩展（[D3](/docs/design/mysql-hook/)）。同一个补丁随后在 IvorySQL、OrioleDB、Percona、Babelfish 内核上都跑通了。
3. **设想统一底座。** 把 Percona、OrioleDB、Babelfish 的补丁和 MySQL 合进同一个内核。四种能力同时加载能工作，但二进制接口与官方 PG 不再兼容（[D8](/docs/design/unified-base/)）。
4. **放宽目标。** 不要求各种能力同时启用，只要求按需加载：什么都不加载时就是原生 PostgreSQL（[D1](/docs/design/one-base/)）。
5. **用扩展生态检验。** 把 PGDG 现成的扩展包原样装进各内核，再用 abidiff 量化每个分支对 ABI 的破坏（[D9](/docs/design/extensions/)、[D4](/docs/design/add-only/)）。结论是破坏几乎全部来自 Babelfish 和 OrioleDB。
6. **划定底座。** Babelfish 与 IvorySQL 留在外面（[D6](/docs/design/babelfish-ivorysql/)），OrioleDB 待定（[D7](/docs/design/orioledb/)）。Mimus 1 的内核 = PG 18 + 协议钩子 + pg_tde 所需补丁（[D5](/docs/design/tde/)）。
7. **一步一步来。** 先产出 OpenHalo 18 并钉为基线，Mimus 在它之上继续（[D10](/docs/design/cadence/)）。
