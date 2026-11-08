---
title: "状态"
description: "当前候选版本、在其上验证了什么、已知问题与后续路线。"
weight: 80
icon: fa-solid fa-flask-vial
---

## 当前候选版本 {#candidate}

pgredis 当前处于**候选版本**状态。当前候选为 `v0.1.0-rc1`（2026-11-08，提交 `11411411d72ab45456904cc602cefbb13b68ff25`）：产品版本 `0.1.0`，扩展 schema `0.54`，ABI `3`，面向 Debian 13（`amd64` 与 `arm64`）上的 PostgreSQL 18.6 构建，未打 tag，未公开发布。

## 已验证内容 {#verified}

- **`v0.1.0-rc1`（`11411411d72a`，2026-11-08）：** 已构建 Debian 13 `amd64` 与 `arm64` 开发包，并在 4 CPU / 2 GiB 内存、`fdatasync` 约 0.19 ms 的容器环境中完成 G5（`GET`/`SET`）与 B1（单热键 `INCR` 与 `LPUSH`）性能基线测量（`synchronous_commit=on` 时 `SET` 8,423 次/秒、p50 5.215 ms，`GET` 29,833 次/秒；`off` 时 `SET` 20,056 次/秒、`GET` 32,787 次/秒；`on` 时单热键 `LPUSH` 从 schema `0.54` 之前的 64.6 次/秒提升至 2,057 次/秒）。
- **候选版本回归记录：** 在 `11411411d72a` 快照上，`v0.1.0-rc1` 的发布回归表与已知问题签署（`RC1-REGRESSION-PENDING`、`KNOWN-ISSUES-PENDING`）尚未记录。
- **早期检查点（2026-10-21 的 `715827aa0`、2026-10-30 的 `e8cb31f5`）：** 已记录核心 SQL/RESP 差分套件、七客户端冒烟测试、事务性发件箱示例（4 个配置各 `46/46` 项检查）、混合数据集 PostgreSQL 恢复（`246,784` 项断言）及官方 Redis 7.2.4 外部与服务器测试矩阵；详见[兼容性](/docs/redis/compatibility/#testing)。

## 已知问题 {#known-issues}

- 除普通 `GET`/`SET` 外，写命令在数据库级排他锁与 WAL 刷盘下按库串行执行。
- 开启 `synchronous_commit=on` 时，`SET` 的 p50 约为 5.2 ms（高于原定的 2 ms 指标）。
- 不支持 Lua 脚本与 Functions，Celery 与 Sidekiq 的默认配置无法启动。
- Schema `0.54` 默认关闭 `OBJECT IDLETIME`/`FREQ` 访问热度跟踪与精确 List 布局跟踪。
- 使用 `NOLOGIN` 禁用 PostgreSQL 角色并改密重新启用后，已认证的 native 会话下一次获取新后端连接时会返回未知结果错误，客户端需重新执行 `AUTH`。

## 后续路线 {#roadmap}

排在 `v0.1.0` 之后的工作包括：

- 按键写并发（在完成完整并发审计后移除库级写串行锁）。
- 完成 P5 与 P6 交付阶段。
- 在 `synchronous_commit=on` 下达到 `SET` p50 ≤ 2 ms。
- 完整 `MIGRATE` 合同、外部 ACL 文件、多网关支持，以及 EL 与 Ubuntu 软件包。
