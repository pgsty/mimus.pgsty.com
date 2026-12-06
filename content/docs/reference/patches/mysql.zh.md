---
title: "300 / 301 · MySQL"
description: "OpenHalo 接入钩子如何让 pg_mysql 使用 PostgreSQL 后端。"
weight: 40
aliases: ["/docs/patches/mysql/", "/docs/kernel/protocol-hook/"]
---

300 引入 OpenHalo v19.0.0 中选定的服务端改动。协议钩子允许预加载模块注册监听器，由 PostgreSQL 后端处理客户端握手及命令循环。`pg_mysql` 提供 MySQL 协议与方言，原生监听器继续使用 PostgreSQL 协议。[OpenHalo](https://github.com/pgsty/openhalo)

301 适配协议注册、类型转换、排序规则、外键处理和默认配置。对于依赖 MySQL 的集群，内核会检查实际注册的回调。启动或恢复时应使用配套 `pg_mysql`。迁移应用要测试实际用到的驱动和列类型。业务还需 TDS 入口时，分别部署实例。

应用接入与兼容范围见 [MySQL 手册](/zh/docs/mysql/)。
