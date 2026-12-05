---
title: 什么是透明数据加密
linkTitle: 什么是 TDE
description: 了解透明数据加密如何保护静态数据，以及 pg_tde 的优势与限制。
type: docs
translation_notice: en
upstream_link: https://github.com/percona/pg_tde/blob/5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a/documentation/docs/index/about-tde.md
upstream_name: percona/pg_tde documentation
upstream_copyright: 版权所有 © 2024–2025 Percona LLC 及其关联方
upstream_license: LicenseRef-pg-tde
upstream_notice: /docs/tde/upstream/site/attribution/
upstream_ref: 5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a
upstream_modified: true
weight: 130
upstream_source: percona-20261121
---

> 本页沿用 Percona pg_tde 2.3.0 手册。Mimus 的配套构建、备份工具和跨大版本迁移见 [Mimus PG TDE](/zh/docs/tde/)。

透明数据加密（TDE）保护静态数据：即使底层存储遭到入侵，没有正确的解密密钥，数据仍然无法读取。这对处理敏感、受监管或高价值信息的环境尤为关键。

加密过程在后台透明运行，对数据库操作的影响很小。

通过以下链接了解 `pg_tde` 如何保护 PostgreSQL 部署：

[了解 pg_tde 的优势](/zh/docs/tde/upstream/index/how-tde-helps/)
[了解 pg_tde 的限制](/zh/docs/tde/upstream/index/tde-limitations/)
[查看完整功能列表](/zh/docs/tde/upstream/features/)
[开始安装](/zh/docs/tde/upstream/install/)

[PG.CENTER 双语底本](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/percona/index/about-tde.zh.md) · [上游原文](https://github.com/percona/pg_tde/blob/5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a/documentation/docs/index/about-tde.md)
