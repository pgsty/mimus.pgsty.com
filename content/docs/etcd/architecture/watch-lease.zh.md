---
title: "Watch、Lease 与历史"
description: "事件历史、Watch 推送、租约过期与逻辑压缩。"
weight: 20
icon: fa-solid fa-eye
---

Watch、租约和历史共用 pgetcd 的事务与修订模型。`etcd.events` 中的事件日志是持久状态；Watch 游标和租约截止时间则由已提交的 PostgreSQL 事实推导，保存在运行时中。

## 完整修订 {#watch}

每个租户网关运行一个 Watch 服务，同时最多执行一次事件读取。内部事件读取接口 Tail v2（`etcd._tail_v2`）在同一快照中读取元数据、事件和修订清单，核对事件数与编码大小预算，认证扫描高水位后再投递事件。

内部游标为 `(revision, sub)`，其中 `sub` 是修订内从 0 开始的事件序号。只有完整修订投递完成后，游标才向前推进。Watch 可以选择键范围或过滤事件类型，因此客户端看到的事件修订号允许存在间隔。

以下规则中，`R` 是当前修订号，`C` 是逻辑压缩修订号：

| 请求 | 结果 |
| --- | --- |
| `start_revision = 0` | 根据已认证的创建快照，从 `R + 1` 开始推送 |
| 显式指定 `start_revision > C` | 包含该修订号及后续修订上的匹配事件 |
| `0 < start_revision <= C` | 先完成创建，随后立即发送 `canceled = true` 且带 `compact_revision = C` 的响应 |
| `start_revision > R` | 等待未来提交到达该修订，在此之前不宣称已追平 |
{.wide}

`Created` 响应仅确认 Watch 已注册，不表示历史事件已投递完毕。如果一个大修订被拆分为多个 `WatchResponse` 片段，只有最后一个片段才标志该修订投递完整。

## 进度与背压 {#progress}

`WatchProgressRequest` 获取新的已认证修订号 `R`。流会先投递截至 `R` 的全部匹配事件；只有当该流上的所有活动 Watch 都已追平，且各自的 `start_revision` 允许该水位时，才广播 `watch_id = -1` 的进度响应。流上存在起始修订在未来或尚未追平的 Watch 时，会阻止这次广播。

自动单 Watch 进度（`progress_notify = true`）使用配置的时间间隔（`watch.progress_interval_ms`）。即使过滤后没有匹配事件，进度通知也始终代表一次已认证的扫描。

PostgreSQL `LISTEN` / `NOTIFY` 通知仅作为唤醒提示，无权直接推进游标。定期轮询（`watch.poll_interval_ms`）负责补偿丢失的通知。实现绝不用通知计数替代持久事件日志。

每个 watcher 队列都受消息数、字节数和滞后上限（`watch.queue_capacity`）约束。消费者处理过慢时，服务会以 `ResourceExhausted` 明确终止流，绝不静默丢弃事件，也不会将队列背压伪装成历史压缩。

流断开重连时，应使用该 Watch 最后一个完整事件的 `revision + 1`，或有效进度通知的 `header.revision + 1` 继续订阅。不要把 `Created` 响应头或无关 `Range` 的响应头当作此前事件已投递的证据。先执行完整 `Range` 重列（relist），再从 `range_header.revision + 1` 启动 Watch，也是有效的恢复方式。

## 租约事实与截止时间 {#lease}

`etcd.leases` 表中的持久行保存租约 ID、128 位授予代次（`grant_hi`、`grant_lo`）、授予 TTL（`granted_ttl_sec`）和已提交续租序号（`renew_seq`）。共享内存运行时保存后台工作进程代次、最近观察到的已提交 `renew_seq` 以及单调时钟截止时间。128 位授予代次可防止旧的到期任务误撤复用同一 64 位 ID 的新租约。

所有引用租约的调用都先锁 `etcd.meta`，再锁 `etcd.leases` 行。判定租约是否到期前，会先从更新的已提交 `renew_seq` 刷新共享内存状态。等待 PostgreSQL 行锁期间，扩展绝不持有共享内存自旋锁或 LWLock。

`LeaseKeepAlive` 续租成功必须经过独立的同步 `COMMIT`；回滚事务绝不会延长运行时截止时间。后台工作进程观察到新的已提交 `renew_seq` 后，会从观察时刻起保守地赋予一个完整 TTL。

到期处理在事务内再次核对租约 ID、授予代次、`renew_seq` 和工作进程代次，随后原子地撤销租约并删除仍挂载其上的全部键。若有挂载键被删除，这些删除事件共用一个新修订号 `R + 1`；若无挂载键，则不递增 `R`。

`etcd.leases` 上的挂载台账在键挂载前限制未来撤销操作的规模（`max_keys_per_lease = 4096`，`max_lease_revoke_bytes = 8388608`），详见[兼容性](/docs/etcd/compatibility/#limits)。

## 工作进程恢复 {#worker}

通过 `shared_preload_libraries` 加载 `pg_etcd` 后，启动器会为 `pg_etcd.lease_databases` 中列出的每个数据库监管一个已连接的后台工作进程（最多支持 8 个数据库）。工作进程建立连接后绑定目标数据库，运行时不能切换到其他数据库。

PostgreSQL 重启或工作进程重启时，租户就绪状态先关闭；新的工作进程代次从 `etcd.leases` 重建运行时租约状态，并从重建完成时刻起为每个保留的租约重新赋予完整的 `granted_ttl_sec`。只有重建成功后，租户就绪状态才重新打开。工作进程槽位不足、缺少扩展或 ABI 不匹配时，`/readyz` 保持未就绪（`503`）。

这一保守策略以延迟到期换取重启期间绝不提前误删租约。单次故障最多可能额外延长一个完整 `granted_ttl_sec` 加恢复时间；反复故障时没有固定的最晚到期上限。这与上游 etcd 检查点扣减剩余 TTL 的行为不同。

## 压缩与历史 {#history}

在 `etcd.meta` 中，`C` 是逻辑压缩修订号，`F` 是物理历史下界。初始状态为 `R = 1`、`C = -1`、`F = 0`。第一次压缩后满足 `0 <= F <= C <= R`。

`Compact` 推进 `C`，不消耗 KV 修订号。当前同步实现先在 `etcd.history_anchor` 中构造完整的新历史基线代次，在同一事务内发布该代次并设置 `F = C`，随后删除 `etcd.events` 和 `etcd.revision_manifest` 中严格低于 `F` 的记录以及旧基线代次。

历史基线保存修订号 `F` 时刻的全部存活键。指定历史修订号 `rev`（`C <= rev <= R`）的 `Range` 查询会结合 `F` 处的基线与 `(F, rev]` 区间的事件重建状态。修订号 `F` 本身的事件（包括删除墓碑）继续保留在 `etcd.events` 中供 Watch 读取，确保边界处的删除墓碑仍能遮蔽更早的值。

若基线构建失败或事务回滚，`F` 与 `C` 保持不变。虽然 `Compact` 在 protobuf 请求中接收 `physical` 布尔字段，但 `Compact(physical = true)` 不宣称提供操作系统级物理磁盘空间回收语义，内部表清理在 PostgreSQL 事务内同步完成。另见[表结构](/docs/etcd/architecture/schema/)与[兼容性](/docs/etcd/compatibility/)。

源码：`internal/watch/`、`extension/pg_etcd.c`、`extension/pg_kvcore/lease_worker.c`、`extension/pg_kvcore/lease_runtime.c`。
