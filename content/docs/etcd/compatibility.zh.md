---
title: "兼容性"
description: "支持的 RPC、限制、与 etcd 的差异，以及相应的验证证据。"
weight: 30
icon: fa-solid fa-list-check
---

本页说明 `pgetcd` `v0.1.0-rc2`（本地 tag 指向提交 `81691bc`，2026-11-08 完成验证）与 2026-10-08 冻结验收候选（`0.1.0-p1`）的 API 范围、资源限制、明确声明的行为差异及验证证据。`v0.1.0-rc1`（提交 `250df4c`）已被取代，文中注明处保留了它的结果。

## MVP 支持范围 {#scope}

`pgetcd` 在单个 PostgreSQL 18 主库上提供 etcd v3 gRPC API 的子集。

| 领域 | `v0.1.0-rc2` 支持内容 |
| --- | --- |
| 部署模型 | 单个 PostgreSQL 18 主库；每个租户一个网关进程，对应一个独立数据库与一个 SQL 角色 |
| KV | `Range`、`Put`、`DeleteRange`、`Txn`，含按历史修订读取、条件比较、嵌套分支与 `prev_kv` |
| 压缩 | `Compact`，仅支持逻辑压缩 |
| 租约 | `LeaseGrant`、`LeaseRevoke`、`LeaseTimeToLive`、`LeaseLeases`、`LeaseKeepAlive` |
| Watch | 单条流复用多个 watch、指定起始修订、事件过滤、`prev_kv`、进度通知、分片与断线重连 |
| 集群与状态 | `MemberList` 与 `Status`，向客户端报告单个逻辑成员；`Alarm` 列表查询，返回空列表 |
| 客户端认证 | 双向 TLS，校验证书 URI SAN `spiffe://pgetcd/tenant/<tenant>` |
| 平台 | Linux amd64 与 arm64；PostgreSQL 18.6 |
{.wide}

MVP 目标场景：

- 使用官方 etcd Go `clientv3` 或 `etcdctl` 的应用（配置管理、服务发现与基于租约的协调）。
- 小规模集群或开发测试集群的 Kubernetes `kube-apiserver` 存储后端。

`v0.1.0-rc2` 不支持的能力：

- **未实现的 RPC（返回 gRPC `Unimplemented`）**：`RangeStream`、物理压缩 `Compact`（`physical=true`）、全部 `Auth`/`User`/`Role` 认证接口、成员变更（`MemberAdd`、`MemberRemove`、`MemberUpdate`、`MemberPromote`）、除 `Status` 和 `Alarm` 列表查询外的 Maintenance 接口（告警的激活与解除、`Defragment`、`Hash`、`HashKV`、`Snapshot`、`MoveLeader`），以及 `Lock` 和 `Election` 服务。
- **高可用（HA）语义**：主库切换期间不提供自动 fencing，也不承诺切换窗口内的响应一致性。PostgreSQL 主库切换后，运维人员需将 `PGETCD_DSN` 指向新主库并重启网关。
- **HTTP/JSON 网关**：仅提供 gRPC 接口。
- **从库读取、单 PostgreSQL 实例超过 8 个租户库、原地升级迁移与性能 SLA**。

### 为什么不支持 Patroni {#patroni}

Patroni 的 `etcd3` 客户端不使用 gRPC，而是通过 etcd 的 HTTP/JSON 网关请求 `/version`、`/v3/kv/range`、`/v3/kv/txn`、`/v3/lease/grant` 与 `/v3/watch`。`pgetcd` `v0.1.0` 仅提供 gRPC，因此 Patroni 无法将其用作 DCS。

HTTP/JSON 网关与 Patroni 验证列入 MVP+1 计划。即使未来支持，作为 Patroni DCS 的 `pgetcd` 也必须部署在另一套独立的 PostgreSQL 集群上；如果让 Patroni 集群把自己的 DCS 放在自身数据库中，故障切换时会产生循环依赖。

## RPC 覆盖范围 {#rpc}

