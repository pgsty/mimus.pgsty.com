---
title: 一个内核，多种协议
date: 2026-11-08
description: 一周的移植与内核分支合并告诉了我们什么，以及为什么 Mimus 要分两步走。
author: PGSTY
tags: [design, kernel, roadmap]
---

好几个 PostgreSQL 分支各自教会了 PostgreSQL 一门外语：openHalo 说 MySQL，Babelfish 说 SQL Server，IvorySQL 说
Oracle。每个都是独立的内核，有自己的发布节奏、自己的扩展构建和自己的用户。Mimus 想回答一个更简单的问题：
能不能让一个 PostgreSQL 内核以可加载组件的方式带上这些语言，共用同一份数据，同时不变成又一个别人都跑不了的分支？

2026 年 11 月的第一周，我们试了一下。

## MySQL 不再需要分支 {#mysql}

openHalo 1.0 为了兼容 MySQL，改了 PostgreSQL 14 的约 320 个文件。把它移植到 PostgreSQL 18 时，我们把所有
MySQL 专属逻辑移进一个扩展 `aux_mysql`，内核里只留一个通用的小补丁：12 个文件，让扩展能监听另一个端口并驱动
普通后端进程。补丁对 MySQL 一无所知，不改系统表、不改解析节点、不改函数签名。PGDG 现成的 PostGIS、pgvector、
Citus、TimescaleDB、`pg_cron` 包原样加载通过。同一个补丁打到 PostgreSQL 19rc1 上只有一处冲突。

这个结果就是 [OpenHalo 18](/docs/mysql/)。随后的对抗审查发现移植代码里有实打实的缺陷，所以它目前是开发预览，
不是正式版本。架构站住了，细节还要打磨。

## 不是所有协议都该进内核 {#two-kinds}

MySQL 和 SQL Server 是会话型协议：一个连接、一个会话、一个后端进程。Redis、etcd、S3 不一样，它们的客户端会开
成千上万个连接，并长期挂着 watch 和订阅。PostgreSQL 每连接一进程的模型不适合直接承接这些连接。所以 pgredis、
pgetcd、pgsilo 把数据模型放在扩展或 schema 里，在网关里终结协议、多路复用连接。它们在原生 PostgreSQL 上就能运行，
并入 Mimus 靠的是打包、配置和统一运维，而不是改内核。

于是内核只开一扇门，留给会话型协议。见[架构](/docs/concepts/architecture/)。

## 难的是 ABI，不是代码 {#abi}

我们把 Percona 存储层补丁、OrioleDB 和 Babelfish 合到同一棵 PostgreSQL 18.6 源码树上，在一个实例里同时加载
MySQL、TDS、OrioleDB 和 `pg_tde`，各自的测试都通过了。能跑起来不是问题。

二进制兼容才是问题。Babelfish 改了解析节点的布局和编号；OrioleDB 重排了表访问方法接口。内核里只要带上其中
任何一个，现成的扩展包就会崩溃或报错，所有扩展都得针对 Mimus 重编。这样 Mimus 在每个构建矩阵里都会变成一个
独立的大版本。

所以[路线图](/docs/reference/verification/)是这样定的：

- **Mimus 1** 保持 PostgreSQL 的 ABI：协议钩子加 Percona 存储层补丁。支持 MySQL、Redis、etcd、S3，
  直接使用现有扩展包。
- **Mimus 2** 加入 SQL Server，接受自己独立的 ABI 和构建矩阵。
- OrioleDB 保持独立 flavor，等上游 PostgreSQL 提供它需要的接口。

## 还没证明的事 {#unproven}

Mimus 的卖点是：MySQL 或 SQL Server 客户端可以用上 PostgreSQL 扩展提供的能力，比如 PostGIS 几何类型、pgvector
检索、Citus 分布式。这一点还没有人测过。五套凭据体系的统一认证、故障切换时的行为、协议钩子本身的开销，也都还是
开放问题。[验证状态](/docs/reference/verification/)一页持续维护这份清单。

本站收集已有的东西，也标明还没有的东西。每个协议栏目都写明了它的来源项目进展到哪一步。
