---
title: 关于
description: 谁在做 Mimus，它的各个部分来自哪里，以及这个名字的含义。
type: docs
icon: fa-solid fa-circle-info
sidebar_root_for: self
sidebar_root_menu: false
menus:
  main:
    identifier: about
    weight: 30
cascade:
  type: docs
  footer_style: slim
---

Mimus 是 PGSTY 的项目。它把已经以独立项目形式存在的工作组合成一个 PostgreSQL 底座，并记录各部分如何拼在一起。
PGSTY 也维护 [Pigsty](https://pigsty.io/)，这些组件中的大多数目前都由这个 PostgreSQL 发行版打包。

## 来源项目 {#sources}

| 部分 | 项目 | 许可证 |
| --- | --- | --- |
| 协议钩子、MySQL | [pgsty/openhalo](https://github.com/pgsty/openhalo)（OpenHalo 18，openHalo 的分支） | PostgreSQL License（钩子）；GPL-3.0（`aux_mysql`） |
| SQL Server | [Babelfish for PostgreSQL](https://github.com/babelfish-for-postgresql) | Apache-2.0、PostgreSQL License |
| 透明加密 | [percona/pg_tde](https://github.com/percona/pg_tde) 与 Percona 的内核补丁 | MIT |
| MongoDB | [microsoft/documentdb](https://github.com/microsoft/documentdb)、[FerretDB](https://github.com/FerretDB/FerretDB) | MIT、Apache-2.0 |
| Redis | pgredis（`pgredis` 网关、`pg_redis` 扩展） | Apache-2.0 |
| etcd | pgetcd（`pgetcd` 网关、`pg_etcd` 扩展） | Apache-2.0 |
| S3 | pgsilo，[Silo](https://silo.pgsty.com/) 的 PostgreSQL 后端；[pgsty/pgs3](https://github.com/pgsty/pgs3) | AGPL-3.0-or-later；Apache-2.0 |

pgredis、pgetcd 与 pgsilo 尚无公开仓库。

## 名字 {#name}

*Mimus* 是嘲鸫属的学名。其中最有名的北美嘲鸫叫 *Mimus polyglottos*，意思是"多舌的模仿者"，
因为它能模仿许多种鸟的鸣声。Mimus 目前仍是工作名。
