---
title: "Lease、Watch 与历史"
description: "重启后按完整 TTL 重建、NOTIFY 只作提示、用锚点代际做压缩。"
weight: 30
icon: fa-solid fa-clock-rotate-left
---

> [!NOTE]
> 提炼自**设计 0007**（2026-10-08 接受）。

## 租约持久化与完整 TTL 重建 {#lease}

pgetcd 在 `etcd.leases` 表中持久化保存租约事实：租约 ID、128 位授予代次（`grant_hi`、`grant_lo`）、授予 TTL（`granted_ttl_sec`）、续租序号（`renew_seq`）以及挂载键数量与字节台账。单调时钟截止时间则保存在由受监管的 PostgreSQL 后台工作进程（通过 `pg_etcd` 预加载）管理的共享内存中。

判定租约是否到期前，扩展严格按“先 `etcd.meta`、后 `etcd.leases`”的顺序加锁，并先从较新的已提交 `renew_seq` 刷新共享内存状态。等待 PostgreSQL 行锁期间绝不持有共享内存锁。

当 PostgreSQL 或租约后台工作进程重启时，租户就绪探针（`/readyz`）先关闭；新的工作进程代次从 `etcd.leases` 重建运行时截止时间，并从重建完成时刻起为每个存活租约重新赋予完整的 `granted_ttl_sec`，随后才重新开放就绪状态。这一保守设计确保重启期间绝不会因时钟中断而提前误删租约及关联键，代价是每次重启可能将到期时间推迟至多一个完整 TTL。

## Watch 事件边界与唤醒提示 {#watch}

`etcd.events` 为每次 `PUT` 和 `DELETE` 保存完整的新元组与旧元组（`prev_*`），并在 `etcd.revision_manifest` 中记录每个修订的事件数与字节预算。网关的 Watch 服务通过 `etcd._tail_v2` 读取共享快照、核对清单预算、认证扫描水位，并仅在完整修订投递完毕后推进游标。

PostgreSQL 的 `LISTEN` / `NOTIFY` 消息仅作为唤醒提示。即使通知在极端情况下丢失，定期轮询（`watch.poll_interval_ms`）也会直接从持久事件表中补读，绝不会丢失事件或永久卡住流。流级进度广播（`watch_id = -1`）仅在该流上所有活动 Watch 均已追平时才发出；`Created` 响应仅确认注册成功，不代表历史事件已追平。

## 历史基线代次与原子压缩 {#history}

`Compact(rev)` 不原地改写历史事件，而是在同一个事务内先将修订号 `rev` 时刻的全部存活键写入 `etcd.history_anchor` 的新代次（`generation`），随后原子切换 `etcd.meta` 中的 `anchor_generation` 并将 `F = C = rev`，最后清理旧代次基线以及严格低于 `F` 的事件和清单。

边界修订号 `F` 本身的事件（包括 `DELETE` 墓碑）继续保留在 `etcd.events` 中。保留边界墓碑既确保了在修订号 `F` 上重建历史 `Range` 时能够正确遮蔽已删除的旧值，也使从 `F` 开始的 Watch 流仍能收到该删除事件。详见 [Watch、Lease 与历史](/docs/etcd/architecture/watch-lease/)。
