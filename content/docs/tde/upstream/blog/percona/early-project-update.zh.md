---
title: 回看 pg_tde 的早期探索
description: 这篇早期进展文章邀请用户测试实验阶段的 pg_tde，并介绍如何确认表是否加密。它适合作为项目历史阅读：当前版本的访问方法和 SQL 接口已与当时的原型不同。
type: docs
translation_notice: false
date: '2024-01-30'
author: PGSTY
tags:
- Percona
- history
upstream_link: https://github.com/percona/pg_tde/tree/5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a
upstream_source: percona-20261121
---

> 本页沿用 Percona pg_tde 2.3.0 手册。Mimus 的配套构建、备份工具和跨大版本迁移见 [Mimus PG TDE](/zh/docs/tde/)。

原作者：**David Stokes** · 原文发布：**2024-01-30** · 来源：[Percona 博客](https://www.percona.com/blog/pg_tde-update-perconas-project-to-add-transparent-data-encryption-to-postgresql/)。本站导读：PGSTY。

这篇早期进展文章邀请用户测试实验阶段的 pg_tde，并介绍如何确认表是否加密。它适合作为项目历史阅读：当前版本的访问方法和 SQL 接口已与当时的原型不同。

[阅读 Percona 完整原文](https://www.percona.com/blog/pg_tde-update-perconas-project-to-add-transparent-data-encryption-to-postgresql/)。

> [!NOTE] 历史文章
> 本文反映发布当时的状态。当前操作请查阅[对应文档](/zh/docs/tde/upstream/test/)及[支持的版本](/zh/docs/tde/upstream/index/supported-versions/)。

[PG.CENTER 双语底本](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/percona/blog/percona/early-project-update.zh.md) · [上游原文](https://github.com/percona/pg_tde/tree/5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a)
