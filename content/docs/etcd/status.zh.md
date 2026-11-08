---
title: "状态"
description: "当前候选版本、测试结果、已知问题与 MVP 剩余工作。"
weight: 80
icon: fa-solid fa-flask-vial
---

`pgetcd` 当前处于**候选版本**状态。项目于 2026-11-08 批准 [MVP 目标](/docs/etcd/design/mvp-goal/)：发布候选 `v0.1.0-rcN` 是唯一的当前完成条件，P3 高可用和 native 运行时工作移出当前范围。

## 当前候选版本 {#candidate}

| 项目 | 说明 |
| --- | --- |
| 状态 | **候选版本** |
| 本地标签 | `v0.1.0-rc2`，指向 `main` 分支提交 `81691bc`；验证于 2026-11-08 在该提交上执行 |
| 已被取代 | `v0.1.0-rc1`，提交 `250df4c` |
| 发布状态 | 只有本地 tag 和本地压缩包；仓库没有远程，未公开发布 |
| 工具链与底座 | Go `1.27.3`（`CGO_ENABLED=0`）、etcd API/client `3.7.2`、gRPC `1.84.0`、`pgx` `5.11.0`、PostgreSQL `18.6` |
| SQL ABI 与 schema | 产品版本 `0.1.0`、扩展版本 `0.1.0`、SQL ABI `1`、schema `2`、对外声明 etcd 版本 `3.6.0` |
{.fields}

## 相对 rc1 的修复 {#fixed}

- **负载下的就绪状态**（提交 `fad4d2f`、`db0577b`）：每秒一次的就绪检查改走一个专用槽位。客户端请求遇到发布槽位全忙时，最多排队 5 秒，而不是立即失败。并发达到或超过 `pool_size` 时，网关不再报告 `tenant is not ready`。就绪状态每次变化都会写一条日志。
- **`etcdctl endpoint health`**（提交 `81691bc`）：`Maintenance.Alarm` 的列表查询返回空列表，`endpoint health` 显示 healthy。告警的激活和解除仍返回 `Unimplemented`。

## 验证结果 {#regression}

