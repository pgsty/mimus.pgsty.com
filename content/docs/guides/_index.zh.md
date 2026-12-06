---
title: 操作与运维指南
linkTitle: 操作指南
description: 面向实际工程任务的运维操作手册，涵盖实例规划、认证配置、备份恢复、扩展构建与容灾切换。
weight: 20
icon: fa-solid fa-screwdriver-wrench
cascade:
  theme_color: '#245f94'
  theme_color_dark: '#7eb6eb'
---

本栏目提供面向具体工程任务的操作指南，用于规划部署形态、配置客户端认证、演练备份恢复、编译扩展以及维护多主复制集群。

- [实例配置、端口规划与客户端认证](/zh/docs/guides/instance-planning/) — 选择实例兼容协议形态，分配无冲突端口，并分别核验原生连接与兼容入口的认证。
- [物理备份、加密恢复与归档迁移](/zh/docs/guides/backup-and-recovery/) — 执行物理备份、托管历史版本主密钥、恢复 DocumentDB 逻辑归档并遵守加密 WAL 边界。
- [编译扩展、执行 REPACK 与验证业务负载](/zh/docs/guides/extensions/) — 基于 Mimus `pg_config` 构建 C 与 Rust（`pgrx`）扩展，安全整理加密表，并验证客户端驱动行为。
- [冲突裁决与备库切换](/zh/docs/guides/failover-and-conflicts/) — 选定确定性冲突合并规则，监控 Spock 应用延迟，并演练物理备库接管。
{.cards}
