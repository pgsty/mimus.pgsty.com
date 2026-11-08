---
title: "设计"
description: "pgsilo 为什么存在，以及塑造它的设计决策。"
weight: 100
icon: fa-solid fa-compass-drafting
---

本节记录 `pgsilo` 的工程取舍与内部架构设计：为什么选择“Silo 前端 + PostgreSQL `ObjectLayer` 后端”路线、S3 与 SQL 如何共用同一套事务状态机，以及多网关缓存与后台维护任务如何保证一致性。

## 设计文档目录 {#documents}

| 文档 | 主题 |
| --- | --- |
| [为什么做 PostgreSQL 后端](/docs/s3/design/why/) | 目标场景、`pgs3` 的经验教训、何时选择 PostgreSQL 模式与纠删码模式，以及容量边界 |
| [设计决策](/docs/s3/design/decisions/) | `ObjectLayer` 接缝、8 MiB `bytea` 分段、`commit_seq` 版本排序、锁层次结构与被否决的替代方案 |
| [与 Silo 的集成](/docs/s3/design/silo-integration/) | 梳理 Silo 前端中的纠删码假设、`.minio.sys` 系统文件持久化、S3 Select 快照隔离与 `iam_and_pg` 权限求交 |
| [SQL 接口设计](/docs/s3/design/sql-api/) | `silo`、`silo_api` 与 `silo_bucket` 三层 schema 隔离、`session_user` 鉴权硬化与每桶 `security_barrier` ACL 视图 |
| [IAM 控制面](/docs/s3/design/iam-control-plane/) | 连接池隔离、5 秒权限租约、备库复制心跳与 schema 14 `revision_token` 脑裂修复 |
| [生命周期与对象锁定](/docs/s3/design/lifecycle-lock/) | 数据库层权威 WORM 保留检查、游标式生命周期扫描与带 epoch 隔离的维护租约 |
| [MVP 目标](/docs/s3/design/mvp-goal/) | 2026-11-08：作为实验性后端并入 Silo；支持分级、发布检查清单、并入前提 |
| [2026-11-08 状态评审与基线](/docs/s3/design/review-2026-11-08/) | 测试为什么收不了尾、`299378b` 上的运行时基线、IAM 快照实验与请求排队修复 |
{.wide}
