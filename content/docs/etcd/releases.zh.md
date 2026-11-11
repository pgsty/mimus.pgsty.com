---
title: "版本"
description: "候选版本，以及之前的验收检查点。"
weight: 90
icon: fa-solid fa-tag
---

`pgetcd` 尚未公开发布。以下记录将每项测试结果与制品校验值严格绑定到对应的源码提交、运行平台与日期。

## 发布策略与版本标识 {#policy}

每条候选记录均标明源码提交、制品 SHA-256 摘要、测试平台与验证范围。早期检查点的通过记录不能证明修改后的源码，本地 tag 或本地构建压缩包也不代表公开发布。

| 标识项 | `v0.1.0-rc2` 取值 | 含义 |
| --- | --- | --- |
| 网关产品版本 | `0.1.0` | 由 `pgetcd --version` 与诊断接口 `/version` 返回（早期 P1/P2 检查点使用 `0.1.0-p1`） |
| 扩展版本 | `0.1.0` | 由 `pg_etcd.control` 与 `pg_etcd--0.1.0.sql` 安装 |
| SQL ABI / schema | `1` / `2` | 网关在打开监听端口前通过 `SELECT etcd._abi()` 校验 |
| 对外声明的 `Status.Version` | `3.6.0` | 供 `clientv3` 与 Kubernetes 进行特性探测，不代表实现了全部 etcd 3.6 RPC |
{.wide}

## v0.1.0-rc2（2026-11-08） {#v0-1-0-rc2}

`v0.1.0-rc2` 是 `main` 分支提交 `81691bc` 上的本地 Git tag，验证就在该提交上执行。它取代 `v0.1.0-rc1`。仓库没有远程，tag 和压缩包都未公开发布。当天早些时候曾有一个指向 `feead4d`、只含第一项就绪修复的本地 rc2 tag，从未推送，已被替换。

### 相对 rc1 的变化 {#rc2-changes}

- **负载下的就绪状态**（提交 `fad4d2f`、`db0577b`）：就绪检查改走一个只有就绪监视器使用的专用槽位。客户端请求遇到发布槽位全忙时最多排队 5 秒，而不是立即失败；排队期间不启动任何 SQL。槽位数和连接数不变。网关会记录每次就绪状态变化。
- **`Maintenance.Alarm`**（提交 `81691bc`）：列表查询返回带认证响应头的空列表，`etcdctl endpoint health` 显示 healthy。激活与解除返回 `Unimplemented`。

### 制品 {#rc2-artifacts}

| 压缩包 | SHA-256 |
| --- | --- |
| `pgetcd-0.1.0-linux-amd64.tar.gz` | `5353e1dec969a24bf0e620ac5b38aa155c8b9bb69dd9ed1efcbd9b27d167a3c8` |
| `pgetcd-0.1.0-linux-arm64.tar.gz` | `c8715c4e5f0f1474546e04ba6d2dc49112f1501b1934b11c3675b8c57e99cc84` |
| `pg_etcd-0.1.0-pg18-linux-amd64.tar.gz` | `3b7686da13211898de044b04fd38e1a4ca96be443b8039116f559756b10d9b07` |
| `pg_etcd-0.1.0-pg18-linux-arm64.tar.gz` | `caae1311fd9e55b1356d003140b92b7a9d85001b249eb5cc68e2cb150c196a64` |
{.wide}