`v0.1.0-rc2` 的验证于 2026-11-08 在提交 `81691bc` 的干净检出上执行，按 [MVP 目标](/docs/etcd/design/mvp-goal/#checklist)中的精简清单进行。环境为 Linux amd64（Ubuntu 26.04）上的 PostgreSQL 18.6 容器，网关使用默认的 `pool_size = 32`。

| 检查项 | 平台 | 结果 | 说明 |
| --- | --- | --- | --- |
| `go build ./cmd/...`、`go vet ./...`、`go test ./...` | amd64 | 通过 | vet `0` 条；`5,176 PASS / 0 FAIL / 49 SKIP`（SKIP 均为需要专用夹具的集成测试） |
| 扩展构建与 SQL 套件 | amd64 | 通过 | P1 的 12 个 SQL 套件、P2 KV 输出套件和 1,001 次持久 Tail 调用 |
| Watch 与网关 race 集成 | amd64 | 通过 | `89 PASS`；wake 与轮询兜底场景通过 |
| 官方 `etcdctl` 3.6.15 / 3.7.2 探针 | amd64 | 通过 | `50 PASS / 0 FAIL`，包括 `endpoint health` |
| 几分钟的并发压测 | amd64 | 通过，有一项已知问题 | 64 并发写 10 万次（171 秒）、128 并发写 10 万次（168 秒）、128 并发读 5 万次（88 秒）：被拒绝的请求 `0`，就绪撤销 `0` 次；长连接 Watch 始终没有断开，但事件有延迟（已知问题 1） |
| 主库切换冒烟 | amd64 | 通过 | 崩溃停止主库，promote 同步备库后重启网关用时 `1.03 秒`；`52/52` 次已确认写入全部保留 |
| 安装冒烟 | amd64、arm64 | 通过 | 4 个 `tar.gz` 在原版 `postgres:18.6` 上完成安装、`CREATE EXTENSION`、就绪检查和读写 |
| Kubernetes conformance | — | 不在 MVP 验证范围内 | 参考：`rc1` 上 `k8s.io/apiserver` 0.36.4 和 0.37.1 的存储探针各通过 `65` 项 |
{.wide}

P1 混合模型审计（10 万次调用）已在 `rc1` 上通过，不再属于清单。`rc1` 的完整结果见[发布记录](/docs/etcd/releases/)。

> [!IMPORTANT]
> 主库切换冒烟只验证手工运维步骤：promote 同步备库，把 `PGETCD_DSN` 指向它，然后重启网关。`pgetcd` `v0.1.0-rc2` 不提供自动 fencing，也不保证切换期间的响应一致性。

## 性能数字 {#performance}

在 `v0.1.0-rc2`（提交 `81691bc`，Linux amd64，2026-11-08）上测量一次。拓扑为两个网关（默认 `pool_size = 32`）、一个 PostgreSQL 18.6 主库和同机的一个同步备库，工具为 etcd `v3.6.15` 自带的 `benchmark`。这些是观测值，不是 SLA。

| 负载 | 吞吐（次/秒） | p50 延迟 | p99 延迟 | 被拒 |
| --- | --- | --- | --- | --- |
| `Put` 256 B，1 个客户端 | `628` | `1.6 ms` | `2.7 ms` | `0` |
| `Range`（线性一致），1 个客户端 | `734` | `1.3 ms` | `2.4 ms` | `0` |
| `Put` 256 B，64 个客户端 | `585` | `72 ms` | `538 ms` | `0` |
| `Put` 256 B，128 个客户端 | `595` | `185 ms` | `586 ms` | `0` |
| `Range`（线性一致），128 个客户端 | `569` | `231 ms` | `248 ms` | `0` |
{.wide}

## v0.1.0-rc2 已知问题 {#known-issues}

| # | 问题 | 影响与规避 |
| --- | --- | --- |
| 1 | 持续高写入时 Watch 事件延迟 | Watch 读取器每次 `_tail_v2` 调用只读一个修订，每次都是一个要拿元数据锁并等同步 `COMMIT` 的事务，而且与客户端请求共用槽位。写入接近吞吐上限时读取会落后；连接不会断开，写入回落后会追上。在 `81691bc` 上实测：128 并发、52 秒写入 3 万次后，Watch 在 24 秒后才送达最后一个事件。空闲时事件立即送达。 |
| 2 | 吞吐约 600 次/秒，读也计算在内 | 读同样要获取 `etcd.meta` 锁、写发布屏障并等同步 `COMMIT`。超出发布槽位的请求最多排队 5 秒，仍未轮到才返回 `ResourceExhausted`。 |
| 3 | 扩展包需要 `glibc` 2.38 及以上 | 预编译扩展包面向 Debian 13 / Ubuntu 24.04 及以上和 PostgreSQL 18。EL8/EL9、Debian 12、Ubuntu 22.04 需要从源码构建；暂时没有 RPM 和 DEB 包。 |
| 4 | Kubernetes conformance 不在 MVP 验证范围内 | `rc1` 上的上游存储探针各通过 `65` 项，只作参考。 |
| 5 | 历史 SQL/P2 测试驱动需要修补路径 | `tests/sql/run-p1-native.py` 仍按 P1 的 2 MiB 输出上限断言，并写死 macOS `.dylib` 后缀；P2 驱动写死了 Homebrew 路径。 |
| 6 | 启动日志过时 | 启动日志仍打印 `"P1 incomplete"`。 |
| 7 | arm64 验证范围较小 | `rc2` 在 `linux/arm64` 上只做了打包和安装冒烟；`rc1` 还运行了 Go 单元测试和扩展 SQL 套件。 |
{.wide}

## 前序冻结候选（2026-10-08） {#frozen-candidate}

在根目录升级到 Go `1.27.3` 之前，2026-10-08 的冻结候选（`0.1.0-p1`、Go `1.27.1`、PostgreSQL `18.6`）完成了 P0（17 项）、P1（22 组）和 P2（20 组）验收：

- **P1 混合模型审计**：在单主库上执行 `1,000,000` 次 KV 与 Lease 混合操作，由独立模型和两条 Watch 流审计。
- **P2 Kubernetes 存储套件**：`1.36.4` 上 `1,219 PASS / 0 FAIL / 8 SKIP`，`1.37.1` 上 `1,196 PASS / 9 FAIL / 4 SKIP`（`1.37.1` 的 9 项失败都属于已声明不支持的 `RangeStream` 和物理 `Compact`）。
- **P2 选定 Kubernetes conformance**：`1.36.4` 通过 `446` 项，`1.37.1` 通过 `462` 项，运行时无跳过。

这些结果界定了 MVP 的 API 范围，但不能证明更新的 `v0.1.0-rc2` 二进制。

## MVP 之后 {#roadmap}

[MVP 目标](/docs/etcd/design/mvp-goal/#deferred)推迟了以下事项：

- **HA 支持**：需要时再定义范围和验证方式。早先的设计材料保留在 [HA 路线图](/docs/etcd/design/ha-roadmap/)和[恢复设计](/docs/etcd/design/recovery/)中。
- **MVP+1：HTTP/JSON 网关与 Patroni**：补上 Patroni `etcd3` 客户端使用的 HTTP/JSON 路径，并在 pgetcd 由另一个 PostgreSQL 集群承载的前提下验证 Patroni。
- **`RangeStream` 等尚未实现的 RPC**、安全专项复核，以及 Mimus 共享运行时。
- 冻结的 native 研究路线只作为资料保留，见[冻结的 native 路线](/docs/etcd/design/native-line/)。
