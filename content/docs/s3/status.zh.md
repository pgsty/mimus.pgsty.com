---
title: "状态"
description: "MVP 目标、清单结果、已知问题与历次本地交付。"
weight: 80
icon: fa-solid fa-flask-vial
---

| 项目 | 说明 |
| --- | --- |
| 协议状态 | **MVP 开发中** |
| 目标发布形态 | 作为实验性 PostgreSQL 存储后端并入 Silo，随标准 Silo 版本一起发布（`linux/amd64` 与 `linux/arm64`、DEB 与 RPM）；不单独发布 `pgsilo` 可执行文件 |
| 当前候选版本 | Silo 分支 `feat/pg-backend`，提交 `299378b562395989eb666d048b4f6138be7deb25`（schema 14，2026-10-26 同步上游），配套本地 `silo-pkg` 提交 `cc22fd9` |
| 公开发布状态 | 无。当前候选版本与 2026 年 10 月的本地预览均未合并、打标签或公开发布。 |
{.fields}

## MVP 目标与发布形态 {#mvp-goal}

自 2026-11-08 起，`pgsilo` 的目标是完成 MVP 发布候选，作为**实验性存储后端**并入 Silo `main` 分支。用户在标准 `silo` 二进制上通过传入 `postgres://` 或 `postgresql://` DSN，或设置环境变量 `SILO_PG_DSN` 来启用 PostgreSQL 模式。

并入 Silo `main` 之前有两项前置条件：

1. **在 `silo-pkg` 中公开注解策略动作**：服务端依赖四个注解策略动作（`policy.GetObjectAnnotationAction`、`ListObjectAnnotationsAction`、`PutObjectAnnotationAction`、`DeleteObjectAnnotationAction` 及其对应的管理动作），它们目前仅存在于本地 `silo-pkg` 分支（`cc22fd9`）。在这些动作发布到公开 `silo-pkg` 仓库之前，若不在本地替换模块，服务端无法直接用公开的 `go.mod` 编译通过。
2. **同步到上游 Silo 新版本**：待当前一轮 Silo 正式版本发布后，将 `feat/pg-backend` 变基到该发版标签，并在合并前重新执行 8 项 MVP 发布检查清单。