内容、构建命令和 `glibc` 2.38 要求与 [rc1](#artifacts) 相同。扩展源码自 rc1 以来没有变化。

### 验证结果 {#rc2-regression}

2026-11-08 在 `81691bc` 的干净检出上按 [MVP 目标](/docs/etcd/design/mvp-goal/#checklist)的精简清单执行（Linux amd64，PostgreSQL 18.6 容器，默认 `pool_size = 32`）：Go 构建、vet 和测试（`5,176 PASS / 0 FAIL / 49 SKIP`）；扩展 SQL 套件；Watch 与网关 race 集成 `89 PASS`；`etcdctl` 探针 `50 PASS / 0 FAIL`；64 和 128 并发各几分钟的压测，被拒绝的请求 `0`、就绪撤销 `0` 次；主库切换冒烟；amd64 与 arm64 安装冒烟。P1 审计没有重跑，Kubernetes conformance 不在 MVP 验证范围内。表格、性能数字和已知问题见[状态](/docs/etcd/status/#regression)。

## v0.1.0-rc1（2026-11-08） {#v0-1-0-rc1}

> [!NOTE]
> 已被 [v0.1.0-rc2](#v0-1-0-rc2) 取代，下文第 1、2 项已知问题已在 rc2 修复。

`v0.1.0-rc1` 是 `mvp/v0.1` 分支提交 `250df4c` 上的本地 Git tag。发布回归在提交 `7e43446` 上执行；提交 `250df4c` 仅更新了 `README.md`。该 tag 与构建产物均未推送或公开发布。`mvp/v0.1` 分支后来改名为 `main`。

### 制品与构建方式 {#artifacts}

| 压缩包文件 | SHA-256 |
| --- | --- |
| `pgetcd-0.1.0-linux-amd64.tar.gz` | `463c488e80819e8602a2a33d787f06feea0418db4a734baa9c725e08ed73b6de` |
| `pgetcd-0.1.0-linux-arm64.tar.gz` | `28ec5375b7e8b8e5062ef6e52384e32cb39bbd18ac30948c5d9aadf9bcd77048` |
| `pg_etcd-0.1.0-pg18-linux-amd64.tar.gz` | `049a9c289c9d574c5385f3ea9efe98ea9c6cd7908f4df7c452f1a4fe1e4c6c9a` |
| `pg_etcd-0.1.0-pg18-linux-arm64.tar.gz` | `e407d16986ad2420ee4dde0d2a8040f6c48ee9896e5b8f2fed8597a1bfcd2dc5` |
{.wide}

- **网关压缩包**包含使用 Go `1.27.3` 静态编译的 `bin/pgetcd`：
  ```bash
  CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -trimpath -ldflags "-s -w" -o pgetcd ./cmd/pgetcd
  ```
- **扩展压缩包**包含 `lib/pg_etcd.so`、`pg_etcd.control` 与 `pg_etcd--0.1.0.sql`，在目标架构的 `postgres:18.6`（Debian 13）容器中通过 `make -C extension` 构建，运行时需要 PostgreSQL 18 与 `glibc` 2.38 或更高版本。
- 每个压缩包均附带 `LICENSE`、`NOTICE` 与安装说明。目前尚未提供 RPM、DEB 或容器镜像打包脚本。

### 回归测试结果 {#regression}

2026-11-08 在提交 `7e43446` 的干净检出上单线执行（Linux amd64：Ubuntu 26.04 32 核主机上的 PostgreSQL 18.6 容器；Linux arm64：Apple Silicon 上的 `linux/arm64` 容器）：

| 清单项 | 平台 | 结果 | 说明 |
| --- | --- | --- | --- |
| `go build ./cmd/...` | amd64、arm64 | 通过 | |
| `go vet ./...` | amd64、arm64 | 通过 | `0` 条问题 |
| `go test ./...` | amd64、arm64 | 通过 | `5,168 PASS / 0 FAIL / 49 SKIP`（SKIP 为依赖外部夹具的集成测试） |
| 扩展构建与 SQL 套件 | amd64、arm64 | 通过 | `0` 警告；通过 12 个 P1 SQL 套件、P2 KV 输出套件与 1,001 次持久 Tail 调用 |
| Watch 与网关并发竞争集成 | amd64 | 通过 | `88 PASS`，覆盖唤醒与轮询回退路径 |
| P1 混合模型审计（`100,000` 次调用） | amd64 | 通过 | 2 个 mTLS 网关、5,002 个窗口内执行 `100,000` 次混合 KV 调用、`30,011` 次租约调用、`20,006` 次控制操作；未知结果 `0`；离线重放、独立 SQL 目录检查与双流 Watch 审计全部通过 |
| 官方 etcd 客户端探针 | amd64 | `48 PASS / 2 FAIL` | `etcdctl` `3.6.15` 与 `3.7.2`：2 项失败均为 `endpoint health`；`clientv3` `3.6.15` 与 `3.7.2` Watch 测试通过 |
| 上游 `k8s.io/apiserver` 存储探针 | amd64 | 通过 | `0.36.4` 与 `0.37.1` 的 `etcd3` 存储各通过 `65` 项测试，含 1.37 `RangeStream` 回退 |
| 主库切换冒烟 | amd64 | 通过 | 崩溃停止主库、提升同步备库后重启网关耗时 `1.03 s`；`52/52` 次已确认写入完整保留，集群与成员身份不变 |
| 压缩包安装冒烟 | amd64、arm64 | 通过 | 4 个压缩包在原版 `postgres:18.6` 镜像中完成安装、`CREATE EXTENSION`、就绪检查与读写验证 |
{.wide}

回归过程中用 `pgetcd_p3` 编译标签隔离了 16 个需要 root 或 cgroup 的 Linux P3 测试，并修复了 3 处仅在 Linux 下触发的 `go vet` 告警。

### 性能基线 {#performance}

在 `v0.1.0-rc1`（提交 `7e43446`，Linux amd64）上使用 etcd `v3.6.15` 的 `benchmark` 工具单次采集，拓扑为两个网关连接同机一主一同步备的 PostgreSQL 18.6（64 客户端压测设置 `pool_size = 128`）：

| 测试项 | 吞吐（ops/s） | p50 | p99 |
| --- | --- | --- | --- |
| `Put` 256 B，1 客户端 | `591` | `1.6 ms` | `3.1 ms` |
| `Range`（线性一致），1 客户端 | `482` | `1.7 ms` | `3.1 ms` |
| `Put` 256 B，64 客户端 | `535` | `76 ms` | `632 ms` |
| `Put` 8 KiB，64 客户端 | `474` | `67 ms` | `662 ms` |
| `Range`（线性一致），64 客户端 | `561` | `115 ms` | `125 ms` |
| `Txn`（4 次写入），64 客户端 | `357` | `174 ms` | `491 ms` |
| `LeaseKeepAlive`，64 客户端 | `992` | `64 ms` | `71 ms` |
{.wide}

### 已知问题 {#known-issues}

`v0.1.0-rc1` 共记录 8 项已知问题。前两项，即并发请求占满 `pool_size`（默认 `32`）时网关自判未就绪，以及 `etcdctl endpoint health` 因 `Maintenance.Alarm` 未实现而报告 unhealthy，已在 rc2 修复。其余问题（如扩展包需要 `glibc` 2.38 及以上）仍然存在；当前 rc2 的问题见[状态](/docs/etcd/status/#known-issues)。

### 升级策略 {#upgrade}

`v0.1.0-rc1` 和 `v0.1.0-rc2` 仅支持全新安装 schema `2`，不支持从早期开发检查点原地升级。两者的 schema、SQL ABI 和扩展相同，从 rc1 换到 rc2 只需替换网关二进制。

## 历史检查点 {#history}

| 日期 | 候选或检查点 | 摘要 |
| --- | --- | --- |
| `2026-11-08` | `v0.1.0-rc2`（提交 `81691bc`） | 修复负载下的就绪状态，补上 `Alarm` 列表查询；按 MVP 目标做精简验证 |
| `2026-11-08` | `v0.1.0-rc1`（提交 `250df4c`，回归 `7e43446`） | Design 0357 下的首个 MVP 候选版本；完成 Linux amd64/arm64 制品构建与回归清单 |
| `2026-11-11` | 尚未发布的根目录依赖刷新 | Go `1.27.4`、etcd API/client `v3.7.3`、gRPC `v1.85.0`、`pgx` `v5.12.0` 与选定辅助模块；macOS arm64 上的构建、测试与 vet 通过；没有 tag 或制品 |
| `2026-10-22` | `root-go1273-20261022` 根目录依赖升级 | 根目录升级至 Go `1.27.3`、etcd API/client `3.7.2`（以标准 `google.golang.org/protobuf` 替代 `gogo` 绑定）、gRPC `1.84.0`、protobuf `1.36.12` 与 `grpc-gateway` `2.32.0`，保留 `pgx` `5.11.0`、SQL ABI `1` 与兼容声明 `3.6.0` |
| `2026-10-11` – `2026-11-04` | P3 native 运行时与内核记账检查点 | 围绕自写 PG 线协议/TLS、Go 运行时内存记账与 Linux 内核 SLUB 记账的研究检查点；已于 2026-11-08 冻结为 MVP 后研究资料（见[已冻结的 native P3 路线](/docs/etcd/design/native-line/)） |
| `2026-10-08` | 单主库冻结验收检查点（`0.1.0-p1`） | 完成 P0（17 项可行性验证）、P1（22 组，含百万次混合模型与 Watch 审计）与 P2（20 组，8 MiB `p2-kv-response-v1` 预算、Kubernetes `1.36.4`/`1.37.1` 存储套件及 446 / 462 项选定 conformance）验收 |
{.wide}
