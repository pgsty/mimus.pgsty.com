---
title: etcd
description: "通过 pgetcd 网关提供 etcd v3 gRPC，修订号与租约都保存在表中。"
weight: 70
icon: fa-solid fa-circle-nodes
sidebar_root_for: self
menus:
  main:
    identifier: docs-etcd
    parent: docs
    weight: 70
    params:
      icon: fa-solid fa-circle-nodes
cascade:
  theme_color: '#4c4ca6'
  theme_color_dark: '#a9a9f2'
---

`etcdctl`、`clientv3` 等 etcd v3 客户端通过双向 TLS 的 gRPC 连接 **pgetcd** 网关。网关在 `pg_etcd` 扩展里执行
每个请求。键、修订号、事件历史和租约都保存在 PostgreSQL 表中，同步提交成功之后才返回响应。

| 项目 | 说明 |
| --- | --- |
| 状态 | **候选版本。**`v0.1.0-rc2`（提交 `81691bc`）是本地 tag；仓库没有远程，未公开发布。生产级高可用属于 MVP 之后的工作。 |
| 端口 | gRPC + mTLS，2379（`listen`）；诊断 HTTPS，示例中为 2381（`diagnostics_listen`）。两项都是必填配置。 |
| 网关 | `pgetcd`，Go，etcd API 3.7.2，静态二进制；每个租户一个进程 |
| 扩展 | `pg_etcd`，C；schema `etcd`，7 张表；每个库一个 Lease 后台进程，最多 8 个库 |
| 内核补丁 | 不需要；可在原生 PostgreSQL 18 上运行 |
| 许可证 | Apache-2.0；etcd API 与客户端作为依赖使用 |
{.fields}

## etcd 如何映射到 PostgreSQL {#mapping}

- **每个请求是一个 `READ COMMITTED` 事务。**先锁住唯一的 `etcd.meta` 行，再取新快照并求值。
- **修订号**是 meta 行里的计数器，不用序列。同一请求的所有变更共用一个修订号；回滚不消耗修订号。
- **读请求**也会写一条记 WAL 的发布屏障，所以读响应和写响应一样，在同步提交之后才发出。提交结果未知时绝不重放。
- **Watch** 从 `events` 表按完整修订号推送。`NOTIFY` 只是唤醒提示，丢失的通知靠轮询找回。
- **租约**是表中的行。重启后每个租约重新获得完整 TTL：故障只会推迟过期，不会导致提前过期。
- **Compact** 是逻辑压缩。`MemberList` 与 `Status` 报告一个逻辑成员。

## 支持的 API {#api}

`Range`、`Put`、`DeleteRange`、`Txn`、`Compact`（逻辑）、`LeaseGrant`、`LeaseRevoke`、`LeaseTimeToLive`、
`LeaseLeases`、`LeaseKeepAlive`、`Watch`、`MemberList`、`Status`。

未实现：Auth、User、Role 类 RPC，成员变更，其他 Maintenance RPC，Lock 与 Election，以及 HTTP/JSON 网关。
没有 HTTP/JSON 网关，Patroni 目前还不能把 pgetcd 用作 DCS。

## 来源与署名 {#source}

pgetcd 由 PGSTY 与 pgetcd 贡献者开发。etcd 是云原生计算基金会（CNCF）的项目；Mimus 与 etcd 项目无关联。

本栏目的页面改编自 pgetcd 配套文档，© PGSTY 与 pgetcd 贡献者，CC BY 4.0；见[许可与署名](/about/license/#adapted)。
