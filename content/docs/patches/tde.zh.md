---
title: "100 / 101 · Percona TDE"
description: "关系存储与 WAL 接口、启动保护及配套备份客户端。"
weight: 20
aliases: ["/docs/kernel/storage-patches/"]
---

## Percona 的存储改动 {#storage}

100 从 Percona 的 PostgreSQL 19 内核选取改动，包括 TOAST 修正。可扩展的存储管理器、重写时的关系文件标识、异步 I/O 回调和 WAL 段读写接口，让 `pg_tde` 可以在页面落盘与读回时做加解密。`tde_heap`、密钥管理和 WAL 加密方法由扩展实现。[Percona PostgreSQL](https://github.com/percona/postgres)

## 整合与兼容性 {#add-only}

101 适配回调注册，并在带标记目录开始重放前检查 TDE 存储、WAL 和恢复方法。配套备份客户端会判断源库是否需要专用的 WAL 处理，旧普通客户端可能绕过这一检查。配套 `pg_tde_waldump` 还可在加密 WAL 中识别 Spock 子事务提交时间记录。即使业务只用普通堆表，构建其他扩展时也要考虑这些接口改动。

选择加密对象和备份工具，请读 [PG TDE 手册](/zh/docs/tde/)。

## 密表的索引 DDL {#index-ddl}

在 Babelfish 与 TDE 的四项候选构建中，`002-pg-tde-index-encryption.patch` 修改 **pg_tde 扩展**的 DDL 事件处理。B-tree 索引的 `pg_am` 名称是 `btree`。扩展按索引文件的实际加密状态处理 `ALTER INDEX`，也覆盖 Babelfish 在 TDS 建索引时用于保存原名的内部 ALTER。

验收覆盖强制加密开启与关闭两种配置。密文索引修改 `fillfactor`、移表空间、`REINDEX` 后仍是密文，强制策略仍拒绝明文索引的参数修改。已有索引沿用各自原来的存储状态，旧构建迁移过的索引应按 OID 核验。[核验索引与 TOAST](/zh/docs/mssql/encrypted-tables/#verify) · [候选构建清单](/zh/docs/patches/mssql/#tde-increments)
