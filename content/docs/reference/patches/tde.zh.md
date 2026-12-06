---
title: "100 / 101 · Percona TDE"
description: "关系存储与 WAL 接口、启动保护及配套备份客户端。"
weight: 20
aliases: ["/docs/patches/tde/", "/docs/kernel/storage-patches/"]
---

## Percona 的存储改动 {#storage}

100 从 Percona 的 PostgreSQL 19 内核选取改动，包括 TOAST 修正。可扩展的存储管理器、重写时的关系文件标识、异步 I/O 回调和 WAL 段读写接口，让 `pg_tde` 可以在页面落盘与读回时做加解密。`tde_heap`、密钥管理和 WAL 加密方法由扩展实现。[Percona PostgreSQL](https://github.com/percona/postgres)

## 整合与兼容性 {#add-only}

101 适配回调注册，并在带标记目录开始重放前检查 TDE 存储、WAL 和恢复方法。配套备份客户端会判断源库是否需要专用的 WAL 处理，旧普通客户端可能绕过这一检查。配套 `pg_tde_waldump` 还可在加密 WAL 中识别 Spock 子事务提交时间记录。即使业务只用普通堆表，构建其他扩展时也要考虑这些接口改动。

选择加密对象和备份工具，请读 [PG TDE 手册](/zh/docs/tde/)。

## 密表的索引 DDL {#index-ddl}

r4 通过 `ext-pg-tde-002-index-encryption.patch` 修改 pg_tde 扩展的 DDL 事件处理。B-tree 索引的 `pg_am` 名称是 `btree`。扩展按索引文件的实际加密状态处理 `ALTER INDEX`，也覆盖 Babelfish 创建 TDS 索引时保存原名的内部操作。

验收覆盖强制加密开启与关闭两种配置。密文索引修改 `fillfactor`、移表空间、`REINDEX` 后仍是密文，强制策略仍拒绝明文索引的参数修改。已有索引沿用各自原来的存储状态，旧构建迁移过的索引应按 OID 核验。[核验索引与 TOAST](/zh/docs/mssql/encrypted-tables/#verify) · [候选构建清单](/zh/docs/reference/patches/mssql/#tde-increments)

## WAL 与在线备份 {#wal-backup}

内核 100 和 pg_tde 扩展补丁 `009` 包含 WAL 密钥切换修正。内核 101 提供备份验页回调，扩展补丁 `010` 在页面副本上解密并检查校验和，同时修复临时密钥清理。恢复仍需保留历史密钥及其映射。[恢复备份并核验](/zh/docs/tde/recovery/)
