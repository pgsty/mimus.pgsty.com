---
title: "以 PostgreSQL 为权威"
description: "一个 Go 网关加一个扩展；每个请求先锁 meta 行再取新快照；不用序列。"
weight: 10
icon: fa-solid fa-landmark
---

> [!NOTE]
> 提炼自**设计 0005**（2026-10-08 接受，依据 2026-10-05 架构 v1.0）。

## 决策 {#decision}

pgetcd 将 etcd v3 服务端拆分为无状态的 Go 协议网关（`pgetcd`）与单一 C/PGXS 扩展（`pg_etcd`，内部辅助模块 `pg_kvcore` 静态链接进同一个共享库）。实现以 PostgreSQL 18 为基线。

所有权威状态——当前修订号 `R`、压缩修订号 `C`、历史下界 `F`、存活 KV 行、完整事件历史、修订清单、租约记录与集群身份——全部保存在租户数据库内记录 WAL 的普通 PostgreSQL 表中。协议读写请求均路由至 PostgreSQL 主库。

每个逻辑 etcd 请求在一个 `READ COMMITTED` 事务中执行：

1. 锁定 `etcd.meta` 中的唯一一行（`SELECT ... FOR UPDATE`）。
2. 在锁等待结束后获取新的 PostgreSQL 快照。
3. 基于该快照执行请求。
4. 若请求产生了至少一次实际 KV 变更，仅分配一个主修订号（`R + 1`）；读取、空删除、仅修改租约的操作、`Compact` 或事务回滚均不消耗修订号，也不会留下已提交修订号的间隙。
{.steps}

## 为什么不用序列和网关缓存 {#reason}

PostgreSQL 的 `SEQUENCE`（`nextval`）在事务提交顺序之外推进：如果两个并发事务先后调用 `nextval` 但按相反顺序提交，或者其中一个事务回滚，已提交数据的修订号就会出现乱序或空洞，直接破坏 etcd Watch 游标推进和 `Txn` 修订号比较语义。

同理，如果在 Go 网关内存中缓存当前修订号或独立维护租约到期时钟，一旦两个网关进程共享同一个租户数据库，或者网关进程重启，状态就会失步。将 `etcd.meta` 与 `etcd.leases` 保存在记录 WAL 的持久表中，使 PostgreSQL 成为跨网关重启与多网关部署的唯一事实来源。

将 `pg_kvcore` 保持为 `pg_etcd` 的内部静态模块，则避免了在第二个真实消费方出现前过早固化第二层公开 C/SQL ABI。

## 代价与权衡 {#tradeoffs}

按请求锁定 `etcd.meta` 提供了严格的单租户串行顺序与简洁的锁后快照不变量，但代价是将同一租户数据库内的请求串行化。

每次数据变更都会将当前 KV 状态、完整新旧事件元组和修订清单写入 WAL，因此依赖 PostgreSQL 常规 `VACUUM` 清理旧行版本以及后台工作进程容量。跨请求合批（batching）与表分区需要单独设计与验证，不在 MVP 范围内。详见[事务与修订号](/docs/etcd/architecture/transactions/)与[表结构](/docs/etcd/architecture/schema/)。