| RPC 组 | 已实现行为 | 运行限制 |
| --- | --- | --- |
| `Range`、`Put`、`DeleteRange`、`Txn` | 二进制键值、历史读取、排序与过滤、条件比较、嵌套分支、`Txn` 内读己之写、`prev_kv`、绑定租约 | 请求与响应大小及嵌套深度受限；单次请求仅访问一个租户 |
| `Compact` | 逻辑压缩、推进历史锚点、保留压缩边界事件 | `physical=true` 返回 `Unimplemented` |
| `LeaseGrant`、`LeaseKeepAlive`、`LeaseTimeToLive`、`LeaseLeases`、`LeaseRevoke` | 持久化租约表、后台工作进程驱动过期、撤销或过期时原子删除绑定键 | 单个 PostgreSQL 事务只允许一次公开租约调用，不可与 KV 调用混用 |
| `Watch` | 单流多 watch、创建与取消、过滤、`prev_kv`、`RequestProgress`、分片与重连 | 单租户流数与缓冲字节受限；创建响应本身不推进进度游标 |
| `MemberList`、`Status` | 报告单个逻辑租户成员、经提交认证的集群与成员身份、当前修订号与关系表大小 | 不模拟 Raft 节点拓扑 |
| `Alarm`（`v0.1.0-rc2` 起） | 列表查询返回带认证响应头的空列表；租户未就绪时返回 `Unavailable` | 告警的激活与解除返回 `Unimplemented` |
{.wide}

从 `v0.1.0-rc2`（提交 `81691bc`）起，`Maintenance.Alarm` 响应列表查询，`etcdctl endpoint health` 显示 healthy：2026-11-08 的 `etcdctl` 3.6.15 与 3.7.2 探针为 `50 PASS / 0 FAIL`。`v0.1.0-rc1` 上同样的探针为 `48 PASS / 2 FAIL`，失败项均为 `endpoint health`。

## 版本基线与兼容版本声明 {#versions}

`v0.1.0-rc2` 根目录构建（提交 `81691bc`，自 `v0.1.0-rc1` 以来依赖未变）与 2026-10-08 冻结的 P0/P1/P2 验收候选使用以下组件版本（来自 `versions.lock.json` 与构建元数据）：

| 组件或标识 | `v0.1.0-rc2` 根目录构建 | 2026-10-08 冻结候选 |
| --- | --- | --- |
| PostgreSQL | `18.6`（`REL_18_6`） | `18.6`（`REL_18_6`） |
| Go 工具链 | `1.27.3` | `1.27.1` |
| etcd API / `clientv3` | `3.7.2` | `3.6.15`、`3.7.2` |
| 参考 etcd 服务端 | `3.6.15`、`3.7.2` | `3.6.15`、`3.7.2` |
| Kubernetes 参考源码树 | `1.36.4`、`1.37.1` | `1.36.4`、`1.37.1` |
| gRPC / protobuf / `pgx` | `1.84.0` / `1.36.12` / `5.11.0` | `5.11.0`（`pgx`） |
| 网关产品版本字符串 | `0.1.0` | `0.1.0-p1` |
| 扩展版本 / SQL ABI / schema | `0.1.0` / `1` / `2` | `0.1.0` / `1` / `2` |
| 对外声明的 `Status.Version` | `3.6.0` | `3.6.0` |
{.wide}

为什么 `Status` 对外声明 `3.6.0`：

- 开启 `RejectOldCluster` 时，`clientv3` `v3.6.15` 要求服务端至少为 `3.5.0`，`clientv3` `v3.7.2` 要求至少为 `3.6.0`（声明 `3.5.12` 的对照测试会被 3.7 客户端拒绝）。
- Kubernetes `1.36.4` 与 `1.37.1` 的 `feature_support_checker` 会解析 `Status.Version` 以决定是否启用 `RequestWatchProgress`，并拒绝低于 `3.4.31` 以及处于 `[3.5.0, 3.5.13)` 区间的版本。
- 声明 `3.6.0` 同时满足上述客户端检查，选中的客户端分支与 `3.6.15` 一致，且不代表已实现 etcd 3.6 的全部 RPC。

## 资源限制 {#limits}

| 资源 | 上限 |
| --- | --- |
| gRPC 接收 / 发送消息大小 | `1,572,864` 字节（1.5 MiB） / `8 MiB` |
| SQL JSONB 请求信封 | `2 MiB` |
| KV / `Txn` 响应树 | `8 MiB` 保守预算（`p2-kv-response-v1`） |
| 普通租约响应 / 旧版 Tail | 各 `2 MiB` |
| `_tail_v2` 单个完整修订 | `8 MiB`；最多 `4,096` 个事件 |
| 写入键长度 | `1`–`2,048` 字节 |
| `Txn` 嵌套深度 / 比较与子操作总数 | 深度 `8` / `compare`、`success`、`failure` 合计 `128` |
| 单库活动租约数 | `1,024` |
| 单个租约绑定的键数 | 最多 `4,096`，同时受完整撤销字节预算约束 |
| 单 PostgreSQL 实例受管租户库数 | 最多 `8`（`pg_etcd.databases`） |
{.wide}

