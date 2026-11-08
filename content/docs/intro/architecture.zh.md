---
title: 架构
description: 为什么会话型协议走内核钩子、服务型协议走网关，其余一切都做成扩展。
weight: 10
icon: fa-solid fa-diagram-project
---

![会话型协议经协议钩子接入，服务型协议经网关接入，二者共用一个 PostgreSQL 18 与其上的方言和能力](/images/arch-zh-light.svg)
{class="only-light mimus-diagram"}

![会话型协议经协议钩子接入，服务型协议经网关接入，二者共用一个 PostgreSQL 18 与其上的方言和能力](/images/arch-zh-dark.svg)
{class="only-dark mimus-diagram"}

## 两类协议 {#protocol-classes}

Mimus 把协议分成两类，内核只为第一类开口子。

| | 会话型数据库协议 | 服务型 API 协议 |
| --- | --- | --- |
| 协议 | PostgreSQL、MySQL、TDS（SQL Server） | Redis RESP、etcd v3 gRPC、S3 HTTP、MongoDB |
| 流量特点 | 一个连接对应一个会话：事务、会话变量、认证、SQL 方言 | 海量短请求、长连接订阅与 watch，需要多路复用 |
| 实现形态 | postmaster 把连接交给扩展接管；每个连接一个后端进程 | 网关：PG 外部的网关进程（pgredis、pgetcd：Go 网关 + C 扩展；pgsilo：Silo 的 Go S3 服务），或 PG 内的后台进程（pgs3） |
| 内核补丁 | 要：12 个文件的协议钩子（MySQL）；TDS 走 Babelfish 自带的同类接口 | 不要：数据模型和语义在扩展里，网关通过连接池用普通 SQL 访问 |

服务型协议不走协议钩子。PostgreSQL 一个连接对应一个进程，而 Redis、etcd 客户端动辄成千上万个连接，必须由网关
多路复用。这些网关在原生 PostgreSQL 上也能运行：它们并入 Mimus 靠的是集成（一套配置、统一的角色、端口规划、
高可用与监控），不是改内核。

## 内核 {#kernel}

Mimus 1 的内核是 PostgreSQL 18 加两组小补丁：

- **协议钩子**：12 个文件，+357/−18 行。postmaster 多监听一个端口，把这些连接交给由扩展驱动的普通后端进程：
  握手、认证、命令循环、解析、返回结果。补丁里没有任何 MySQL 专属代码。它只在一个 postmaster 内部结构体的
  末尾加了一个字段，不改任何函数签名。
- **Percona 存储层补丁**（供 `pg_tde` 使用）：约 650 行，分四块：可扩展存储管理器、建表时把旧 relfilelocator
  传给它、AIO 回调注册、WAL 段读写钩子。

两组补丁都不改系统表、`catversion` 和 WAL 页魔数。实测中 PGDG 现成的 PostGIS、pgvector、Citus、
TimescaleDB、pg_cron 包原样加载通过。补丁细节、ABI 规则与扩展矩阵见[内核](/docs/kernel/)。

## 方言与能力 {#extensions}

客户端连进来以后能说什么，由扩展决定：

- **方言**：`aux_mysql`（MySQL 语法、函数与语义）、Babelfish（T-SQL）、`orafce`（Oracle 函数与包，没有
  PL/SQL 语法）、`pg_graphql`、DocumentDB（MongoDB 查询）。
- **能力**：PostGIS、pgvector 与 VectorChord、全文检索（`vchord_bm25` 加 `pg_tokenizer`）、Citus、
  TimescaleDB、`pg_cron`、`pg_tde`，以及 Pigsty 扩展仓库里的其余扩展。

所有协议访问的都是同一批表。MySQL 或 TDS 客户端能否用自己的方言使用 PostGIS 几何类型、pgvector 距离运算或
Citus 分布式表，是 Mimus 的核心卖点，**目前还完全没有测过**。见[验证状态](/docs/intro/status/#unverified)。

## 不进内核的分支 {#out-of-kernel}

| 分支 | 原因 | 处理 |
| --- | --- | --- |
| OrioleDB | 改了表访问和索引访问接口的签名，Citus 列存和 TimescaleDB 压缩重编都编译不过 | 继续作为独立 flavor，等上游 PostgreSQL 吸收它需要的接口 |
| IvorySQL | 改了系统表，做不成扩展 | 独立 flavor；Mimus 用 `orafce` 顶替 |
| PolarDB | 共享存储架构不同 | 独立 flavor |

Babelfish 是特例：它能在合并后的内核上运行，但会改变 ABI。这个决定见[路线图](/docs/intro/roadmap/#mimus-2)。
