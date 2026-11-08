---
title: D2 两类协议，两种接入方式
description: 会话型数据库协议由内核协议钩子接入；Redis、etcd、S3 这类服务型协议由网关接入，不改内核。
weight: 20
icon: fa-solid fa-route
---

| 状态 | 日期 | 适用 |
| --- | --- | --- |
| 已采纳 | 2026-11-07 | 所有协议 |

## 背景 {#context}

Mimus 要接的协议差别很大：

- MySQL、SQL Server 的客户端建立一个连接就是一个会话，有事务、会话变量和自己的认证。
- Redis、etcd、S3 的客户端则是海量短请求，或者长连接上的订阅和 watch。

pg_redis、pg_etcd、pgsilo / `pgs3` 这几个项目已经各自让 PostgreSQL 说 Redis、etcd、S3 协议。问题是：它们要不要和 MySQL 一样走内核钩子？

## 决定 {#decision}

协议分两类，内核只为第一类开口子：

| 类别 | 协议 | 接入方式 | 内核补丁 |
| --- | --- | --- | --- |
| 会话型数据库协议 | PostgreSQL、MySQL、TDS | postmaster 多监听一个端口，把连接交给扩展驱动的普通后端进程 | 要：通用协议钩子，见 [D3](/docs/design/mysql-hook/) |
| 服务型 API 协议 | Redis RESP、etcd v3、S3 HTTP，将来可能有 MongoDB | 网关：PostgreSQL 之外的网关进程（pgredis、pgetcd 是 Go 网关 + C 扩展；pgsilo 是 Silo 的 Go S3 服务），或 PostgreSQL 内的后台进程（`pgs3`） | 不要：数据模型与语义在扩展里，网关通过普通 SQL 访问 |
{.wide}

服务型协议并入 Mimus 靠的是集成：一套配置、统一的角色、端口规划、高可用与监控，而不是改内核。

## 考虑过的方案 {#options}

- **服务型协议也走协议钩子。** 不采用。PostgreSQL 一个连接对应一个后端进程，Redis、etcd 客户端动辄上万个连接，进程模型扛不住，必须由网关多路复用到连接池上。
- **会话型协议也走网关**（类似一个 MySQL 代理把语句翻译成 SQL 转发）。不采用。会话状态（事务、会话变量、预编译语句、`autocommit`）跨一层代理很难保持一致，而协议钩子让 MySQL 会话就是一个真正的 PostgreSQL 后端会话。

## 依据 {#evidence}

- 协议钩子补丁 12 个文件、+357/−18 行，补丁里没有任何 MySQL 专属代码。它在 IvorySQL 5.6、OrioleDB、Percona 18.4.2、Babelfish 6.2 内核上都能工作。
- `pgs3`（Rust 后台进程，HTTP 端点）的现成包在原生 PG 18.6、协议钩子内核、Babelfish、OrioleDB 和合并底座上都能启动，对未签名请求返回 403，说明 S3 协议层正常应答。
- pgredis、pgetcd 的网关通过普通 SQL 访问扩展，不依赖任何内核补丁。

## 代价 {#consequences}

- 网关是额外的进程，要单独部署、监控，并参与高可用切换。这些集成工作还没做。
- 各协议的默认端口与同机的 Pigsty 组件冲突：etcd 2379、S3 9000、Redis 6379。需要一套 Mimus 自己的端口规划，见[端口规划](/docs/intro/ports/)。
- 每种协议各有一套认证：MySQL `caching_sha2_password`、TDS 登录、Redis ACL、etcd、S3 SigV4。怎样统一映射到 PostgreSQL 角色尚未设计，见[认证与角色](/docs/intro/auth/)。

## 未决 {#open}

- S3 有两套实现：pgsilo（Silo 的 PG 后端）和 `pgs3`（进程内），默认只留一个，见 [D11](/docs/design/open-questions/#s3)。
- MongoDB 走 DocumentDB 加网关，还在规划中。
