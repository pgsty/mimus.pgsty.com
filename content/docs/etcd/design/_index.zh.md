---
title: "设计"
description: "定义 pgetcd 的关键决策，摘自其设计记录。"
weight: 100
icon: fa-solid fa-compass-drafting
---

pgetcd 配套仓库在研发过程中积累了 357 篇按日期编号的设计与实现记录。本栏目将支配当前代码库的核心架构决策提炼为独立主题，并将当前 MVP 范围与 MVP 之后的路线图及已冻结的研究分支明确区分开来。

## MVP 范围里程碑（设计 0357） {#mvp-goal}

2026-11-08 批准的设计 0357 将单主库 MVP 发布候选（`v0.1.0-rc1`，本地标签指向提交 `250df4c`）确立为当前完成目标：

- **当前 MVP 范围**：每个租户运行一个 Go 网关进程（`cmd/pgetcd`），配合部署在单个 PostgreSQL 18 主库上的 `pg_etcd` C 扩展，提供经 28 项发布回归清单验证的核心 KV、Watch、Lease 与集群状态 RPC。
- **MVP 之后的路线图**：支持主备自动切换的多节点生产高可用、Patroni 所需的 HTTP/JSON 网关，以及离线时间点协议恢复工具（`pgetcd-restore` 与发布修订号日志）。
- **已冻结的研究分支**：实验性 P3“原生（native）”路线（记录 `0009`–`0356`，涵盖自研 PostgreSQL 线协议/TLS 栈、Go 运行时与 Linux 内核内存逐字节记账）已冻结并作为研究资料保留；默认网关路径不启用任何 P3 原生组件。

## 核心架构决策 {#core}

- **[以 PostgreSQL 为权威](/docs/etcd/design/postgresql-authority/)** — 为什么修订号、事务、租约与事件历史保存在受单行 `meta` 锁保护的 PostgreSQL 持久表中，而不使用数据库序列或网关缓存（设计 0005）。
- **[认证发布](/docs/etcd/design/certified-publication/)** — 为什么读请求需要写 WAL 屏障、响应必须等待同步 `COMMIT`，以及结果未知的提交绝不重放（设计 0006）。
- **[Lease、Watch 与历史](/docs/etcd/design/lease-watch-history/)** — 为什么重启后按完整 TTL 重建租约、为什么 `NOTIFY` 仅作为唤醒提示，以及如何通过基线代次实现原子压缩（设计 0007）。
- **[运行时边界](/docs/etcd/design/runtime-boundary/)** — 为什么在共享运行时完成集成前，`pgetcd`、`pgsilo` 与 `pgredis` 各自保留独立的网关进程和扩展（设计 0004）。
{.cards}

## MVP 后续路线与研究记录 {#roadmap}

- **[高可用路线](/docs/etcd/design/ha-roadmap/)** — 三节点同步复制目标拓扑、主库隔离（fencing）要求，以及单容器复制故障注入验证结果（设计 0028、设计 0119）。
- **[恢复设计](/docs/etcd/design/recovery/)** — 物理时间点恢复后的协议基线重建（`pgetcd-restore`）与网关发布修订号日志（设计 0029、设计 0030）。
- **[已冻结的原生路线](/docs/etcd/design/native-line/)** — 概述 340 余篇围绕自研线协议栈、Go 运行时冷启动记账与 Linux 共享内核记账边界的研究记录及冻结原因（设计 0119、设计 0320、设计 0357）。
{.cards}
