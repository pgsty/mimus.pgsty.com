---
title: "恢复设计"
description: "时间点恢复与修订号日志。已设计，不在当前版本中。"
weight: 60
icon: fa-solid fa-life-ring
---

> [!IMPORTANT]
> 离线协议恢复工具（`pgetcd-restore`）与按网关持久化的发布修订号日志（`PGETCD_REVISION_JOURNAL`）是在 P3 研究候选（`1212/v5` 与 `1216/v4`，2026-10-14）中完成的原型设计与验证，**不包含在 MVP 发布源码树（`v0.1.0-rc1`、`v0.1.0-rc2`）中**。本页记录其设计原理，作为 MVP 之后的恢复路线参考。

## 为什么物理 PITR 需要重建协议基线 {#problem}

当 PostgreSQL 从物理基础备份恢复并重放归档 WAL 至指定时间点（时间点恢复，即 PITR）时，恢复后的数据库修订号 `R_restored` 往往低于故障前网关已经向客户端返回过的最高修订号 `R_exposed`。

如果网关直接在 `R_restored` 上重新开放流量：

- 后续写入会复用 `R_restored + 1 .. R_exposed` 之间的修订号并写入不同的键值，直接破坏 etcd 修订号单调递增不变量。
- 持有 `R_exposed` 游标的 Watch 客户端要么一直空等未来修订号，要么静默错过状态回退。

因此，安全的协议恢复必须先取得可信的已暴露修订号上界 `R_exposed`，将数据库的当前修订号与压缩修订号直接推高到 `max(R_exposed, R_restored)` 之上，并更换逻辑 `cluster_id` 与 `member_id`，使客户端能够识别出集群身份变更并重新全量列举（relist）。

## 网关发布修订号日志（设计 0030） {#journal}

如果原 PostgreSQL 主库在排空流量后仍可在维护模式下访问，运维人员可以直接读取其最终的 `etcd.meta.revision`。但如果主库存储介质损毁，仅凭早期物理备份无法得知崩溃前各网关究竟向客户端暴露到了哪个修订号。

设计 0030（在候选 `1216/v4` 中实现原型）通过可选的网关发布修订号日志（`PGETCD_REVISION_JOURNAL`）解决这一问题：

1. 网关启动时，在开放客户端监听端口前先将源数据库与集群身份写入本地日志文件。
2. 每次同步 `COMMIT` 正常完成后，包装层先将新的最高修订号写入日志文件并完成 `fsync`，**随后**才向客户端返回 KV、Lease、Watch 或诊断结果。
3. 若日志写入或刷盘失败（例如磁盘空间不足 `ENOSPC`），包装层会扣留已提交的 gRPC 响应，并拒绝后续 SQL 调用。
{.steps}

在源库丢失后的恢复流程中，运维人员收集所有曾服务该租户的网关日志文件，将它们与通过 `pg_verifybackup` 校验的物理备份清单合并（`pgetcd-restore export-journals`），无需连接原主库即可导出保守的已暴露修订号上界 `R_exposed`。

## 事务内协议基线重建（设计 0029） {#restore}

PostgreSQL 在维护模式下完成物理 PITR 后（设置 `shared_preload_libraries = ''` 暂不启动租约后台工作进程），设计 0029（在候选 `1212/v5` 中实现原型）在一个 `READ COMMITTED` 事务内执行协议基线重建（`pgetcd-restore restore`）：

1. 锁定 `etcd.meta` 并获取新快照。
2. 核对恢复库的系统标识符（system identifier）及原逻辑身份与导出清单一致。
3. 计算新基线修订号 `R_new = max(R_exposed, R_restored) + 1`，并检查 64 位整数溢出。
4. 将 `etcd.kv` 中的全部当前存活键值复制为 `etcd.history_anchor` 中的全新基线代次。
5. 将当前修订号 `R`、压缩修订号 `C` 和历史下界 `F` 统一设为 `R_new`。
6. 删除 `etcd.events`、`etcd.revision_manifest` 中的旧事件记录以及旧的 `etcd.history_anchor` 代次。
7. 在 `etcd.meta` 中生成全新的 `cluster_id` 与 `member_id`，同时完整保留 `etcd.kv` 当前数据与 `etcd.leases` 持久租约事实。
8. 更新 `etcd.publication_barrier` 并完成同步 `COMMIT`。
{.steps}

随后启用 `pg_etcd` 预加载并重启 PostgreSQL，租约工作进程以新代次为保留的租约重建完整 TTL。客户端重连网关时会观察到新的 `cluster_id` 与 `compact_revision = R_new`；低于 `R_new` 的旧 Watch 游标会立即收到已压缩取消响应（`compact_revision = R_new`），触发客户端（如 `kube-apiserver`）在 `R_new` 处重新列举并从 `R_new + 1` 恢复订阅。

## 原型验证与后续工作 {#evidence}

在基于 PostgreSQL 18.6 的 Linux amd64 单容器测试中（2026-10-14）：

- **设计 0029（`1212/v5`，6/6 PASS）**：客户端观察到修订号 `10` 后，将通过 `pg_verifybackup` 校验的物理备份恢复至修订号 `7`；协议恢复建立新基线 `11` 并更换集群/成员身份，旧 Watch 游标被取消，存活租约按完整 TTL 重建，下一条 Watch 写入事件从修订号 `12` 正常投递。注入末尾屏障约束失败（`SQLSTATE 23514`）时，七张表完整原子回滚。
- **设计 0030（`1216/v4`，8/8 PASS）**：停止源 PostgreSQL 进程后，使用两份网关日志（上界分别为 `10` 和 `11`）完成离线导出，将物理恢复点 `7` 重建至基线 `12`；在独立的日志写满（`ENOSPC`）测试中验证了 SQL 提交后扣留 gRPC 响应并阻断后续写入。

将 `pgetcd-restore` 与修订号日志纳入未来正式版本，还需将该 CLI 工具合入主发布分支、建立跨主机网关日志清单管理机制，以及串联恢复后的证书与身份重登记流程。