准入检查会为当前修订以及未来租约整批撤销所需的完整修订预留序列化空间，因此上游 `etcd` 能接受的大请求或大租约绑定在 `pgetcd` 中可能因预算不足返回 `ResourceExhausted`。网关连接数与 Watch 缓冲配置见[配置参考](/docs/etcd/reference/configuration/#capacity)。

## 明确差异与协议观测结论 {#differences}

- **仅在主库串行执行事务**：所有请求均在 PostgreSQL 主库上执行，包括携带 `serializable=true` 的 `Range`。读写请求都会锁住唯一的 `etcd.meta` 行（`FOR UPDATE`），读请求也会写入记 WAL 的发布屏障，且只有在同步 `COMMIT` 无警告成功后才向客户端发出响应。
- **非键字段 `Range` 排序的确定性次排序**：上游 `etcd` `3.6.15` 与 `3.7.2` 对 `CREATE`、`MOD`、`VERSION`、`VALUE` 排序时，比较器只比较目标字段并调用 `sort.Sort`，相等值之间的顺序未定义。`pgetcd` 在 `ASCEND`、`DESCEND` 和 `NONE` 下统一按 key 字节序升序（`key ASC`）排列相等项。在与参考服务端的 186 条相等值排序对照向量中，59 条逐字节一致，127 条仅存在相等组内排列差异（76 条）或 `limit` 穿过相等组时的合法成员选择差异（51 条），语义违例为 0。当 `sort_order = NONE` 搭配非键排序目标且带有正数 `limit` 时，`pgetcd` 保留上游“先按 key 顺序取 `limit + 1` 前缀、再按目标字段排序截断”的行为。
- **修订号与 `Compact` 边界行为（对照 etcd `3.6.15` 与 `3.7.2` 核实）**：
  - 全新存储初始修订号为 `R = 1`；`Compact(-1)` 返回 `ErrCompacted`，首次 `Compact(0)` 成功，首次实际写入分配 `R = 2`。
  - 执行 `Compact(0)` 之后，顶层 `Range(revision <= 0)` 会解析为当前修订号并成功返回，但 `Txn` 内部的 `Range(-1)` 会在预检阶段返回 `ErrCompacted`。
  - 同一个 `Txn` 内排在 `Put` 前面的 `Range` 或空删除 `DeleteRange`，其子响应头中的 `revision` 保持写入前的旧值 `R`，而 `Put` 与顶层 `Txn` 响应头为 `R + 1`。单独执行的空 `DeleteRange` 不分配修订号。嵌套 `Txn` 的子响应头 `revision` 为 `0`。
- **Watch 压缩边界与进度通知规则**：
  - 在压缩边界修订 `C` 上，`Watch` 仍会收到 `DELETE` 事件，但即使请求了 `prev_kv=true` 也不会附带 `prev_kv`。
  - 在修订 `R` 处以 `start_revision = 0` 创建的 watcher，可以在收到 `R + 1` 的首个事件前合法收到修订为 `R` 的 `RequestProgress` 通知；而显式指定未来修订 `start_revision > R` 的 watcher 会阻塞整条流（`watch_id = -1`）的进度通知，直至追平或取消。
- **租约（Lease）**：
  - 自动生成的租约 ID 与实时剩余 TTL 不与另一台服务器对齐；请求 `TTL = 1` 时最小授予 `TTL = 2`。
  - 重复创建已存在的租约 ID 返回 `FailedPrecondition`；查询不存在或已过期的租约返回成功且 `TTL = -1`；撤销未绑定任何键的空租约不会递增 KV 修订号。
  - PostgreSQL 或后台进程重启后，所有活动租约都会按完整授予 TTL 重新计时，因此故障重启只会推迟过期，绝不会提前过期。
- **`MemberList` 与 `Status`**：
  - `MemberList` 返回租户对应的单个逻辑成员；`Status` 将该成员 ID 报告为 `leader`，`raftTerm` 固定为 `0`。
  - `dbSize` 与 `dbSizeInUse` 统计 PostgreSQL 中 `etcd` schema 下关系表已分配的字节数（含膨胀），而非 `bbolt` 文件大小。

## Kubernetes 存储与一致性测试 {#kubernetes}

Kubernetes 兼容性在两个构建上做过两个层级的验证：

1. **`v0.1.0-rc1` 上的上游 `k8s.io/apiserver` 存储探针（提交 `7e43446`，Linux amd64，2026-11-08）**：
   - Kubernetes conformance 不在 MVP 验证范围内（见 [MVP 目标](/docs/etcd/design/mvp-goal/#verification)）。下面的探针没有在 `v0.1.0-rc2` 上重跑。
   - `v0.1.0-rc1` 对真实网关执行了上游 `k8s.io/apiserver` `v0.36.4` 与 `v0.37.1` 的 `etcd3` 存储探针：两个版本均为 **65 PASS / 0 FAIL**。
   - 在默认启用 Beta 特性 `EtcdRangeStream` 的 Kubernetes `1.37.1` 中，存储客户端先尝试 `RangeStream`，收到 0 个分片与 `Unimplemented` 后调用 `feature_support_checker` 的 `MarkUnsupported`，随后平滑回退到一元 `Range` 读取。
2. **2026-10-08 冻结候选（`0.1.0-p1`，扩展 `b0e08f12`，网关 `935d9fd4`）上的完整存储套件与选定 conformance**：
   - 覆盖 `k8s.io/apiserver/pkg/storage/etcd3/...` 与 `k8s.io/apiserver/pkg/storage/cacher/...` 全部包（含 8 MiB `p2-kv-response-v1` 预算与 `pool_size = 32` 下 10,001 个对象的 `TestConsistencyCheckerDigestMatches` 缓存追平与分页校验）：
     - Kubernetes `1.36.4`（提交 `bb826b1d`，12 个包，243 个顶层测试，1,227 个测试节点）：**1,219 PASS / 0 FAIL / 8 个上游跳过**。
     - Kubernetes `1.37.1`（提交 `f78e7223`，14 个包，233 个顶层测试，1,209 个测试节点）：**1,196 PASS / 9 FAIL / 4 个上游跳过**。9 个失败节点全部落在明确声明不支持的能力上：6 个断言原生 `RangeStream` 流式输出的叶子节点（`TestGetListStreamMultiChunk`、`TestWatchChanSync/RangeStream`、`TestWatchChanSyncStreamMatchesPaginated`、`TestWatchChanSyncStreamMetrics`）、1 个调用物理压缩 `WithCompactPhysical()` 的测试（`TestWatchChanSyncStreamCompactionError`），以及 2 个向上传播子测试失败的父节点。
   - 同一 2026-10-08 冻结候选还跑通了选定的 Kubernetes conformance 集合：`1.36.4` 通过 **446 项**，`1.37.1` 通过 **462 项**，运行时跳过为 0。该结果仅归属于 2026-10-08 冻结候选，`v0.1.0-rc1` 和 `v0.1.0-rc2` 都没有重跑 conformance。

## 验收证据汇总 {#evidence}

| 测试套件 | 构建与平台 | 结果 |
| --- | --- | --- |
| `v0.1.0-rc2` 官方客户端探针 | 提交 `81691bc`，Linux amd64，2026-11-08 | `etcdctl` `3.6.15` 与 `3.7.2`：`50 PASS / 0 FAIL`，包括 `endpoint health` |
| `v0.1.0-rc2` 并发压测 | 提交 `81691bc`，Linux amd64，默认 `pool_size = 32`，2026-11-08 | 64 和 128 并发各几分钟：被拒绝的请求 `0`，就绪撤销 `0` 次；长连接 Watch 未断开，但持续写入时事件有延迟 |
| `v0.1.0-rc1` P1 混合模型审计 | 提交 `7e43446`，Linux amd64，2026-11-08 | 两个 mTLS 网关、5,002 个窗口内执行 `100,000` 次混合 KV 调用、`30,011` 次租约调用、`20,006` 次控制操作；未知结果 `0`；离线重放、独立 SQL 目录审计与双 Watch 流审计全部通过 |
| `v0.1.0-rc1` 官方客户端探针 | 提交 `7e43446`，Linux amd64，2026-11-08 | `etcdctl` `3.6.15` 与 `3.7.2`：`48 PASS / 2 FAIL`（失败均为 `endpoint health`）；`clientv3` `3.6.15` 与 `3.7.2` Watch 测试全部通过 |
| 冻结候选 P1 百万次混合模型审计 | 2026-10-08 冻结候选（`0.1.0-p1`） | 单主库、2 个网关、4 个并发 worker、16 个热点键与轮换 Watch 流下执行 `1,000,000` 次混合调用，通过独立模型与 Watch 审计 |
{.wide}

`v0.1.0-rc2` 的结果、性能数字与已知问题见[状态](/docs/etcd/status/)；`v0.1.0-rc1` 的完整结果见[发布记录](/docs/etcd/releases/)。
