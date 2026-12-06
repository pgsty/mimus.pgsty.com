---
title: "架构"
description: "pgetcd 的组件、请求路径、租户边界与持久化状态。"
weight: 40
icon: fa-solid fa-diagram-project
---

pgetcd 在 PostgreSQL 之上实现 etcd v3 [服务型 API 协议](/docs/concepts/architecture/#protocol-classes)网关。Go 进程负责 gRPC 与租户连接，C 扩展 `pg_etcd` 负责存储语义，所有持久状态都保存在 PostgreSQL 中。

每个网关进程服务一个配置好的租户，连接固定的 PostgreSQL 主库。多节点高可用与主备自动切换属于 MVP 之后的 [HA 路线](/docs/etcd/design/ha-roadmap/)。当前验证边界见[项目状态](/docs/etcd/status/)。

## 组件 {#components}

| 组件 | 职责 |
| --- | --- |
| Go 网关 | 解码 protobuf 请求、检查输入限制、认证客户端、转换 SQL 响应封装 |
| Publisher（网关响应发布组件） | 管理 SQL 事务，在同步 `COMMIT` 成功前保留响应 |
| 租户 Watch 服务 | 读取已提交事件批次、管理各个 Watch、限制队列容量 |
| `pg_etcd` | 执行 `Txn`、分配修订号、保存事件、管理租约状态、压缩历史 |
| `pg_kvcore` | 链接进 `pg_etcd` 的内部 C 辅助代码，不是独立扩展 |
| PostgreSQL | 保存持久表、串行化请求、管理快照、提交 WAL |
| 租约启动器和工作进程 | 为每个允许的数据库管理一个后台工作进程，重建租约截止时间 |
{.wide}

C 扩展不监听网络，也不嵌入 Go 运行时。Go 网关不独立分配修订号，也不自行判定租约到期。

## 请求路径 {#paths}

```text
etcd 客户端
    │ gRPC，租户 mTLS
    ▼
Go 网关 → Publisher → PostgreSQL 事务
                            │
                            ▼
                        pg_etcd
                   锁定 meta → 获取新快照
                   校验 → 执行 → 写入认证记录
                            │
                            ▼
                       同步 COMMIT
                            │
                            ▼
                    发布缓冲的 gRPC 响应
```

每个逻辑请求使用一个开启 `synchronous_commit = on` 的 `READ COMMITTED` 事务。扩展先锁定租户的元数据行，在锁等待结束后取得新快照。响应只要观察了状态，就必须在观察之后产生 WAL 写入，并在同步 `COMMIT` 正常完成后才能发布。[事务与修订号](/docs/etcd/architecture/transactions/)解释了这一顺序。

Watch 使用相同的发布边界。每个租户的事件读取器读取完整的已提交修订；PostgreSQL 通知用于唤醒读取器，定期轮询补偿丢失的通知。租约到期也通过 PostgreSQL 事务修改状态。详见 [Watch、Lease 与历史](/docs/etcd/architecture/watch-lease/)。

## 租户边界 {#tenants}

每个租户都有固定的端点、数据库、SQL 角色和证书策略。一个网关进程服务一个租户。两个网关进程可以使用各自的连接池服务同一个数据库。多个租户使用独立的进程配置和数据库绑定。

客户端请求不能选择数据库。键前缀只是应用约定，不构成隔离边界。分配凭据前请先阅读[安全](/docs/etcd/architecture/security/)。

## 持久状态 {#data}

`etcd` schema 中的七张核心表都是写入 WAL 的普通 PostgreSQL 表，保存当前值、完整事件、修订清单、历史基线、租约事实、逻辑身份和发布屏障。各表结构与不变量见[表结构](/docs/etcd/architecture/schema/)。

协议修订号不使用 PostgreSQL 序列分配。请求回滚不消耗修订号，同一请求内的全部实际 KV 变更共用一个修订号。

## 源码导航 {#source}

以下路径均相对于 pgetcd 实现仓库：

| 路径 | 主要内容 |
| --- | --- |
| `cmd/pgetcd/main.go` | 进程模式、租户启动、监听器和关闭流程 |
| `internal/gateway/` | gRPC 服务适配 |
| `internal/pgstore/`、`internal/pgflight/` | 响应发布和 SQL 事务管理 |
| `internal/watch/`、`internal/tenantservice/` | Watch 投递和租户就绪状态 |
| `extension/pg_etcd.c` | SQL 入口和请求执行 |
| `extension/pg_etcd--0.1.0.sql` | 表结构、SQL 函数和权限 |
| `extension/pg_kvcore/` | 修订预算和租约运行时 |
{.wide}

## 架构主题 {#topics}

- **[事务与修订号](/docs/etcd/architecture/transactions/)** — 锁后快照、修订号分配、读请求写屏障与同步 `COMMIT` 发布。
- **[Watch、Lease 与历史](/docs/etcd/architecture/watch-lease/)** — 完整修订投递、租约事实与工作进程恢复，以及历史基线压缩。
- **[表结构](/docs/etcd/architecture/schema/)** — `etcd` schema 的七张持久表、不变量与内部 SQL ABI。
- **[安全](/docs/etcd/architecture/security/)** — 租户 mTLS、证书 URI SAN 校验、数据库角色边界与资源准入限制。
{.cards}
