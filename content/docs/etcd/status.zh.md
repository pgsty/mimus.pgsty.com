---
title: "状态"
description: "当前候选版本、测试结果、已知问题与 MVP 剩余工作。"
weight: 80
icon: fa-solid fa-flask-vial
---

`pgetcd` 当前处于**候选版本**（Release candidate）状态。项目于 2026-11-08 批准 Design 0357，将 MVP 发布候选 `v0.1.0-rcN` 定为唯一当前完成条件，并将 P3 生产级高可用与 native 运行时路线冻结为 MVP 之后的路线图。

## 当前候选版本 {#candidate}

| 项目 | 说明 |
| --- | --- |
| 状态 | **候选版本** |
| 本地标签 | `v0.1.0-rc1`，指向 `mvp/v0.1` 分支提交 `250df4c`；回归测试在提交 `7e43446` 上执行（与 `250df4c` 仅相差 `README.md`） |
| 发布状态 | 仅在本地打 tag 并生成压缩包，尚未推送到远端或公开发布 |
| 后续进展 | `mvp/v0.1` 分支正在推进 `rc2` 修复（如提交 `fad4d2f` 为就绪检查预留专用槽位）；本页所有测试数字严格绑定 `v0.1.0-rc1` |
| 工具链与底座 | Go `1.27.3`（`CGO_ENABLED=0`）、etcd API/client `3.7.2`、gRPC `1.84.0`、`pgx` `5.11.0`、PostgreSQL `18.6` |
| SQL ABI 与 schema | 产品版本 `0.1.0`、扩展版本 `0.1.0`、SQL ABI `1`、schema `2`、对外声明 etcd 版本 `3.6.0` |
{.fields}

## 发布回归结果 {#regression}

`v0.1.0-rc1` 回归测试于 2026-11-08 在提交 `7e43446` 的干净检出上单线执行。Linux amd64 环境为 Ubuntu 26.04（32 核）上的 PostgreSQL 18.6 容器；Linux arm64 环境为 Apple Silicon 上 Docker Desktop 的 `linux/arm64` 容器。

