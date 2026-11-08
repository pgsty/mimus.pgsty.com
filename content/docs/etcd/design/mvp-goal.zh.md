---
title: "MVP 目标（v0.1.0）"
description: "pgetcd v0.1.0 已批准的 MVP 范围、精简发布清单和验证原则。"
weight: 90
date: 2026-11-08
icon: fa-solid fa-flag-checkered
---

> [!NOTE]
> 用户于 2026-11-08 批准。本目标取代 0119 完工目标和"P3 OPEN"，成为当前完成条件，适用于 `v0.1.0-rcN` 各候选；当前候选是 `v0.1.0-rc2`（提交 `81691bc`）。本页提炼自伴生站记录 0357，原记录保留为历史，不再更新。目标为何改变，见 [2026-11-08 状态评审](/docs/etcd/design/review-2026-11-08/)。

## 完成条件 {#done}

当前唯一的完成条件是 MVP 发布候选 `v0.1.0-rcN`。达到后停止工作并向用户汇报，不自动进入后续阶段。0119 目标和 P3 保留为以后决策的参考资料。

## 通用原则 {#principles}

pgredis、pgetcd 和 pgsilo 使用相同的原则。

- **范围冻结。** 只做列出的工作项，以及阻断 MVP 的问题修复。不新增功能、测试层级、证据格式或基础设施。
- **记录。** 每个工作日最多一份简短工作记录。状态页只写现状和已知问题，不写流水账。
- **授权边界。** 推送、创建远程仓库、发布软件包或镜像、部署站点，都需要用户单独授权。可以在本地分支提交。
- **性能。** 公布实测的基线数字和测试环境，不设 SLA，性能不作为阻断发布的门槛。

## 验证方式 {#verification}

验证要与 MVP 相称：只做几分钟内能跑完的功能测试和冒烟测试，整份发布清单在一两个小时内跑完。不做以下测试，也不把它们列为 MVP 之后的门槛：长时间稳定性或耐久运行、全量插桩矩阵、多轮重复基准、需要重建大型外部环境的一致性测试、追查罕见偶发问题根因的诊断批次。以后确有需要，由用户单独提出。

- 候选冻结后完整执行一遍清单；开发期间只执行受改动影响的清单项。每项记为"通过""失败"或"不适用"，并写明命令和原始输出的保存位置。
- 失败项要么修复，要么列入已知问题并标明是否阻断发布，由用户决定。
- 取消：双线独立复核，因"旧结果不能证明修改后的源码"而触发的全量重验，不可变证据 epoch，配对反例，双端归档回读，以及对测试设施本身的测试。
- 保留：不隐藏失败，不悄悄豁免；正确性不变量不变：同步 `COMMIT` 成功后才发布响应，不重放未知 `COMMIT`，权限边界不变。结果只属于实际执行的候选。

## 支持范围 {#scope}

`v0.1.0` 支持：

- 单个 PostgreSQL 18 主库；每个租户一个网关进程；客户端通过 mTLS 连接。
- P2 验收过的 API：`Range`、`Put`、`DeleteRange`、`Txn`、`Compact`（仅逻辑压缩）、`LeaseGrant`、`LeaseRevoke`、`LeaseTimeToLive`、`LeaseLeases`、`LeaseKeepAlive`、`Watch`、`MemberList`、`Status`。`v0.1.0-rc2` 起另外支持 `Alarm` 列表查询，让 `etcdctl endpoint health` 正常工作。

P2 结果属于 2026-10-08 的冻结候选，只用来界定 API 范围；每个发布候选都要自己执行一遍清单。

目标场景：

- 使用 etcd Go `clientv3` 或 `etcdctl` 的应用。
- 小规模集群或开发测试集群中的 Kubernetes apiserver 存储。

不支持：

- **HA 语义。** PostgreSQL 主库切换后，由运维人员重启网关。不提供 fencing，也不保证切换期间的响应一致性。
- **其他 RPC。** `RangeStream`、物理 `Compact`、Auth/RBAC、成员变更、其余 Maintenance 接口（Snapshot、Defragment、Hash、告警激活）以及 Lock/Election。
- **HTTP/JSON 网关，因而也不支持 Patroni。** Patroni 的 `etcd3` 客户端通过 HTTP/JSON 网关访问 etcd，这部分列入 MVP+1。将来让 pgetcd 给 Patroni 当 DCS 时，承载 pgetcd 的 PostgreSQL 必须是另一个集群：Patroni 集群用自己承载的 DCS，故障切换时会形成循环依赖。
- 从库读、单个 PostgreSQL 实例超过 8 个租户库、原地升级迁移、性能 SLA。

## 工作项 {#work-items}

| 工作项 | 结果 |
| --- | --- |
| 冻结 P3 native 路线，候选树作为研究资料保留 | 已完成；见[冻结的 native 路线](/docs/etcd/design/native-line/) |
| 根目录源码入库；干净检出要能构建网关和扩展并通过单元测试 | 已完成（`f01c777`、`4241ec7`、`b3d0bd2`） |
| `go test` 与 `go vet` 清零；隔离仅属于 P3 的测试；确认网关默认路径不启用 P3 组件 | 已完成（`ff6f7e1` 至 `7e43446`） |
| 以根目录 Go 1.27.3 源码为发布基线，在 Linux 上执行清单 | `v0.1.0-rc1` 和 `v0.1.0-rc2` 均已完成 |
| 版本号 `0.1.0`，Linux amd64/arm64 网关包和 PostgreSQL 18 扩展包，范围页，本地 tag | 已完成；`v0.1.0-rc2` 指向 `81691bc` |
{.wide}

## 发布回归清单 {#checklist}

| 项目 | 内容 |
| --- | --- |
| Go 构建与检查 | `go build ./cmd/...`、`go test ./...`、`go vet ./...` |
| 扩展 | 扩展构建与 SQL 测试套件 |
| Watch 与网关 | 在真实 PostgreSQL 上执行 Watch/网关 race 集成测试 |
| 官方客户端 | etcd 3.6 和 3.7 官方客户端探针 |
| 主库切换冒烟 | 手工 promote 新主库后重启网关，确认客户端能重新连接、已提交的数据完整；只验证运维要求 |
| 性能 | 一组基础数字，跑一次，只作记录 |
{.wide}

P1 混合模型审计（10 万次调用）已在 `v0.1.0-rc1` 上通过，以后不再要求。Kubernetes conformance 不在 MVP 验证范围内；`v0.1.0-rc1` 上，上游 `k8s.io/apiserver` 存储探针在 1.36 和 1.37 各通过 65 项，可作参考。

## 推迟到 MVP 之后 {#deferred}

- **HA 支持**：需要时再定义范围和验证方式。
- **HTTP/JSON 网关与 Patroni 验证**（MVP+1）。
- `RangeStream` 等尚未实现的 RPC。
- 安全专项复核。
- Mimus 共享运行时。
