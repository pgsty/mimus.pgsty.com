---
title: "认证发布"
description: "为什么读请求要写屏障、响应要等同步提交、未知提交不重放。"
weight: 20
icon: fa-solid fa-stamp
---

> [!NOTE]
> 提炼自**设计 0006**（2026-10-08 接受）。

## 决策 {#decision}

在向客户端发出任何观察了数据库状态的 gRPC 响应前，pgetcd 强制执行以下两步：

1. **事务内认证（Certification）**：在 `pg_etcd` 内获取一致的锁后快照并读取状态。如果该请求在观察状态后没有产生自身的 WAL 写入（例如只读查询或比较结果为假的 `Txn`），则更新写入 WAL 的 `etcd.publication_barrier` 表。
2. **同步提交后发布（Publication）**：在网关的 Publisher 组件中暂存响应，并执行开启 `synchronous_commit = on` 的同步 `COMMIT`。只有当 `COMMIT` 正常成功且没有任何 PostgreSQL 警告时，才向 gRPC 流发送暂存的响应。
{.steps}

这一规则适用于 `Range`、只读或未命中分支的 `Txn`、Watch 创建（`Created`）、Watch 事件批次、Watch 进度通知、`MemberList`、`Status`，以及依赖状态的错误（`ErrCompacted`、`ErrFutureRev`、`ErrLeaseNotFound`）。

单次轮询周期内，同一个已认证快照可以供多个 Watch 流共享，但此前的认证屏障绝不能用来认证后来获取的新快照。

## 为什么读请求需要写屏障 {#reason}

在 PostgreSQL 同步流复制中，提交事务的后端会先写入本地 WAL 并使事务在本机共享内存中可见，**随后**才进入同步复制等待（等待同步备库刷盘确认）。如果管理员或故障在备库确认前取消了该等待（如 `pg_cancel_backend`）或导致主库中断，同一主库上的另一个后端执行普通 `SELECT` 时，就可能读到仅在本地可见、尚未同步到备库的数据。此时若发生主备切换，此前基于该 `SELECT` 发出的 etcd 响应就会违背线性一致性。

通过在读取快照**之后**向 `etcd.publication_barrier` 写入一条记录 WAL 的更新，并要求该事务自身的同步 `COMMIT` 无警告地完成，pgetcd 保证了同步备库不仅刷盘了该屏障记录的 LSN，也必然刷盘了该快照所观察到的全部更早 LSN。

普通 `SELECT`、空事务、读取 `pg_current_wal_lsn()`、写入 `UNLOGGED` 表或快照之前的旧屏障，都无法建立这一 WAL 因果顺序。其代价是每次读请求和状态相关错误都需要承担一次小规模 WAL 写入与同步提交开销。

## 未知提交结果的处理 {#unknown}

Publisher 在 `COMMIT` 结果明确前一直持有数据库连接和并发准入槽位。如果 `COMMIT` 失败、返回任何 PostgreSQL 警告（例如同步复制等待被取消的警告），或在收到明确结果前连接断开，网关都会丢弃暂存的响应并向客户端返回错误。

网关绝不会自动重放 `COMMIT` 结果未知的事务，因为该事务可能恰好在连接断开前已在服务端提交。客户端在超时或断连后重试时，应通过 `Txn` 条件比较或业务幂等键消除歧义。详见[事务与修订号](/docs/etcd/architecture/transactions/)。