| 检查项 | 平台 | 结果 | 说明 |
| --- | --- | --- | --- |
| `go build ./cmd/...` | amd64、arm64 | 通过 | 静态编译生成网关二进制 |
| `go vet ./...` | amd64、arm64 | 通过 | `0` 条告警 |
| `go test ./...` | amd64、arm64 | 通过 | `5,168 PASS / 0 FAIL / 49 SKIP`（SKIP 均为需要专用夹具的集成测试） |
| 扩展构建与 SQL 套件 | amd64、arm64 | 通过 | `0` 编译警告；通过 12 个 P1 SQL 套件、P2 KV 输出套件与 1,001 次持久 Tail 调用 |
| Watch 与网关并发竞争集成 | amd64 | 通过 | `88 PASS`，含 NOTIFY 唤醒与轮询回退场景 |
| P1 混合模型审计 | amd64 | 通过 | 2 个 mTLS 网关、5,002 个窗口内完成 `100,000` 次混合调用、`30,011` 次租约调用与 `20,006` 次控制操作；未知结果 `0` |
| 官方 `etcdctl` 3.6.15 / 3.7.2 探针 | amd64 | `48 PASS / 2 FAIL` | 2 项失败均为 `endpoint health`（`rc1` 未实现 `Maintenance.Alarm`） |
| 官方 `clientv3` 3.6.15 / 3.7.2 Watch | amd64 | 通过 | Watch 创建、过滤、进度通知与断线重连全部通过 |
| `k8s.io/apiserver` 0.36.4 / 0.37.1 存储探针 | amd64 | 通过 | 两个版本各通过 `65` 项测试，含 1.37 `RangeStream` 一元回退 |
| 主库切换冒烟 | amd64 | 通过 | 崩溃停止主库、提升同步备库后重启网关耗时 `1.03 s`；`52/52` 次已确认写入全部保留 |
| 压缩包安装冒烟 | amd64、arm64 | 通过 | 4 个 `tar.gz` 包在原版 `postgres:18.6` 镜像中完成安装、`CREATE EXTENSION`、就绪检查与读写验证 |
| Kubernetes conformance | — | 未执行 | 不在 MVP 回归清单内；历史结果见[前序冻结候选](#frozen-candidate) |
{.wide}

> [!IMPORTANT]
> 主库切换冒烟仅验证手工运维流程（提升同步备库、更新 `PGETCD_DSN`、重启网关）。`pgetcd` `v0.1.0-rc1` 不提供自动 fencing 或主从切换期间的响应一致性保证。

## 性能基线 {#performance}

以下数字于 `v0.1.0-rc1`（提交 `7e43446`，Linux amd64）单次实测，拓扑为同机两个网关、一个 PostgreSQL 18.6 主库与一个同步备库，压测工具为 etcd `v3.6.15` 自带的 `benchmark`。64 客户端测试均将 `pool_size` 设为 `128` 以规避已知问题 1。这些数据仅作基线记录，不构成 SLA。

| 负载 | 吞吐（ops/s） | p50 延迟 | p99 延迟 |
| --- | --- | --- | --- |
| `Put` 256 B，1 客户端 | `591` | `1.6 ms` | `3.1 ms` |
| `Range`（线性一致），1 客户端 | `482` | `1.7 ms` | `3.1 ms` |
| `Put` 256 B，64 客户端 | `535` | `76 ms` | `632 ms` |
| `Put` 8 KiB，64 客户端 | `474` | `67 ms` | `662 ms` |
| `Range`（线性一致），64 客户端 | `561` | `115 ms` | `125 ms` |
| `Txn`（4 次写入），64 客户端 | `357` | `174 ms` | `491 ms` |
| `LeaseKeepAlive`，64 客户端 | `992` | `64 ms` | `71 ms` |
{.wide}

## v0.1.0-rc1 已知问题 {#known-issues}

| # | 问题 | 影响与规避方式 |
| --- | --- | --- |
| 1 | 高并发负载下网关自判未就绪 | 每秒一次的就绪检查与客户端请求共用 `pool_size` 个发布槽位和元数据锁。当单网关并发请求占满 `pool_size`（默认 `32`）时，就绪检查在 1 秒后超时，网关对所有请求返回 `Unavailable: tenant is not ready`，已有 Watch 流被迫重连。`rc1` 规避方式：将 `pool_size` 设得高于单网关峰值并发，并用 `max_rpc_connections` 限制连接数。 |
| 2 | `etcdctl endpoint health` 报告 unhealthy | `endpoint health` 会调用 `Maintenance.Alarm`，而在 `rc1` 中该接口返回 `Unimplemented`。请改用 `etcdctl endpoint status` 或诊断端口的 `/readyz`。 |
| 3 | `rc1` 未运行 Kubernetes conformance | 完整 conformance 需要外部集群测试环境，不在精简后的 MVP 验证范围内；`rc1` 改为执行 `k8s.io/apiserver` `0.36.4` 与 `0.37.1` 的 65 项存储探针。 |
| 4 | 扩展二进制包依赖 `glibc` 2.38+ | 预构建扩展包基于 Debian 13 / Ubuntu 24.04+ 与 PostgreSQL 18 构建。EL8/EL9、Debian 12、Ubuntu 22.04 等旧发行版需从源码编译，目前尚无 RPM 或 DEB 包。 |
| 5 | 吞吐约 550 ops/s（含读请求） | 读请求同样需要获取 `etcd.meta` 锁、写入发布屏障并等待同步 `COMMIT`；64 客户端并发下 `Put` 的 p99 延迟约 `0.6 s`。 |
| 6 | 历史 SQL/P2 测试驱动需修补路径 | `tests/sql/run-p1-native.py` 仍断言旧的 P1 2 MiB 输出上限并写死 macOS `.dylib` 后缀，P2 驱动写死了 Homebrew 路径。 |
| 7 | 就绪状态变更未打日志且启动横幅陈旧 | `rc1` 在就绪状态切换时不输出日志，启动日志仍打印 `"P1 incomplete"`。 |
| 8 | arm64 平台测试覆盖较窄 | `linux/arm64` 仅执行了 Go 单元测试、扩展 SQL 套件与安装包冒烟；Watch 竞争集成、性能基线与主库切换冒烟仅在 `linux/amd64` 上执行。 |
{.wide}

## 前序冻结候选（2026-10-08） {#frozen-candidate}

在升级到 Go `1.27.3` 之前，2026-10-08 的冻结候选（`0.1.0-p1`，Go `1.27.1`，PostgreSQL `18.6`）完成了最初的 P0（17 项）、P1（22 组）与 P2（20 组）验收门禁：

- **P1 百万次混合模型审计**：在单主库上通过独立模型与双流 Watch 审计验证了 `1,000,000` 次混合 KV 与租约调用。
- **P2 Kubernetes 存储套件**：在 `1.36.4` 上取得 `1,219 PASS / 0 FAIL / 8 SKIP`，在 `1.37.1` 上取得 `1,196 PASS / 9 FAIL / 4 SKIP`（`1.37.1` 的 9 项失败全部属于已声明不支持的原生 `RangeStream` 与物理 `Compact` 用例）。
- **P2 选定 Kubernetes conformance**：`1.36.4` 通过 `446` 项，`1.37.1` 通过 `462` 项，运行时跳过为 0。

这些历史结果用于界定 MVP 的 API 范围，不能直接代表更新后的 `v0.1.0-rc1` 根目录构建。

## MVP 之后的路线图 {#roadmap}

以下工作不在 `v0.1.0` MVP 范围内，保留为后续路线图：

- **MVP+1 HTTP/JSON 网关与 Patroni DCS 支持**：补齐 Patroni `etcd3` 客户端所需的 HTTP/JSON 网关路径，并在独立 PostgreSQL 集群上完成 Patroni 验证。
- **生产级高可用与 fencing（P3）**：代际 fencing、同步备库提升门禁，以及基于 `pgetcd-restore` 与 `PGETCD_REVISION_JOURNAL` 的离线 PITR 协议恢复（见[高可用路线图](/docs/etcd/design/ha-roadmap/)与[离线协议恢复](/docs/etcd/design/recovery/)）。
- **已冻结的 native P3 研究路线**：自研 PostgreSQL 线协议/TLS 栈、定制 Go 运行时内存记账与 Linux 内核 SLUB 记账（见[已冻结的 native P3 路线](/docs/etcd/design/native-line/)）。
