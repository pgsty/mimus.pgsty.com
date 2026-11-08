---
title: "设计"
description: "为什么 MySQL 兼容做成了扩展，它如何运行在其他内核上，以及 OpenHalo 18 与 1.0 的区别。"
weight: 100
icon: fa-solid fa-compass-drafting
---

OpenHalo 18 用“12 个文件的通用协议钩子 + `aux_mysql` 扩展”取代了 openHalo 1.0 在 PostgreSQL 14 上修改约 320 个内核文件的分叉做法。

- [从 openHalo 1.0 到 18](/docs/mysql/design/from-openhalo-1/)
  openHalo 1.0 在 PostgreSQL 14 内核中改了什么、为什么放弃直接变基到 PostgreSQL 18，以及 `aux_mysql` 如何把方言与语义移出内核。
- [在其他内核上](/docs/mysql/design/other-kernels/)
  协议钩子与 `aux_mysql` 在 IvorySQL 5.6、OrioleDB、Percona Server for PostgreSQL 18.4.2 与 Babelfish 6.2 内核上的验证结果，以及 `ENGINE=` 与 `ENCRYPTION='Y'` 到表访问方法的映射。
- [协议钩子](/docs/kernel/protocol-hook/)
  位于内核栏目的 12 文件协议钩子补丁（`+357/−18` 行）设计说明。
{.cards}
