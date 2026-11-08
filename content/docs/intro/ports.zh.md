---
title: 端口规划
description: 各协议的默认端口，与 Pigsty 组件冲突的地方，以及还需要决定的事项。
weight: 30
icon: fa-solid fa-network-wired
---

> [!WARNING] 尚未决定
> Mimus 还没有固定的端口规划。本页列出默认值和已知冲突，供决策时集中参考。

## 协议默认端口 {#defaults}

| 协议 | 惯用端口 | 来源项目的默认值 |
| --- | --- | --- |
| PostgreSQL | 5432 | — |
| MySQL | 3306 | OpenHalo 18：`mysql.port = 3306`，除非设置 `mysql.listen_addresses`，否则监听地址跟随 `listen_addresses` |
| SQL Server（TDS） | 1433 | Babelfish：`babelfishpg_tds.port` |
| MongoDB | 27017 | FerretDB 监听端口 |
| Redis | 6379 | pgredis 网关默认 `-listen 127.0.0.1:56379`；其快速上手使用 6379 |
| etcd | 2379 | pgetcd：`listen`（gRPC）和 `diagnostics_listen`（HTTPS，示例为 2381）都是必填项 |
| S3 | 9000 | pgsilo（Silo）：S3 与 STS 在 `:9000`，控制台在 `:9001` |
| Kafka | 9092 | — |

## 与 Pigsty 的冲突 {#pigsty-collisions}

同一台主机上若还运行 Pigsty 模块：

- **2379 / 2380**：Patroni 用作 DCS 的 etcd 集群。
- **9000 / 9001**：用于备份的 MinIO 或 Silo。
- **6379**：REDIS 模块的实例。

所以 Mimus 节点需要一套自己的端口分配，或者把这些协议放到别的主机上。作为 Patroni DCS 的 pgetcd，
还必须运行在与它所保护的集群**不同**的 PostgreSQL 集群上。

## 待定问题 {#open}

- 所有 Mimus 协议用一段统一的端口，还是在有 Pigsty 时沿用协议默认值加偏移？
- 哪些监听器默认绑定所有地址？OpenHalo 跟随 `listen_addresses`；pgredis、pgetcd 默认只监听回环地址或要求显式配置。
- HAProxy 如何按协议暴露主库与备库服务。
