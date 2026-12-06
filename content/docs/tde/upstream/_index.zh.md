---
upstream_link: https://github.com/percona/pg_tde/tree/5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a
title: Percona pg_tde 2.3.0 上游手册
linkTitle: Percona pg_tde 2.3.0
description: 从加密原理到安装、运维和参考的完整 pg_tde 文档。
type: docs
sidebar_root_for: self
sidebar_root_link_self: true
translation_notice: false
upstream_source: percona-20261121
weight: 40
cascade:
  type: docs
  theme_color: '#115e4b'
  theme_color_dark: '#5cd6b8'
  upstream_source: percona-20261121
icon: fa-solid fa-shield-halved
---

> [!NOTE] Percona pg_tde 2.3.0 上游参考手册
> Mimus 的配套构建、备份工具和跨大版本迁移见 [Mimus PG TDE](/zh/docs/tde/)。

pg_tde 文档按照生产 PostgreSQL 部署的实际路径组织：先理解加密模型，再安装扩展、配置密钥托管、验证加密表，最后处理 WAL、备份、恢复与升级。

当前版本为 [pg_tde 2.3.0](/zh/docs/tde/upstream/release-notes/release-notes-v2.3.0/)，新增 PostgreSQL 19 支持，并可识别和查看 pg_tde 的 WAL 记录。

- [概览](/zh/docs/tde/upstream/index/) — 了解 TDE、pg_tde、支持的部署方式与限制。
- [开始使用](/zh/docs/tde/upstream/install/) — 安装软件包并创建扩展。
- [密钥管理](/zh/docs/tde/upstream/global-key-provider-configuration/) — 配置 KMS 提供商与主密钥。
- [技术参考](/zh/docs/tde/upstream/advanced-topics/) — 架构、函数、GUC 参数与流复制。
- [运维操作](/zh/docs/tde/upstream/how-to/) — 备份、恢复、加密强制、多租户与升级。
- [发布说明](/zh/docs/tde/upstream/release-notes/) — 跟踪兼容性与变更历史。

{.cards}

[PG.CENTER 双语底本](https://github.com/pgsty/doc.pg.center/blob/4410c32dc9186a22859008303f474b72a779f583/content/percona/_index.zh.md) · [上游原文](https://github.com/percona/pg_tde/tree/5dd7a9e4e3599d88546f5de67ff0f4ef3fe51a9a)
