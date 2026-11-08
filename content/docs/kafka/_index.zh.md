---
title: Kafka
description: "在 PostgreSQL 上提供 Kafka 协议：开放问题，尚无设计与代码。"
weight: 90
icon: fa-solid fa-bars-staggered
sidebar_root_for: self
menus:
  main:
    identifier: docs-kafka
    parent: docs
    weight: 90
    params:
      icon: fa-solid fa-bars-staggered
cascade:
  theme_color: '#3f4a5a'
  theme_color_dark: '#aab4c3'
---

> [!NOTE] 仅为探索
> Mimus 没有 Kafka 的设计、代码或排期。2026-11-07 的范围建议明确不做 Kafka 协议。本栏目保留这个开放问题，
> 并整理动手之前必须回答的事项。

兼容 Kafka 的端点可以让生产者和消费者用 Kafka 协议（默认端口 9092）读写存放在 PostgreSQL 里的 topic。
它属于服务型协议：大量长连接，由网关多路复用，日志与位点放在扩展里。

## 需要先回答的问题 {#questions}

- **日志模型**：分区和位点如何映射到 MVCC 表，并发提交时读者看到怎样的顺序。
- **保留与压缩**：topic 的保留策略和日志压缩如何与 `VACUUM`、表膨胀相互作用。
- **消费者组**：组成员、再均衡和已提交位点存在哪里，故障切换后如何保持。
- **吞吐**：每次写入都经过 WAL 时，生产和拉取能达到什么速率。
- **语义**：支持哪些 Kafka API 版本，幂等生产者和事务是否在范围内。
- **相对现有方案的价值**：与 [pgredis](/docs/redis/) 提供的 Redis Streams、逻辑解码，或在 PostgreSQL 旁边直接
  运行 Apache Kafka 相比，Kafka 端点多带来什么。

## 相关 {#related}

- Pigsty 已经以独立模块的形式部署 Apache Kafka 本身；那与基于 PostgreSQL 的 Kafka 协议无关。
- pgredis Streams 加事务性发件箱模式，今天就能在 PostgreSQL 上覆盖一部分同类场景。
