---
title: "与 Silo 的集成"
description: "Silo 在哪些地方假设了纠删码，以及为什么 IAM 与原生授权同时生效。"
weight: 30
icon: fa-solid fa-plug
---

在 Silo 中接入 PostgreSQL 后端远不止替换 `newObjectLayer()` 构造函数这么简单。虽然 Silo 将对象与配置文件的读写统一收敛到了 `ObjectLayer` 接口，但 `cmd/` 下的启动引导、后台工作器、HTTP 处理器以及 IAM 鉴权入口中仍存在大量针对分布式纠删码（`erasureServerPools`）的隐含假设。

本页记录阶段 0 源码接缝审计梳理出的关键耦合点，以及 `pgsilo` 如何在不破坏原有纠删码模式的前提下逐一解耦。

## 启动引导、DSN 解析与并发预算 {#startup-and-budgets}

| `cmd/` 子系统 | 原有纠删码假设 | PostgreSQL 后端适配方案 |
| --- | --- | --- |
| 命令行与环境变量解析（`server-main.go`、`common-main.go`） | 要求必须传入磁盘目录参数或 `MINIO_VOLUMES`，并将参数按本地文件系统路径规范化 | 在磁盘路径解析前识别 `SILO_PG_DSN` 或单个 `postgres://` / `postgresql://` URI；禁止与磁盘参数混用；在调试输出与错误日志中脱敏 DSN 密码 |
| 节点间 RPC 网格（`grid.go`、`internal/grid`） | 无条件基于 `globalEndpoints` 建立节点间 WebSocket 通信网格与分布式锁网格 | 当启用 `globalIsPGBackend` 时跳过 `grid` 与 `lock-grid` 初始化；多网关仅通过 PostgreSQL 事务与 `LISTEN/NOTIFY` 协调 |
| 默认并发请求上限（`handler-api.go: apiConfig.init`） | 当 `api requests_max <= 0` 时调用 `slices.Max(setDriveCounts)` 计算内存预算——在无磁盘端点的 PG 模式下会因空切片直接触发 **panic** | 改为按 `min(SILO_PG_MAX_CONNS, 内存上限 / (2 * SILO_PG_SEGMENT_SIZE), api requests_max)` 计算并发上限，并配合 `SILO_PG_QUEUE_TIMEOUT` 准入队列 |
| 桶元数据批量加载（`bucket-metadata-sys.go`） | 批次步长按 `globalEndpoints.ESCount() * 10` 计算，当 `ESCount() == 0` 时步长为 `0`，导致启动死循环 | 强制使用 `max(1, ...)` 保底步长，确保空库与非空库均能正常加载桶元数据 |
| 部署标识与健康就绪探针（`erasure-server-pool.go`、`server-main.go`） | 在 `newErasureServerPools` 内部生成部署 UUID，并在单盘模式下打印奇偶校验警告 | 在 `silo.meta` 中持久化稳定的 `deployment_id`，完成 schema 校验/迁移后显式调用 `setObjectLayer`，屏蔽不相关的纠删码奇偶校验警告，并将 `/minio/health/cluster/read` 与 `/minio/health/cluster` 拆分为数据库可读与可写探针 |
{.wide}

## 守卫 20 处 `.(*erasureServerPools)` 类型断言 {#type-assertions}

对 `cmd/` 的静态审计共发现分布在 9 个文件中的 20 处 `.(*erasureServerPools)` 类型断言（涉及 `admin-handlers-pools.go`、`admin-handlers.go`、`background-newdisks-heal-ops.go`、`data-usage.go`、`erasure-multipart-listing.go`、`global-heal.go`、`notification.go`、`peer-rest-server.go` 和 `site-replication.go`），以及若干未做类型断言但直接引用纠删码全局状态的处理器：

- **存储池退役、再平衡与磁盘修复**：所有存储池状态、退役（decommission）、再平衡（rebalance）与修复（heal）管理接口在 PostgreSQL 模式下直接在入口层返回 `NotImplemented`，避免触碰未初始化的 `globalAllHealState`。
- **桶复制与远端分层**：在 PostgreSQL 模式下不启动后台复制重同步、跨站点复制与远端分层（tiering）工作器，同时保证 `DeleteBucket` 与监控指标处理器引用相关全局对象时的空指针安全。
- **管理信息与容量统计（`madmin`）**：`StorageInfo` 与 `/minio/metrics/v3/pg` 直接汇报 PostgreSQL 数据库物理大小、桶逻辑配额及 `minio_pg_capacity_known = 0`（在 Console 中显示为 `Unknown` 容量），而不是伪造虚拟磁盘容量。

