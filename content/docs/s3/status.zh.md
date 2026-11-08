---
title: "状态"
description: "MVP 目标、发布检查清单、2026-11-08 基线与修复、已知问题，以及历次本地交付。"
weight: 80
icon: fa-solid fa-flask-vial
---

| 项目 | 说明 |
| --- | --- |
| 协议状态 | **MVP 开发中** |
| 目标发布形态 | 作为实验性 PostgreSQL 存储后端并入 Silo，随标准 Silo 版本一起发布（`linux/amd64` 与 `linux/arm64`、DEB 与 RPM）；不单独发布 `pgsilo` 可执行文件 |
| 当前候选版本 | Silo 分支 `feat/pg-backend`，提交 `1d387725c86e8f81fe86a70c30cf25ce5048b189`（2026-11-08，schema 14）：在 `299378b` 之上加了 `ca158fb6` 与 `1d387725c` 两项修复。配套 `silo-pkg` 提交 `cc22fd9` |
| 公开发布 | 无。候选版本没有推送、没有并入 Silo `main`、没有打标签或发布。2026 年 10 月的本地预览（`3c7fdc03`）只作内部 ARM64 预览 |
{.fields}

## MVP 目标与发布形态 {#mvp-goal}

自 2026-11-08 起，`pgsilo` 的目标是 MVP 发布候选：作为**实验性存储后端**并入 Silo `main`。用户在标准 `silo` 二进制上传入 `postgres://` 或 `postgresql://` DSN，或设置 `SILO_PG_DSN`，即可启用 PostgreSQL 模式。完整目标见 [MVP 目标](/docs/s3/design/mvp-goal/)；受支持、预览、不支持三档见[兼容性](/docs/s3/compatibility/#support-tiers)。

并入 Silo `main` 有三项前提：

1. **当前这次 Silo 发版完成。** 之后把 `feat/pg-backend` 同步到该发版标签，处理与上游重叠的文件，以及 `ObjectOptions` 新增的语义（PG 模式下实现或明确拒绝），再完整跑一遍发布检查清单。
2. **四个注解策略动作公开。** 服务端使用 `GetObjectAnnotationAction`、`ListObjectAnnotationsAction`、`PutObjectAnnotationAction` 和 `DeleteObjectAnnotationAction`，它们目前只在未发布的 `silo-pkg` 分支（`cc22fd9`）里。需要发布到公开的 `silo-pkg`，并与 Server、Console 的发版协调，或另做处理。缺少这些动作时，服务端无法按公开的 `go.mod` 编译（2026-11-08 实测）。
3. **由用户决定合并。** 推送、并入 main、发布包或镜像、部署，各自需要单独批准。

## 发布检查清单 {#checklist}

验证规模与 MVP 相称：每一项都是几分钟内能跑完的功能测试或冒烟测试，整份清单在一两个小时内完成。长时间稳定性或耐久运行、全量插桩矩阵、多轮重复基准、追查罕见偶发问题根因的诊断批次，都不属于 MVP，也不作为 MVP 之后的门槛。

| # | 检查项 |
| --- | --- |
| 1 | `internal/pgstore` 测试，PostgreSQL 18 与 PostgreSQL 16 各一次 |
| 2 | Silo 常规单元测试（`go test`，不加 race），确认纠删码模式没有回归 |
| 3 | 通过 HTTPS 跑一遍 `mint` core（覆盖 SSE-C） |
| 4 | Ceph `s3-tests` 固定的 195 项 |
| 5 | 客户端冒烟：`mcli`、AWS CLI v2、`boto3`、AWS SDK for Go v2 |
| 6 | 几分钟的简化性能冒烟，只记录数字，不作门槛 |
| 7 | 通用 Silo Console 2.6.0 连接 PostgreSQL 模式的冒烟 |
| 8 | `linux/amd64` 运行时冒烟 |
{.wide}

第 2 项需要足够的磁盘空间：临时目录所在磁盘接近写满时，纠删码测试会因 Silo 的最小可用空间阈值大面积失败。

## `299378b` 上的基线（2026-11-08） {#baseline}

2026-11-08，在 `feat/pg-backend` 的 `299378b562395989eb666d048b4f6138be7deb25`（schema 14，Go 1.27.3）上，用 PostgreSQL 18.6 与 16.15 容器（`fsync=on`、`synchronous_commit=on`）跑了一次较完整的早期清单：单元测试开启 race，`mint` core 与 full 在 HTTP 和 HTTPS 下各跑一遍，并做了性能冒烟。这些是一次性结果，不适用于更新的提交。

| # | 检查项 | 结果 | 详情（`299378b`，2026-11-08） |
| --- | --- | --- | --- |
| 1 | `internal/pgstore`，PG 18 与 PG 16 | **通过** | 两个版本均为 185 个顶层、326 项全部通过（`-race`，0 跳过） |
| 2 | `cmd` 与纠删码回归 | **失败（1 项）** | Linux 容器、`-race`：顶层 1,515 项，1,499 通过、8 跳过、8 失败。其中 7 项是文件权限测试，以 root 运行时失败，改用非 root 用户复跑后通过。剩下的 `TestPGIAMPolicyReadersKeepCompleteSnapshot` 已在 `ca158fb6` 修正（见[修复](#fixes)）。不含 `pgstore` 的 `internal/...`：511 个顶层通过、4 个跳过 |
| 3 | `mint`，HTTP 与 HTTPS | **通过** | core：HTTP 614 通过 / 6 NA，HTTPS 644 通过 / 6 NA。full：HTTP 872 通过 / 8 NA，HTTPS 947 通过 / 7 NA，0 失败。NA 为复制、SSE-KMS 以及 HTTP 下的 SSE-C。HTTP 的 `minio-go` 出现过一次容器到主机的连接超时，重跑后 185/185 通过 |
| 4 | Ceph `s3-tests`（195） | **通过** | 195/195，用时 191.6 秒（`ceph/s3-tests@5522d1c`） |
| 5 | 客户端冒烟 | **通过** | `mcli`、AWS CLI v2 2.37.9、`boto3` 1.43.108 与 Go SDK：增删改查、64 MiB 分片上传、跨段 `Range`、256 MiB 读回、256 MiB + 1 B 返回 `EntityTooLarge` |
| 6 | 性能冒烟 | **已记录** | 见[性能冒烟](#performance-20261108) |
| 7 | Silo Console 2.6.0 | **通过** | API 与浏览器：登录、建桶与列桶、上传 3 MiB 对象、下载后 SHA-256 一致、删除 |
| 8 | `linux/amd64` | **通过（仿真）** | 在 `x86_64` 仿真下通过四个客户端冒烟与 256 MiB 检查；未在原生 `amd64` 硬件上测试 |
{.wide}

`mint` 镜像按固定源码与依赖锁重建，并沿用 2026 年 10 月的 11 层 fixture 修订，因此 `mint` 结果不是来自未经修改的上游镜像。

## 基线之后的修复（2026-11-08） {#fixes}

两项修复都是 `feat/pg-backend` 上的本地提交，都没有推送。

| 提交 | 改动 |
| --- | --- |
| `ca158fb6` | 只改测试。`TestPGIAMPolicyReadersKeepCompleteSnapshot` 改为断言：缓存未命中和写操作不会逐条装入库中记录；列表操作或 revision 推进后的刷新会装入完整快照，新增和删除的记录同时生效。见[状态评审与基线](/docs/s3/design/review-2026-11-08/#iam-snapshot) |
| `1d387725c` | 请求名额已满时，PG 模式最多等待 `SILO_PG_QUEUE_TIMEOUT`（默认 5 秒，范围 0 秒到 1 分钟，`0s` 表示不等待），等待期间不占数据库连接。客户端断开时立即停止等待（499）；等待超时返回 HTTP 503 `SlowDown`。纠删码模式仍立即返回 HTTP 429 |
{.wide}

`1d387725c` 上的验证（2026-11-08）：

- `cmd` 中 IAM 相关测试与新增的排队测试（不加 race）：161 个顶层通过、5 个跳过、0 失败；排队测试另在 `-race` 下跑过一次，也通过。`internal/pgstore`：185 个顶层、326 项通过。
- Ceph `s3-tests`：195/195。HTTPS 下的 `mint` core：644 通过、6 NA、0 失败。
- 默认连接池（`SILO_PG_MAX_CONNS=32`）、64 个并发客户端、AWS SDK for Go v2 默认重试，每阶段 90 秒：

| 阶段 | 成功 | 失败 | 出现的 HTTP 429 / 503 | p50 / p95 / p99 / 最大 |
| --- | --- | --- | --- | --- |
| PUT 4 KiB | 26,625（295 次/秒） | 0 | 0 / 0 | 210 / 326 / 466 / 1,110 ms |
| GET 4 KiB | 33,288（369 次/秒） | 0 | 0 / 0 | 162 / 247 / 362 / 591 ms |
{.wide}

作为对照，把 `SILO_PG_QUEUE_TIMEOUT` 设为 `0s`、每阶段 20 秒时，网关返回了 596 次（PUT）和 646 次（GET）HTTP 503。SDK 会重试这些响应，大多数随后成功，但仍有 160 次 PUT 和 188 次 GET 在三次尝试后失败。持续的 64 对 32 超载单靠重试接不住，需要排队。

## `299378b` 上的性能冒烟（2026-11-08） {#performance-20261108}

2026-11-08 的性能冒烟在 18 核 Apple Silicon macOS 主机上运行 `darwin/arm64` 网关（`299378b`），经端口转发连接 Docker Desktop 虚拟机中的 PostgreSQL 18.6，同机运行 `aws-sdk-go-v2`，使用默认校验和，不重试。这些数字不能与下文[历史记录](#history)中 2026 年 10 月 Lima 虚拟机的基准直接比较。

| 场景 | 默认连接池（`SILO_PG_MAX_CONNS=32`） | 扩大连接池（`SILO_PG_MAX_CONNS=72`） |
| --- | --- | --- |
| 1 KiB PUT / GET p50 | 7.92 ms / 5.77 ms | 6.08 ms / 5.68 ms |
| 1 MiB PUT / GET p50 | 21.9 ms / 12.6 ms | 21.0 ms / 10.9 ms |
| 64 MiB PUT / GET 中位数 | 95.8 MB/s / 234.6 MB/s | 82.9 MB/s / 155.1 MB/s |
| 64 并发 4 KiB PUT（单桶 / 分散桶） | 超过 32 的请求立即收到 HTTP 429 `TooManyRequests`（已在 `1d387725c` 修复） | 350.6 次/秒 / 469.1 次/秒（0 错误） |
| `ListObjectsV2`（1,000 个键）p50 | 10.4 ms | 14.1 ms |
{.wide}

## 已知问题 {#known-issues}

截至 `1d387725c`（2026-11-08）：

| 问题 | 影响与处理状态 |
| --- | --- |
| 修改 IAM 后短暂出现 HTTP 503 | 一个网关修改 IAM 状态后，缓存刷新期间请求可能短暂返回 HTTP 503；客户端应重试 HTTP 503。推迟到 MVP 之后处理。 |
| Console 2.6.0 调用 `/api/v1/admin/site-replication` 返回 HTTP 500 | PostgreSQL 模式不支持站点复制，返回 `NotImplemented`；Console 其他页面正常。 |
| 高负载下生命周期后台任务的日志噪声 | 负载高峰时，生命周期任务会以“只记一次”方式记录租约查询超时或 `"lifecycle policy changed"`；租约接管与 epoch 递增正常。 |
| 版本号显示为 `DEVELOPMENT.GOGET` | 开发构建不注入版本号；Silo 发版流水线会注入。 |
| `silo-pkg` 注解动作尚未公开 | 即上文并入前提 2。动作公开之前，从源码构建需要 `cc22fd9` 的 `silo-pkg`。 |
| `amd64` 只在仿真下测试过 | 2026-11-08 的 `amd64` 冒烟在 `x86_64` 仿真下运行，不是原生硬件。 |
{.wide}

## 推迟到 MVP 之后的工作 {#after-mvp}

- 自动高可用：需要时再确定范围和验证方式。
- 跨网关刷新 IAM 时短暂返回 HTTP 503 的窗口，以及 Python 客户端的吞吐。
- 把注解界面并入通用 Silo Console，并把预览功能逐步升级为受支持。
- 超过 1 GiB 的对象、更高的吞吐，以及多架构容器镜像。

## 历次本地交付（2026-10-08） {#history}

在 2026-11-08 转向 MVP 计划之前，项目于 2026-10-08（记录时间戳 `2026-10-07T22:16:50Z`）在本地冻结了一份 schema 14 内部预览。该交付仅包含 ARM64 构建，**永远不会**被推送、合并、打标签、公开发布或上线部署。

| 组件 | 提交 / 制品（`2026-10-08` 冻结预览） |
| --- | --- |
| Silo 服务端 | `3c7fdc03a27740526e9e6d8b1987a3ed00691948`（schema 14，使用 Go 1.27.1 构建） |
| 内嵌控制台 | `3c4469d47a62526e008e25b8d415f2912f76a919`（含注解界面的定制构建） |
| `silo-pkg` | `58686c71b9bc70d77ec945488548c140c0f776b0` |
| Pigsty 集成 | `5633285b2b8d40321e458026abe2656944674ed3`（未公开的本地分支） |
| 本地 ARM64 制品 | `silo-linux-arm64`、`silo-darwin-arm64`、`silo_20261007153132.0.0-1PGSTY_arm64.deb`、`silo-postgresql-source.tar.gz` |

2026 年 10 月在 `3c7fdc03` 及其前序 schema 13/14 候选（`dca464e5`、`7cfea651`）上完成的验证记录如下：

- **功能测试**：Mint full HTTP（872 通过 / 8 NA）与 HTTPS（947 通过 / 7 NA）、Ceph `s3-tests`（195/195）、18 项配置检查、两轮 10,000 分片上传、32 项应用集成检查、28 项控制台检查（含 SQL、用量与 TLS）、5 项多网关检查、7 项 PITR 恢复检查、11 项 Basic AssumeRole STS 检查（含 900 秒自然到期），以及 10 项 Pigsty v7 检查。核心内核测试在 PostgreSQL 16.15、17.11 和 18.6 上通过。
- **混合恢复预检（`3c7fdc03`）**：运行 1,208.363 有效秒，完成 24,186 次混合操作，8 项故障恢复场景全部通过，418 个对象哈希校验一致，0 请求错误。
- **Lima Linux 虚拟机三轮性能测试（`3c7fdc03`）**：在本地 SSD 上的私有 Lima Linux VM 中运行，Silo 与 PostgreSQL 18 共享 4 vCPU 和 8,000,000,000 字节内存（`fsync=on`、`synchronous_commit=on`、`SILO_PG_MAX_CONNS=72`），客户端单独限制为 4 vCPU / 2 GiB。并发 4 KiB PUT 使用 64 worker 的 AWS Go SDK v2 客户端，其余用例使用固定版本的 Python 客户端，三轮共 27 项（204,024 次测量请求、123,482 次混合操作、0 错误）全部通过：
  - `hot`（单桶 64 并发 4 KiB PUT）：第 1–3 轮分别为 **806.963**、**660.593**、**736.328** ops/s。
  - `spread`（分散桶 64 并发 4 KiB PUT）：第 1–3 轮分别为 **1500.231**、**1249.699**、**1400.237** ops/s。
  - 同一 `3c7fdc03` 候选此前使用 Python 客户端执行 64 并发 4 KiB PUT 的三轮测试中，27 项里有 4 项并发吞吐未达 500 ops/s 门槛（`hot` 为 528.203 / 498.072 / 485.675 ops/s，`spread` 为 537.303 / 476.434 / 493.809 ops/s）。
- **72 小时耐久运行（`3c7fdc03`）——已取消，未通过**：运行约 **4.05 小时**（14,562.377 有效秒、287,912 次操作、0 请求错误）后按用户要求中止，未执行最终全量校验，**不计为 72 小时通过**。
