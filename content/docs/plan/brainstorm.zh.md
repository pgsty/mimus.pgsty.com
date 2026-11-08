---
title: 头脑风暴：第一轮
description: 2026-11-08 第一轮产品定位讨论的问题、回答，以及这些回答带来的变化和下一轮要问的问题。
weight: 10
icon: fa-solid fa-comments
---

讨论方式：先列出尽可能多的艰难问题，再一次性回答。问题编号沿用讨论时的编号：A 是定位，B 是调研，C 是执行。

## 讨论前的三个矛盾 {#tensions}

| 矛盾 | 回答 |
| --- | --- |
| Mimus 是一个内核，还是一个伞形品牌 | 两者都是：一个**发行版**。以一个新内核为"凝结核"，加上预配置好的扩展和组件，由 Pigsty 交付，开箱即用 |
| 核心卖点没有被证明 | TDE 有客户明确点名，MySQL 和 SQL Server 兼容有明显需求；其余组件的需求未证明，作为可选部分 |
| 战线太长 | 可以接受：各部分大多现成，主要工作是缝合与整合 |

## 回答摘要 {#answers}

| 编号 | 问题 | 回答 | 状态 |
| --- | --- | --- | --- |
| A1 | 交付的是什么 | 内核发行版：一个内核、多个组件、多个扩展，以 Pigsty 为交付底座；Pigsty 新增一种内核和一个预置模式，相当于 Pigsty 的专门版本 | 已定 |
| A2 | 主要用户 | 依次为：TDE 需求；SQL Server 迁移（有真实客户，但整体需求存疑）；MySQL 迁移（假想需求）；开发者"一个数据库解决所有问题"（探索性，外置组件，可以独立成项） | 已定 |
| A3、B4 | 跨协议使用扩展能力 | 不做。MySQL 只提供 MySQL 自身能力并映射到 PG；PostGIS、pgvector 如何在 MySQL 方言里暴露，不在范围内 | 已定 |
| A4 | 性能 | 中小规模可用、功能完整即可；有损失可以接受，不要离谱 | 已定 |
| A5 | ABI 兼容是否不可谈判 | **可以谈判**。我们掌握发行版，扩展可以自己重编。底线是 Patroni、pgBackRest、pg_exporter 等外围工具能用在改过的内核上 | 已定 |
| A6 | SQL Server 怎么处理 | 开放问题，取决于 Babelfish 进底座的改动成本。真实客户需要"从 SQL Server 迁到 PG，同时要 TDE" | 待研究 |
| A7 | MongoDB | 倾向做：DocumentDB 能整合进来，兼容层几乎没有成本；需要验证 | 倾向 |
| A8 | Kafka | 本阶段不做；直接用 PG 表即可；付费意愿弱，以后再试 | 已定 |
| A9、A14 | 不做什么 | Elasticsearch、ClickHouse、Cassandra 不做；Oracle 由 IvorySQL 单独做 | 已定 |
| A10 | 补丁与上游策略 | 与 Babelfish、OrioleDB、Percona 一样自己维护内核补丁；上游不愿合的，我们合 | 已定 |
| A11 | 命名 | 主体名称拼写待确认；组件标识（如 `mimus-kv`、`mimus-resp`、`mimus-etcd`、`mimus-s3`）待议，不急 | 待定 |
| A12 | 是否接受长期维护补丁版 PG | 接受；有 coding agent，上游更新后跟进可控 | 已定 |
| A13 | 许可与商业 | 内核补丁用 PostgreSQL License；扩展保留各自许可证；各组件独立打包，整体作为商业版本提供 | 已定 |
| B1 | 需求证据 | Babelfish 真有人用；SQL Server 用户的 TDE 需求有客户点名；MySQL 用户多，但要想办法打动他们迁到 PG 18 | 已定 |
| B2、B3 | 用户访谈、竞品调研 | 跳过 | — |
| B5 | 平台要求 | Pigsty 支持的操作系统；外接 Patroni、pgBackRest 等组件 | 已定 |
| B6 | 许可合规 | 全部开源许可证，独立打包规避 | 已定 |
| B7、B8 | 维护成本与调研 | 调研由 Claude 负责 | 已定 |
| C1 | 精力 | 充足 | — |
| C2 | 范围分级 | 核心：TDE 必需；Babelfish 第二优先；TDE、Babelfish、MySQL 三者取一到三个待研究。关键扩展：OrioleDB、DocumentDB、TimescaleDB、PostGIS；Citus 可有可无。外部服务组件都做 | 已定（分级） |
| C3、C4 | 时间锚点与顺序 | 无外部时间锚点。先基于 18.6，18.7 发布后切换。OpenHalo（MySQL 兼容）先做完 | 已定 |
| C6、C7 | 发布形态与仓库 | RPM、DEB 和 Pigsty 配置模板；新建独立仓库，OpenHalo 仓库不动；内核补丁的维护方式参考 Babelfish、OrioleDB | 已定（维护方式待调研） |
| C8、C9 | 止损条件、对外节奏 | 暂不考虑 | — |
| C10 | 产出放在哪里 | 伴生文档站 `/docs/plan` | 已定 |

## 这些回答带来的变化 {#consequences}

1. **方向从"ABI 兼容的 Mimus 1"转向"统一底座"。** TDE、Babelfish、MySQL、OrioleDB 进同一个内核，正是 11-07 研究里的"底座-F"。
   它推翻了设计记录 [D4](/docs/design/add-only/)（只加不改、守住 ABI）、[D6](/docs/design/babelfish-ivorysql/)（Babelfish 留在底座外）
   和 [D8](/docs/design/unified-base/)（统一底座否决），并影响 D7、D10、[路线图](/docs/intro/roadmap/)和首页时间线。
2. **灯塔场景换成"SQL Server 迁移 + TDE"。** MySQL 兼容仍先做完，但 Mimus 内核的第一个验收场景应当是有真实客户的 SQL Server + TDE。
3. **Mimus 在 Pigsty 里成为一个独立的大版本。** ABI 放开以后，扩展要按 Mimus 重编，需要定义重编哪些扩展。
4. **关键扩展与内核组合之间有已知冲突。** TimescaleDB 与 Percona 内核、与 OrioleDB 都有冲突记录；Babelfish 的临时对象与默认加密表访问方法冲突。
   详见 [PRD 风险](/docs/plan/prd/#risks)。
5. **"跨协议使用扩展能力"从核心卖点中移除。** 首页和简介里把它称为核心卖点的说法要修改。

## 下一轮的问题 {#round-2}

见 [PRD 待定问题](/docs/plan/prd/#open-questions)。