## `.minio.sys` 系统文件落库（`silo.sys_files`） {#sys-files}

Silo 将服务端配置（`config.json` 与配置变更历史）、IAM 用户/组/策略/服务账号以及每桶元数据（`.minio.sys/buckets/<bucket>/.metadata.bin`）作为对象存储在保留的 `.minio.sys` 系统桶中。

在 PostgreSQL 模式下，针对 `.minio.sys` 的读写被路由至 `silo.sys_files` 表：

1. **精确对象删除与前缀子树删除区分**：`deleteConfig` 会传入 `DeletePrefix=true, DeletePrefixObject=true` 以删除单个配置文件，实现上必须精确匹配该路径，避免误删共享同一前缀的相邻系统文件（如 `a` 与 `ab`）。
2. **异步 `Walk` 支持 IAM 启动加载**：`IAMObjectStore.listIAMConfigItems` 调用 `ObjectLayer.Walk` 后从返回的 channel 消费记录；`pgsilo` 在 `silo.sys_files` 上实现了有序前缀遍历（含 IAM 墓碑记录），并在完成或取消时正确关闭 channel。
3. **只读备库安全启动**：在只读网关（`SILO_PG_READ_ONLY=on` 或 `pg_is_in_recovery() = true`）启动时，仅以只读方式加载已存在的 `.minio.sys` 配置与 IAM 格式标记，绝不向备库写入默认配置文件。

## `SelectObjectContent` 多次 Seek 的快照一致性 {#s3-select-snapshots}

在 Silo 的 `SelectObjectContentHandler` 中，处理器先调用一次 `GetObjectInfo` 获取对象信息，随后创建 `NewObjectReadSeekCloser` 交给 S3 Select 引擎（尤其是解析 Parquet 与 CSV 时），在每次 seek 回调中再次独立调用 `GetObjectNInfo`，且未固定 `VersionID`。

在纠删码模式下，单机进程内读锁即可阻止查询期间的覆盖；但在 PostgreSQL 多网关或 SQL 并发写入场景下，两次 seek 之间对象可能被另一网关或 `silo_api` 覆盖（或替换 `null` 版本）。为防止 S3 Select 将新旧两代对象的字节拼接在一起，`pgsilo` 在首次查询元数据前即建立一个贯穿整个请求生命周期的 `REPEATABLE READ READ ONLY` 快照，供初始 `GetObjectInfo` 与后续所有 seek 回调共用，直至流关闭时释放。

## 为什么 `iam_and_pg` 不能直接复用 `globalAuthZPlugin` {#authz-intersection}

早期架构草案曾计划通过挂载 Silo 现有的 `globalAuthZPlugin` 插件钩子来实现 PostgreSQL 原生授权（`iam_and_pg`）。然而审计 `cmd/iam.go` 中的 `IAMSys.IsAllowed` 发现，该插件分支存在短路行为：

```go
if authz := newGlobalAuthZPluginFn(); authz != nil {
    ok, err := authz.IsAllowed(args)
    return ok
}
```

一旦设置了 `globalAuthZPlugin`，`IAMSys.IsAllowed` 会**直接返回插件的判定结果并立即退出**——完全绕过了后续的内置账号检查、服务账号父策略与内联策略求交（`IsAllowedServiceAccount`）、STS 会话策略限制（`IsAllowedSTS`）以及 IAM 显式 `Deny` 规则。

为确保安全边界不被绕过，`pgsilo` 将 PostgreSQL 原生角色权限实现为**完整 S3 IAM 校验通过之后的附加 `AND` 检查**：

1. 请求必须首先通过完整的内置 S3 IAM 判定（包括显式 `Deny`、桶策略、服务账号限制与 STS 会话策略）。
2. 当数据库启用了 `silo.set_native_auth_mode('iam_and_pg')` 时，网关在 `silo.native_auth_principals` 中查找当前已认证 S3 身份（服务账号与 STS 临时凭据映射至其可信父 IAM 用户）绑定的 PostgreSQL 角色，并校验该角色在目标桶 `silo_bucket` ACL 关系上是否具备对应表权限（`SELECT`、`INSERT`、`UPDATE`、`DELETE` 或建桶函数的 `EXECUTE`）。
3. 只有 IAM 与 PostgreSQL 原生权限**同时允许**时才放行请求；PostgreSQL 的 `GRANT` 绝不会把 IAM 的拒绝变成允许。
