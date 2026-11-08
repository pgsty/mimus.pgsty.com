---
title: "状态"
description: "当前候选版本、在其上验证了什么、已知问题与后续路线。"
weight: 80
icon: fa-solid fa-flask-vial
---

## 当前候选版本 {#candidate}

pgredis 处于**候选版本**状态。当前候选为 `v0.1.0-rc1`：产品版本 `0.1.0`，扩展 schema `0.54`，ABI `3`，面向 Debian 13（`amd64` 与 `arm64`）上的 PostgreSQL 18.6。

- 安装包于 2026-11-08 从提交 `11411411d72ab45456904cc602cefbb13b68ff25` 构建。
- 本地 tag `v0.1.0-rc1` 指向提交 `2f8ee8d6a`。它的产品文件与 `11411411d` 相同，只增加了发布回归记录。`main` 分支位于 `2d313bc7c`。
- tag 只存在于本地仓库：没有远程仓库，没有公开的 tag，也没有公开下载。

当前目标和发布清单见 [MVP 目标（v0.1.0）](/docs/redis/design/mvp-goal/)。

## v0.1.0-rc1 的发布回归 {#verified}

以下结果都来自 `11411411d` 构建的安装包，记录于 2026-11-08。功能项在 Debian 13 容器中运行，使用 PGDG 的 PostgreSQL 18.6；G5 与 B1 在一台 AMD Ryzen AI MAX+ 395 主机上的 4 CPU / 2 GiB 容器中运行，`fdatasync` 约 0.19 ms。

| 项目 | 结果 |
| --- | --- |
| 网关 `make build` 与 `make test`；扩展构建 | 通过 |
| 集成测试（不含依赖实验容器的用例） | 302 通过、55 跳过、3 失败；这 3 项在本版本之前就失败 |
| 7 客户端冒烟（native 与 Redis ACL × RESP2/RESP3；`ioredis` 只测 RESP2） | 338/338 项通过 |
| SQL/RESP 核心差分（Linux 编译的 Redis 7.2.4 参考） | RESP 四个配置各 5,187/5,187；SQL 两个配置各 5,151/5,151 |
| 事务 outbox 示例（native 与 Redis ACL × RESP2/RESP3） | 每个配置 46/46 项通过 |
| 全新安装；从 schema `0.52` 升级到 `0.54` | `amd64` 与 `arm64` 均通过；升级后每个键的 `DUMP` 和绝对到期时间不变 |
| G5（`SET`/`GET`，50 个客户端，无 pipeline） | `synchronous_commit=off`：`SET` 20,056 次/秒，p50 1.527 ms；`GET` 32,787 次/秒，p50 0.775 ms。`on`：`SET` 8,423 次/秒，p50 5.215 ms；`GET` 29,833 次/秒，p50 0.807 ms |
| B1（单个热键） | `on`：`INCR` 2,469 次/秒，`LPUSH` 2,057 次/秒。`off`：`INCR` 6,207 次/秒，`LPUSH` 4,902 次/秒 |
| 官方 Redis 7.2.4 子集（20 个文件，native RESP2，排除复制、Redis 持久化、`DEBUG`、maxmemory、大内存和本地进程标签） | 1,090 通过、6 失败、4 个文件中途中止、79 项按标签排除 |
{.wide}

稳定性运行、插桩构建和 Go race 检查不在 MVP 发布清单中。更早检查点的结果见[兼容范围](/docs/redis/compatibility/#testing)。

## 已知问题 {#known-issues}

以下问题都不阻断本候选版本。

- 除普通 `GET`/`SET` 外，写命令取得数据库级排他锁，并持有到提交完成，包括 WAL 刷盘。写入不同的键也要排队，见[按数据库串行](/docs/redis/compatibility/#serialization)。
- `synchronous_commit=on` 时，`SET` 的 p50 约 5.2 ms，高于原定的 2 ms。
- 不支持 Lua 脚本与 Functions。Celery 和 Sidekiq 的默认配置无法运行。
- `OBJECT IDLETIME`/`FREQ` 访问跟踪与 List 精确布局跟踪默认关闭，见[对象元数据与 List 编码](/docs/redis/compatibility/#object-metadata)。
- 角色用 `NOLOGIN` 禁用、再以新密码恢复后，已认证的 native 会话在下一次需要新的后端连接时返回"结果未知"错误，客户端需要重新执行 `AUTH`。
- 官方测试：无参数 `UNSUBSCRIBE`/`PUNSUBSCRIBE` 之后立即 `PUBLISH`，计数可能仍包含旧订阅者（2 项失败）；一次请求多个段的 `INFO` 与 Redis 不同（2 项失败）；`CLIENT LIST` 与 `CLIENT INFO` 的字段与 Redis 不同（2 项失败）。`multi`、`pubsub`、`introspection` 三个文件在 Lua 用例处中止，`introspection-2` 在 `OBJECT IDLETIME` 处中止。

## 后续路线 {#roadmap}

推迟到 `v0.1.0` 之后的工作，按优先级排列：

1. 按键写并发：先做完整的并发审计，再去掉数据库级写锁。
2. 交付阶段 P5 与 P6。
3. `synchronous_commit=on` 时 `SET` p50 ≤ 2 ms。
4. Celery 与 Sidekiq 默认路径；编码、`DEBUG` 与 `OBJECT` 保真；`MIGRATE` 合同；外部 ACL 文件；多网关；EL 与 Ubuntu 安装包。
