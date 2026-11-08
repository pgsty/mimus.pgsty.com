---
title: "IAM 控制面"
description: "连接池、咨询锁、5 秒上限，以及 schema 14 新增的修订令牌。"
weight: 50
icon: fa-solid fa-id-card
---

在多网关 `pgsilo` 部署中，网关会将 IAM 用户、用户组、策略、服务账号、STS 会话以及桶元数据缓存在内存中，以免每次普通 S3 请求都去查询 `.minio.sys` 系统表。然而，如果缓存缺乏严格的一致性水位与过期上限，管理员撤销凭据或删除策略后，旧权限就可能在另一台网关上继续生效数分钟。

本页阐述 `pgsilo` 如何将 IAM 与控制面缓存的不一致窗口严格收敛在 **5 秒**以内、如何隔离控制面流量与慢速对象流、如何校验只读物理备库的新鲜度，以及如何在 schema 14 中通过 `revision_token` 彻底消除异步主备切换后的缓存脑裂。

## 1. 三池连接隔离 {#pool-isolation}

如果对象分段读写、IAM 刷新、健康检查与 `LISTEN` 通知共用同一个数据库连接池，一旦并发的 256 MiB 慢速上传占满连接池，健康探针与权限撤权刷新就会被饿死。

因此 `pgsilo` 将单个网关的连接预算（`SILO_PG_MAX_CONNS`，默认 `32`）硬性切分为三个互不抢占的连接池：

| 连接池 | 默认大小 | 可配范围 | 职责边界 |
| --- | --- | --- | --- |
| 控制池（`SILO_PG_CONTROL_CONNS`） | `4` | `1`–`64` | 原子加载 IAM 快照、刷新桶元数据、每秒轮询 revision 水位，以及响应 `/minio/health/cluster*` 探针 |
| 协调池（`SILO_PG_COORD_CONNS`） | `2` | `2`–`64` | 1 条专用 `LISTEN silo_control_rev` 监听连接，外加串行化执行 IAM 控制面写事务的连接 |
| 数据池（`MAX - CONTROL - COORD`） | `26` | `>= 2` | 流式 S3 对象读写、分段上传，以及 `CopyObject` 的双连接原子预留 |
{.wide}

数据池即使完全打满，也绝不会挤占控制池或协调池的连接预算。

## 2. 串行化 IAM 写入与单快照全量重载 {#atomic-iam-refresh}

Silo 上游的 `IAMObjectStore` 在加载用户、组、策略映射和 STS 令牌时分多次独立读取文件并在内存中增量合并。在共享 PostgreSQL 后端下，多次独立读取可能观察到跨文件 IAM 变更的半成品状态。

`pgsilo` 重构了 IAM 持久化的读写两端：

- **串行化 IAM 写事务**：每次管理端变更 IAM 时，先从协调池获取连接并开启 `READ COMMITTED` 事务，获取全局唯一的 IAM 事务级咨询锁，在同一事务内完成旧状态比对合并、`silo.sys_files` 写入/删除以及 `silo.sys_revision` 递增。一旦连接中断，咨询锁与文件变更一并原子回滚。
- **单快照原子重载**：网关刷新 IAM 时，在控制池上开启 `REPEATABLE READ READ ONLY` 只读事务，在同一个一致性快照内一次性读取 `silo.sys_revision` 与 `silo.sys_files` 中的全部 IAM 记录（受文件数与总字节上限保护），完整解码用户、服务账号、STS 与策略映射后，一次性原子替换内存中的 IAM 缓存。

## 3. 5 秒权限新鲜度租约 {#five-second-lease}

每台网关对其内存中已安装的 IAM 快照强制执行最长 **5 秒**的租约（lease）：

1. **以查询发起时刻为单调计时起点**：5 秒租约的截止时间从网关向数据库**发起观测查询之前的单调时钟时刻**起算，而非慢查询返回之时。
2. **每秒轮询 + `LISTEN/NOTIFY` 唤醒提示**：网关每秒轮询一次 `silo.sys_revision`，同时监听 `LISTEN silo_control_rev` 以获得亚秒级唤醒。`NOTIFY` 仅作为加速提示；监听连接首次建立或断线重连时，强制触发一次全量快照重载。
3. **超时安全关闭（Fail-Closed）**：在放行任何依赖 IAM 的 S3 或管理请求前，中间件都会检查当前快照租约是否有效。若 5 秒租约已过期且无法从数据库确认最新状态，网关立即返回 HTTP `503` 拒绝服务，绝不依赖过期缓存放行。

## 4. 物理备库新鲜度与 500 毫秒时钟契约 {#standby-freshness}

在连接 PostgreSQL 物理备库的只读网关（`SILO_PG_READ_ONLY=on`）上，仅轮询备库本地的 `silo.sys_revision` 是不够的：如果备库流复制暂停或延迟了 10 分钟，备库依然会返回看似正常的旧 revision。

为严格限制备库上的权限撤权延迟：

- 连接主库的可写网关会定期写入一条带时间戳的控制面权威心跳记录，通过 WAL 流复制同步到备库（心跳更新不递增 `silo.sys_revision`，不会引发每秒全量重载 IAM）。
- 主库与备库主机的系统时钟偏差必须控制在 **500 毫秒以内**。
- 当备库网关轮询本地备库时，会从 5 秒租约窗口中扣除 `(当前时间 - 心跳时间戳) + 500 ms 时钟容差`。一旦复制停滞、主库没有可写网关发送心跳或主备时钟偏差超限，备库网关的权限租约会在 5 秒内到期并安全关闭（返回 `503`）。

## 5. Schema 14：`revision_token` 解决异步故障切换后的历史分叉 {#revision-token}

在演练 PostgreSQL 异步流复制主备切换时，暴露出一个仅靠整数 `revision` 无法防御的分叉反例：

1. 假设主库处于 `revision = 42`。管理员在主库撤销了某用户的权限（`revision` 变为 `43`），网关 A 刷新并缓存了 `revision = 43`。
2. 在 `revision = 43` 的 WAL 尚未复制到备库前，旧主库宕机，备库在 `revision = 42` 处被提升（promote）为新主库。
3. 新主库上发生了一次无关的控制面操作（例如新建了一个桶），使新主库的整数 `revision` 也从 `42` 递增到了 `43`。
4. 网关 A 轮询新主库，看到整数 `revision` 同样是 `43`——如果只比对整数 `revision`，网关 A 会误以为缓存一致并继续续租旧时间线上的权限状态。

**Schema 14 的修复方案（`revision_token`）**：

Schema 14 在单行表 `silo.sys_revision` 上新增了 `revision_token uuid` 列，并由 `BEFORE UPDATE` 触发器在每次 `revision` 变更时自动生成全新的随机 UUID（`gen_random_uuid()`）。

- 网关在安装 IAM 快照时同时记录 `(revision, revision_token, in_recovery)` 三元组。
- 轮询时**只有当整数 `revision` 与随机 UUID `revision_token` 同时相等**且主备恢复状态未变时，才允许续租 5 秒租约。
- 异步故障切换后，即使新主库演化出了相同的整数 `revision = 43`，其 `revision_token` 也必然不同，从而立即强制所有网关丢弃旧时间线缓存并执行全量 `REPEATABLE READ` 重载。