“受支持”“预览”和“不支持”三档功能范围见[兼容性](/docs/s3/compatibility/#support-tiers)。

## 当前候选与 2026-11-08 基线 {#baseline}

2026-11-08，针对 `feat/pg-backend` @ `299378b562395989eb666d048b4f6138be7deb25`（schema 14，使用 Go 1.27.3 构建）及 PostgreSQL 18.6、16.15 容器（`fsync=on`、`synchronous_commit=on`）完整执行了 8 项 MVP 发布前检查清单。其中 7 项通过，1 项存在 1 个失败的单元测试：

| # | 检查项 | 结果 | `299378b` 基线详情（2026-11-08） |
| --- | --- | --- | --- |
| 1 | `internal/pgstore` 内核测试（PG 18 与 PG 16） | **通过** | 在 PostgreSQL 18.6 与 16.15 上均为 185 个顶层测试、326 个总测试全部通过（`-race`，0 跳过） |
| 2 | Silo `cmd` 与纠删码回归测试 | **失败（1 项）** | 在非 root 的 Linux 容器中启用 `-race`：1,507 个顶层测试中 1,506 个通过（8 个跳过），1 个失败（`TestPGIAMPolicyReadersKeepCompleteSnapshot`）；宿主机上 `internal/...`（不含 `pgstore`）511 个顶层测试通过（4 个跳过） |
| 3 | `mint`（HTTP 与 HTTPS） | **通过** | Core 模式：HTTP 614 通过 / 6 NA，HTTPS 644 通过 / 6 NA。Full 模式：HTTP 872 通过 / 8 NA，HTTPS 947 通过 / 7 NA，0 失败（HTTP 下 `minio-go` 的 `testBucketNotification` 首次出现一次容器到宿主机的连接超时，单独重跑后 185/185 通过） |
| 4 | Ceph `s3-tests`（固定 195 项） | **通过** | 195/195 全部通过，耗时 191.6 秒（`ceph/s3-tests@5522d1c`） |
| 5 | 客户端冒烟（`mcli`、AWS CLI v2 2.37.9、`boto3` 1.43.108、Go SDK） | **通过** | 增删改查、64 MiB 自动分片、跨段 `Range`、256 MiB 边界读回，以及 256 MiB + 1 B 返回 `EntityTooLarge` 全部通过 |
| 6 | 简化性能冒烟 | **已记录** | 基线数字见下文；MVP 不将性能设为阻断发布的 SLA 门槛 |
| 7 | 通用 Silo 控制台 2.6.0 冒烟 | **通过** | API 与浏览器登录、建桶与列桶、3 MiB 对象上传、下载 SHA 校验与删除全部通过 |
| 8 | `linux/amd64` 运行时冒烟 | **通过（仿真）** | `linux/amd64` 二进制在 Apple Silicon 上的 Docker Desktop `x86_64` 仿真容器中通过全部 4 个客户端冒烟与 256 MiB 边界检查（未在原生 `amd64` 硬件上运行） |

## 基线性能冒烟（2026-11-08） {#performance-20261108}

2026-11-08 的性能冒烟在 18 核 Apple Silicon macOS 主机上运行 `darwin/arm64` 网关（`299378b`），经端口转发连接 Docker Desktop 虚拟机中的 PostgreSQL 18.6，同机运行 `aws-sdk-go-v2` 客户端（开启默认校验和、零重试）。由于运行在 Docker Desktop 端口转发环境下，这组数字不能与下文历史章节中 2026 年 10 月的 Lima VM 基准测试直接对比。

| 场景 | 默认连接池（`SILO_PG_MAX_CONNS=32`） | 扩大连接池（`SILO_PG_MAX_CONNS=72`） |
| --- | --- | --- |
| 1 KiB PUT / GET p50 | 7.92 ms / 5.77 ms | 6.08 ms / 5.68 ms |
| 1 MiB PUT / GET p50 | 21.9 ms / 12.6 ms | 21.0 ms / 10.9 ms |
| 64 MiB PUT / GET 中位数 | 95.8 MB/s / 234.6 MB/s | 82.9 MB/s / 155.1 MB/s |
| 64 并发 4 KiB PUT（单桶 / 分散桶） | 超出 32 连接预算，立即返回大量 HTTP 429 | 350.6 次/秒 / 469.1 次/秒（0 错误） |
| `ListObjectsV2`（1,000 个键）p50 | 10.4 ms | 14.1 ms |

## 已知问题 {#known-issues}

| 问题 | 影响与处理状态 |
| --- | --- |
| `TestPGIAMPolicyReadersKeepCompleteSnapshot` 失败（5/5） | 该断言由 10 月同步上游时的提交 `ba40455` 新增，当时只编译未运行。`pgstore.PutSystem` 本身会推进数据库 revision，而 `ListPolicies` / `ListPolicyDocs` 会按数据库最新 revision 完整重载并替换缓存快照，而非逐条并入。运行时行为与 `3c7fdc03` 一致，测试断言待修正。 |
| 并发请求超过 32 时立即返回 HTTP 429 | 默认 `SILO_PG_MAX_CONNS=32`（控制 4、协调 2、数据 26）时，`pgAPIRequestBudget` 会对超出 32 并发的请求立即返回 HTTP 429（`SlowDown`），不排队等待。高并发客户端场景需调大 `SILO_PG_MAX_CONNS` 及 PostgreSQL 的 `max_connections`。 |
| 修改 IAM 后短暂出现 HTTP 503 | 当一个网关修改 IAM 状态后，各网关刷新缓存期间请求可能短暂返回 HTTP 503；客户端应重试 HTTP 503 响应。 |
| 控制台 2.6.0 调用 `/api/v1/admin/site-replication` 返回 HTTP 500 | PostgreSQL 模式不支持站点复制并返回 `NotImplemented`，控制台其余页面功能不受影响。 |
| 高负载下生命周期后台任务日志噪声 | 负载高峰时，后台生命周期扫描器会以“只记一次”的方式输出租约查询超时或 `"lifecycle policy changed"` 提示，租约接管与 epoch 递增本身正常。 |
| 版本号显示为 `DEVELOPMENT.GOGET` | 本地开发构建未注入发布链接器标志；正式发版流水线会注入 Silo 版本号。 |
| `silo-pkg` 注解动作尚未公开 | 在四个注解策略动作发布到上游 `silo-pkg` 之前，从源码构建需要引用本地 `silo-pkg`（`cc22fd9`）。 |

## 推迟到 MVP 之后的工作 {#after-mvp}

- 定义并验证自动高可用故障切换及其 RPO 边界。
- 消除跨网关刷新 IAM 缓存期间短暂返回 HTTP 503 的窗口。
- 将注解管理界面合入通用 Silo 控制台，并将预览功能逐步升级为受支持状态。
- 提高 1 GiB 对象大小上限，提升多客户端吞吐，并发布多架构容器镜像。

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
