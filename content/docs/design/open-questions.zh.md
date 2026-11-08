---
title: D11 仍未决定的问题
description: 还没有定下来的设计问题：每个问题有哪些选项，取决于什么，在哪一篇里展开。
weight: 110
icon: fa-solid fa-circle-question
---

下面这些问题还没有结论。每条写明选项和决定它的条件；已有专门一篇的，只给链接。

## S3 的默认实现 {#s3}

S3 有两套实现，Mimus 默认只能留一个：

| | pgsilo（Silo 的 PostgreSQL 后端） | `pgs3` |
| --- | --- | --- |
| 形态 | PostgreSQL 之外的 Go S3 服务，复用 Silo 的 HTTP 协议层、IAM、桶配置和事件通知，元数据和对象都存在 PostgreSQL 里 | PostgreSQL 内的 Rust 后台进程，直接监听 HTTP |
| 状态 | MVP 开发中，本地交付版本，未发布 | v0.1.1 alpha；精选的 Ceph S3 兼容用例 195/195 通过，小对象读写性能目标未达到 |
| 部署 | 多一个进程，要单独参与高可用 | 随 PostgreSQL 启停，没有额外进程 |

取决于：S3 功能完整度，即 IAM、事件、版本这些需求有多重；小对象性能；运维上能否接受一个额外进程。

## Babelfish 是否进 Mimus 2 {#babelfish}

见 [D6](/docs/design/babelfish-ivorysql/#open)。取决于是否愿意承担独立 ABI 和扩展重编矩阵。

## OrioleDB 改写到哪一级 {#orioledb}

见 [D7](/docs/design/orioledb/#open)。先做"只改 `IndexAmRoutine`"的最小验证，再决定是否投入。

## 跨协议使用扩展能力 {#cross-protocol}

"同一份数据说多种语言"是 Mimus 的核心卖点，但还完全没有测过：

- MySQL 或 TDS 客户端能否读写 PostGIS 的 geometry、pgvector 的 vector；
- 能否用 MySQL 或 T-SQL 语法调用 `<->`、`@@@` 这类 PostgreSQL 运算符；
- 能否访问 Citus 分布式表和 TimescaleDB 超表。

这要先测，再决定 MySQL 方言里怎样暴露这些能力：比如类型在 MySQL 线协议上如何编码，运算符要不要映射成函数。

## 端口与认证 {#ports-auth}

- 端口：各协议惯用端口与同机 Pigsty 组件冲突，见[端口规划](/docs/intro/ports/)。
- 认证：每个协议各有一套认证，要统一映射到 PostgreSQL 角色和 HBA。已知约束：TDS 登录只接受 `md5` 一类的 HBA 规则，而 MySQL 的 `caching_sha2_password` 依赖 SCRAM 存储的口令；HBA 按库和用户区分，不按协议区分。见[认证与角色](/docs/intro/auth/)。

## 高可用与性能 {#ha}

- Patroni 切换时各协议端口的表现、HAProxy 服务定义、备库上各协议的只读行为，都没有设计和测试。
- 协议钩子本身的开销，以及各协议相对原生 PostgreSQL 的吞吐，没有测过。

## 协议钩子是否提交上游 {#upstream}

钩子是通用的，不含任何 MySQL 代码，原则上可以提交给 PostgreSQL。前提是它先在 Mimus 里稳定下来，并且有不止一种协议在用。pg_tde 所需接口在上游多年未进（[D5](/docs/design/tde/#evidence)），所以不应把 Mimus 的计划押在上游接受上。

## 名称、商标与许可证 {#naming}

- **名称。** Mimus 是工作名，正式名称未定。
- **商标。** openHalo 的上游 README 写明 openHalo 是 Halo Tech Co., Ltd. 的商标。MySQL、SQL Server 等名称的归属见[许可证](/about/license/)。正式发布前，OpenHalo 18 这个名称的使用需要确认。
- **许可证。** 合在一个发行物里的组件有 GPL-3.0（OpenHalo）、AGPL-3.0（Citus、VectorChord 系、`pg_search`）、TimescaleDB 压缩部分的 TSL、`pg_mooncake` 部分的 BUSL-1.1，以及 Apache-2.0、PostgreSQL、MIT 等。作为各自独立的软件包分发问题不大；做成一个合并发行物之前要做合规审查。

## PostgreSQL 19 上的 MySQL 扩展 {#pg19}

钩子已移植，`aux_mysql` 还有 47 个编译错误没有修，见 [D10](/docs/design/cadence/#evidence)。修复要排在 OpenHalo 18 的阻断问题之后。
