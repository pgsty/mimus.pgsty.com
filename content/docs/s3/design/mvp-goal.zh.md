---
title: "MVP 目标"
description: "2026-11-08 确定的目标：pgsilo 作为实验性后端并入 Silo，发布检查清单的规模与 MVP 相称。"
weight: 80
icon: fa-solid fa-flag-checkered
---

| 字段 | 内容 |
| --- | --- |
| 日期 | 2026-11-08，经用户批准 |
| 适用范围 | Silo 分支 `feat/pg-backend`，自 `299378b` 起；当前候选为 `1d387725c` |
| 取代 | 原开发目标的完成条件（阶段 0–5，直到 GA 级发布候选，含 72 小时耐久运行），以及 2026-10-08 的本地交付冻结 |
| 状态 | 现行 |
{.fields}

## 决定 {#decision}

唯一的完成条件是 **MVP 发布候选**。达到后停止工作并汇报，不自动进入后续阶段。原目标中的各阶段和 GA 级发布候选，保留为 MVP 之后的路线图，不再是完成条件。

原因记录在[状态评审与基线](/docs/s3/design/review-2026-11-08/)：到 2026-11-08，功能做得很广，但没有任何一个提交具备完整的运行时证据；GA 级的门槛集合让测试始终收不了尾。

## 发布形态 {#release-form}

- `pgsilo` 作为**实验性 PostgreSQL 存储后端**并入 Silo `main`，随标准 Silo 版本发布。传入 `postgres://` 或 `postgresql://` DSN，或设置 `SILO_PG_DSN`，即启用 PostgreSQL 模式。
- 不单独发布 `pgsilo` 可执行文件，也不只发布 SQL。“只发扩展”的方案被否决：项目没有 PostgreSQL 扩展，schema 由网关自行安装和迁移。
- 冻结的本地交付 `3c7fdc03` 只作内部 ARM64 预览，不公开发布。

## 支持分级 {#tiers}

| 级别 | 范围 |
| --- | --- |
| 受支持 | 一个 PostgreSQL 主库加一个或多个写网关；PostgreSQL 16–18；`linux/amd64` 与 `linux/arm64` |
| 受支持 | 桶与对象的增删改查、`ListObjects` V1/V2、版本与删除标记、条件请求、`Range`、复制、标签、分片上传、校验和、预签名 URL、POST policy、CORS |
| 受支持 | IAM 用户、组、策略与服务账号；SSE-C 与静态密钥的 SSE-S3；通过 PostgreSQL 备份与 PITR 备份对象 |
| 预览 | SQL 事务接口、PostgreSQL 原生授权、STS、生命周期、对象锁定、配额、注解与 ZIP 解压、热备只读网关 |
| 不支持 | SSE-KMS 与外部 KMS、复制、分层、纠删码磁盘管理、S2 压缩、etcd IAM、超过 1 GiB 的对象、高吞吐负载、自动高可用下的 RPO 承诺 |
{.wide}

MVP 使用通用的 Silo Console，不提供注解界面。预览功能随版本提供，但可能变化，不承诺兼容。现行的分级表见[兼容性](/docs/s3/compatibility/#support-tiers)。

## 工作原则 {#principles}

1. **范围冻结。** 只做列出的工作项，以及阻断 MVP 的问题修复。不新增功能、测试层级、证据格式或基础设施。
2. **验证与 MVP 相称。** 只做几分钟内能跑完的功能测试和冒烟测试，整份发布清单在一两个小时内跑完。不做长时间稳定性或耐久运行、全量插桩矩阵、多轮重复基准、需要重建大型外部环境的一致性测试、追查罕见偶发问题根因的诊断批次，也不把它们列为 MVP 之后的门槛。以后确有需要，由用户单独提出。
3. **如实记录。** 每项检查记为通过、失败或不适用，并附上命令和原始输出的位置。失败要么修复，要么列为已知问题并标明是否阻断，由用户决定。不隐藏失败，不悄悄豁免。
4. **性能。** MVP 公布实测基线数字和测试环境，不设 SLA，性能不阻断发布。
5. **授权边界。** 可以按 DCO 规则在本地提交。推送、并入 Silo `main`、发布包或镜像、部署站点，各自需要单独批准。

## 发布检查清单 {#checklist}

发布候选冻结后完整跑一遍；开发期间只跑受改动影响的清单项。

| # | 检查项 |
| --- | --- |
| 1 | `internal/pgstore` 测试，PostgreSQL 18 与 PostgreSQL 16 各一次 |
| 2 | Silo 常规单元测试（`go test`，不加 race），确认纠删码模式没有回归 |
| 3 | 通过 HTTPS 跑一遍 `mint` core（覆盖 SSE-C） |
| 4 | Ceph `s3-tests` 固定的 195 项 |
| 5 | 客户端冒烟：`mcli`、AWS CLI v2、`boto3`、AWS SDK for Go v2 |
| 6 | 几分钟的简化性能冒烟，只记录数字 |
| 7 | 通用 Silo Console 2.6.0 连接 PostgreSQL 模式的冒烟 |
| 8 | `linux/amd64` 运行时冒烟 |
{.wide}

第 2、3、6 项在 2026-11-08 由早期草案收窄而来。早期草案要求开启 race 的回归、HTTP 与 HTTPS 各跑一遍 `mint` full，以及 20 分钟混合预检。

## 并入前提 {#prerequisites}

1. 当前这次 Silo 发版公开。之后把 `feat/pg-backend` 同步到该发版标签；对后端也改过的上游文件，以及 `DeleteAllVersions` 等新增的 `ObjectOptions` 语义，在 PostgreSQL 模式下实现或明确拒绝；然后重跑清单。
2. 服务端使用的四个注解策略动作发布到公开的 `silo-pkg`，并与 Server、Console 的发版协调，或另做处理。这需要用户批准。
3. 由用户决定合并。

## 工作项 {#work-items}

| # | 工作项 | 2026-11-08 的状态 |
| --- | --- | --- |
| 1 | 恢复一个不含未公开 Silo `main` 提交的 `feat/pg-backend` 源码检出，修复失效的构建路径 | 已完成 |
| 2 | 搭建 PostgreSQL 加网关的精简测试环境；按固定来源重建 `mint` 与 Ceph 的测试输入 | 已完成 |
| 3 | 在 `299378b` 上跑发布检查清单，尽早发现 10 月上游同步引入的问题 | 已完成，见[状态](/docs/s3/status/#baseline)。随后有两项修复：`ca158fb6` 与 `1d387725c` |
| 4 | 同步到 Silo 发版并重跑清单 | 等待 Silo 发版 |
| 5 | 发布工程（正式版本号、`amd64`/`arm64` 构建、DEB 与 RPM），以及写明实验性状态、分级、`mint` fixture 修订和不适用用例的发布说明 | 尚未开始 |
{.wide}

## 推迟到 MVP 之后 {#deferred}

- 自动高可用：需要时再确定范围和验证方式。
- 另一网关修改 IAM 后短暂返回 HTTP 503 的窗口，以及 Python 客户端的吞吐。
- 把注解界面并入通用 Console，并把预览功能升级为受支持。
- 超过 1 GiB 的对象、更高的吞吐、多架构容器镜像，以及把测试设施接入 CI。
