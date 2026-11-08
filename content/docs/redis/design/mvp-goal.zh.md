---
title: "MVP 目标（v0.1.0）"
description: "pgredis 当前目标：v0.1.0 的完成条件、范围、发布清单与推迟项。"
weight: 50
date: 2026-11-08
icon: fa-solid fa-flag-checkered
---

## 决定 {#decision}

2026-11-08，用户批准把 MVP 发布候选（`v0.1.0-rcN`）作为 pgredis 的当前目标。它取代原来的完成条件，即交付阶段 P0–P6 与 PRD 目标 G1–G6 全部满足。这些阶段保留为 MVP 之后的路线图。本目标下的第一个候选是 `v0.1.0-rc1`：本地 tag 位于提交 `2f8ee8d6a`，安装包从 `11411411d` 构建。

同样的规则适用于 pgredis、pgetcd 和 pgsilo。

## 规则 {#rules}

- **完成条件：** 有了发布候选即完成目标。随后停止工作，由用户决定下一步，不自动进入后续阶段。
- **范围冻结：** 只做列出的工作项和阻断 MVP 的问题修复，不新增功能、测试层级、证据格式或基础设施。
- **验证与 MVP 相称：** 只做几分钟内能跑完的功能测试和冒烟测试，整份发布清单在一两个小时内跑完。长时间稳定性或耐久运行、全量插桩矩阵、多轮重复基准、需要重建大型外部环境的一致性测试、追查罕见偶发问题根因的诊断批次都不做，也不列为 MVP 之后的门槛；确有需要时由用户单独提出。
- **单线验证：** 每个清单项记为通过、失败或不适用，并写明命令和原始输出位置。失败项要么修复，要么列入已知问题并标明是否阻断，由用户决定。取消双线独立复核、源码一变就全量重验、清场类元证据和对测试设施本身的测试。
- **不变的约束：** 不隐藏失败，不按测试名写运行时分支，不悄悄豁免；默认同步提交；不重放结果未知的提交；权限边界。
- **数字：** MVP 公布实测基线及其环境，不承诺 SLA。

## v0.1.0 的范围 {#scope}

| 档位 | 内容 |
| --- | --- |
| 支持 | String；键空间、TTL、`SCAN`、`SELECT`；Hash；Set；ZSet；List（含阻塞弹出）；`MULTI`/`EXEC`/`WATCH`；Pub/Sub（含分片）；`INFO`、`CONFIG`、`CLIENT` 的子集；在调用者事务中执行的 SQL 接口 `redis.command` 与 `redis.command_bin`；以 PostgreSQL 角色认证的 native 模式；非回环监听必须启用 TLS |
| Beta | Streams 与消费组；Bitmap、HyperLogLog、Geo；`DUMP`/`RESTORE`；客户端缓存；`MONITOR`；Redis ACL 模式 |
| 不支持 | Lua 与 Functions（因此 Celery、Sidekiq 默认配置不可用）；Cluster、Sentinel、Redis 复制；AOF、RDB、`SAVE`、`BGSAVE`、`DEBUG RELOAD`；maxmemory 淘汰；模块；多网关；Redis 7.4 及以后的命令；恰好一次语义 |
{.wide}

部署形态：PostgreSQL 18 加 `pg_redis`（写入 `shared_preload_libraries`），一个网关进程，提供 Debian 13 `amd64` 与 `arm64` 安装包。

## 工作项 {#work-items}

1. **读路径不写盘：** `OBJECT` 访问跟踪改为默认关闭的设置，普通 `GET` 不写 WAL。
2. **List 追加不重写整份布局：** 推入成本不随列表长度增长；List 的 `OBJECT ENCODING` 改为估算。
3. **统一对外版本：** 网关、安装包和文档报告 `0.1.0`；schema 版本仍可通过网关查到。
4. **打包与文档：** Debian 13 安装包、快速上手、支持/不支持清单、发布说明、本地 tag `v0.1.0-rc1`。

12 小时稳定性运行最初也列为工作项。用户于 2026-11-08 删除了它；已开始的那次运行不计通过，也不计失败。

## 发布清单 {#release-list}

| 项目 | 要求 |
| --- | --- |
| 构建与单元测试 | 网关 `make build`、`make test`；扩展构建；不含实验容器用例的集成测试 |
| 客户端与语义 | 7 客户端冒烟；SQL/RESP 核心差分；outbox 示例 |
| 安装 | 全新安装；从 `0.52` 升级到当前 schema |
| G5 | 跑一次。`synchronous_commit=off` 时 `GET` ≥ 10,000 次/秒、`SET` ≥ 5,000 次/秒、p50 ≤ 2 ms；`on` 只记录 |
| B1 | 热键基准，跑一次 |
| 官方测试 | 与支持范围对应的 Redis 7.2.4 测试文件，native RESP2 跑一次；失败项列入已知问题 |
{.wide}

`v0.1.0-rc1` 的结果见[状态](/docs/redis/status/#verified)页。

## 推迟项 {#deferred}

1. 按键写并发：去掉除 `GET`/`SET` 外写命令的数据库级串行（[说明](/docs/redis/compatibility/#serialization)），需要先做一次完整的并发审计。
2. 交付阶段 P5 与 P6。
3. `synchronous_commit=on` 时 `SET` p50 ≤ 2 ms。
4. Celery 与 Sidekiq 默认路径；编码、`DEBUG` 与 `OBJECT` 保真；`MIGRATE` 合同；外部 ACL 文件；多网关。
5. EL 与 Ubuntu 安装包。

既有范围决定继续有效，例如[持久化与复制的范围](/docs/redis/design/persistence-scope/)。
