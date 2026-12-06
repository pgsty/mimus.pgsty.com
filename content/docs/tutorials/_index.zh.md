---
title: 快速上手教程
linkTitle: 快速上手
description: 从源码构建 Mimus 19.0.1，一步步跑通跨协议共享表、透明数据加密与双主逻辑复制实验。
weight: 10
icon: fa-solid fa-graduation-cap
cascade:
  theme_color: '#1b6f63'
  theme_color_dark: '#63c7b8'
---

首次试用 Mimus 时请从本栏目开始。每篇教程都围绕一个可独立复现的动手实验展开，并用标准客户端核验结果。

1. [编译并启动首个 Mimus 实例](/zh/docs/tutorials/build-and-run/) — 从公开源码构建基于 PostgreSQL 19.0 的内核与 `pg_mysql`，初始化数据目录并检查 `mimus_required_features`。
2. [用 MySQL 写入，用 PostgreSQL 读取](/zh/docs/tutorials/shared-table/) — 在 TCP `3306` 端口通过 `mysql` 客户端建表写入，再在 TCP `5432` 端口通过 `psql` 查询同一批数据行。
3. [用 PG TDE 加密第一张表](/zh/docs/tutorials/encrypt-first-table/) — 注册本地密钥提供者，创建 `USING tde_heap` 加密表，并验证存储状态与启动门禁。
4. [用 pgEdge 搭建双主可写节点](/zh/docs/tutorials/active-active-nodes/) — 启动两个可写实例并建立 Spock 5.0.15 双向订阅，验证并发数值增量的 `delta_apply` 自动合并。
{.steps}
