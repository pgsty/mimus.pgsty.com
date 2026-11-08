---
title: "事务与修订号"
description: "一个 etcd 请求如何变成一个只分配单个修订号的 PostgreSQL 事务。"
weight: 10
icon: fa-solid fa-right-left
---

`pg_etcd` 扩展在一个 PostgreSQL 事务内执行每个请求。网关中的 Publisher 组件管理该事务并暂存响应，只有在同步 `COMMIT` 成功且没有警告后，才将响应发送给客户端。

扩展在读取状态后写入 WAL，为这次观察建立认证记录；Publisher 等待同步提交完成后再发出结果。

## 执行顺序 {#algorithm}

执行前，网关将请求绑定到配置的租户，并检查输入大小与预检限制：

1. 启动 `READ COMMITTED` 事务，设置 `synchronous_commit = on`。
2. 锁定 `etcd.meta` 的唯一一行，并完成锁定命令。
3. 在锁等待结束后获取新快照。
4. 使用该快照执行请求。
5. 如果观察状态后没有产生适用的 WAL 变更，向 `etcd.publication_barrier` 写入认证屏障。
6. 向 Publisher 返回暂定响应。
7. 执行同步 `COMMIT`。
{.steps}

`COMMIT` 成功且没有警告后，Publisher 才发送响应。KV 变更、事件和修订清单在同一事务中原子提交。

在锁等待前获取的快照可能看不到前一事务刚刚提交的结果。因此，C 扩展内部将锁定命令与快照获取拆分为两个独立步骤；将它们合并进同一个 SQL CTE 无法获得所需的锁后快照。

当前实现同样在 `etcd.meta` 上锁定读请求。这使读写请求遵循同一套排序规则，但会将同一租户内的请求串行化。

## Txn 求值 {#txn}

锁定元数据前，扩展先校验所有分支的结构，包括未选中的分支。取得锁后新快照后，再据此评估 `compare` 条件并选择嵌套 `Txn` 分支。修改数据前，先检查所选状态、租约挂载、响应大小和完整修订预算。

所有选中的嵌套比较都使用这个初始快照，随后按顺序执行所选操作。因此，同一请求内后面的 `Range` 可以读到前面 `Put` 的写入结果。

在同一条选中的执行路径内，对同一个键重复 `Put`，或 `Put` 与 `DeleteRange` 范围重叠，都会返回 `InvalidArgument`。互斥分支（`success` 与 `failure`）可以引用同一个键。同一路径上范围重叠的多个 `DeleteRange` 允许执行。

各子响应保留其执行时的修订号。嵌套 `Txn` 响应沿用上游 etcd 的空响应头，其子响应保留各自的响应头。

## 修订号规则 {#revision}

在 `etcd.meta` 中，`R` 是当前 KV 修订号，`C` 是逻辑压缩修订号，`F` 是保留历史的基线修订号。初始状态为 `R = 1`、`C = -1`、`F = 0`。第一次 `Put` 产生修订号 `2`。即使写入值不变，`Put` 也会递增全局修订号 `R` 和键的 `version`。

请求在首次实际 KV 变更时分配 `R + 1`，同一请求内的后续 KV 变更共用该修订号。读取、空删除（`deleted = 0`）、仅修改租约的操作（`LeaseGrant`、`LeaseKeepAlive`、`LeaseTimeToLive`、`LeaseLeases` 或无挂载键的 `LeaseRevoke`）、`Compact` 以及回滚事务都不消耗 KV 修订号。

顶层 `Range` 将非正修订号（`<= 0`）视为当前修订。`Txn` 内的负修订号先与 `C` 比较，再作归一化：初始 `C = -1` 时，`Txn` 内的 `Range` 可以使用 `-1`，但 `-2` 会返回 `OutOfRange`（`ErrCompacted`）；执行 `Compact(0)` 后，`Txn` 内的 `-1` 也会被判定为已压缩。修订号 `0` 始终表示当前状态。

## 读取为什么需要写屏障 {#barrier}

PostgreSQL 可以在同步复制等待结束前让事务在本机可见。如果该等待被取消或中断，同一主机上的另一个后端就可能读到尚未满足响应发布条件的数据。

因此，读请求先观察状态，再向 `etcd.publication_barrier` 写入一条记录 WAL 的屏障变更。后续同步 `COMMIT` 正常完成时，其 WAL 刷盘与复制水位必然覆盖读请求此前观察到的全部记录。写请求可以直接使用自身的表变更 WAL。空事务、普通 `SELECT`、读取 LSN、写入 `UNLOGGED` 表或旧屏障都不能认证新的观察结果。

这一规则同样适用于比较结果为假的 `Txn`、依赖状态的错误（`ErrCompacted`、`ErrFutureRev`、`ErrLeaseNotFound`）、Watch `Created` 响应、进度通知、`Status` 和压缩水位。一个已认证快照可以供多个流使用，但不能据此授权后来取得的快照。设计背景详见[经认证的响应发布](/docs/etcd/design/certified-publication/)。

内部 SQL 响应封装包含 `certification = "performed"` 和 `publication = "requires_commit"`。这些字段仅表示事务内的 SQL 操作已经完成，不代表 `COMMIT` 已经成功。

## 错误与未知结果 {#unknown}

静态语法、大小限制或不支持方法的拒绝，可以在观察存储状态之前直接返回。依赖状态的错误必须与成功读取一样，经过认证屏障写入和同步 `COMMIT` 检查。内部 SQL 错误会直接中止事务。

Publisher 缓冲 DataRow 输出，并保留数据库连接和准入槽位，直到 `COMMIT` 结果明确。客户端断开不会取消正在进行的 `COMMIT`。`COMMIT` 失败或结果未知时，网关会扣留 gRPC 响应；`COMMIT` 期间出现任何 PostgreSQL 警告（包括同步复制等待被取消的警告）也会阻止响应发布。

切勿自动重放结果未知的 `COMMIT`。未收到成功响应不等于事务已回滚。应用在传输失败或超时后重试时，应通过业务幂等键或 `Txn` 条件比较消除歧义。

优雅关闭先停止接收新请求，进行中的操作保留连接所有权直到实际结束。如果排空等待超时时 `COMMIT` 仍未返回，其结果继续保持未知，该连接绝不会放回可复用连接池。

## 当前限制 {#constraints}

扩展拒绝子事务（`SAVEPOINT`）中的协议调用、单个顶层 SQL 事务内的多次逻辑调用，以及两阶段提交（`PREPARE TRANSACTION`），并在返回前再次检查 `synchronous_commit = on`。

跨请求批处理、事务内租约临时叠加状态，以及单个 SQL 事务内混合多个公开调用不属于 MVP 范围。故障切换场景下的端到端发布正确性还依赖主库隔离（fencing）与旧路由退役，详见 MVP 之后的 [HA 路线](/docs/etcd/design/ha-roadmap/)。

源码：`extension/pg_etcd.c`、`internal/pgstore/publisher.go`、`internal/pgflight/legacy_commit.go`。
