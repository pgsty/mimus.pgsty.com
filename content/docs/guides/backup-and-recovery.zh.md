---
title: 物理备份、加密恢复与归档迁移
linkTitle: 备份与恢复
description: 安全备份 Mimus 集群，在密钥轮换后保留历史密钥，恢复单节点 DocumentDB 逻辑归档，并遵守加密 WAL 的物理复制边界。
weight: 20
---

## 执行物理备份与离线验页 {#physical-backup}

使用与目标实例配套的 `/usr/mimus-19/bin/pg_basebackup` 执行物理基础备份，涵盖启用了 `pg_tde`、`spock`、`pg_mysql` 或 `Babelfish` 的集群：

```sh
/usr/mimus-19/bin/pg_basebackup -D /var/backups/mimus-base -Fp -Xs -P -R
```

启用加密后，磁盘上的数据页保存为密文。未适配 `pg_tde` 的外部工具无法直接解析加密页内容；请统一使用包含 `100` / `101` 存储层补丁的 Mimus 配套工具链，并在投产前将备份独立恢复到另一台主机完成核验。

## 随备份与 WAL 妥善托管历史密钥 {#key-custody}

轮换主密钥只会重新封装内部关系密钥，而存量基础备份与历史归档 WAL 在定点恢复（PITR）期间仍依赖旧版本主密钥：

- 只要保留期内的任一物理备份或 WAL 归档仍引用旧版主密钥，切勿从 Vault、KMIP 或密钥文件中删除历史密钥版本。
- 建议将内核修订号、扩展构建版本与 `SHOW mimus_required_features` 的输出一并记入备份台账。完整流程见 [PG TDE 备份、恢复与迁移](/zh/docs/tde/recovery/)。

## 单节点 DocumentDB 的逻辑恢复 {#documentdb-restore}

将单节点 DocumentDB 实例的 `pg_dump` 逻辑归档恢复到新实例时，可按以下两种经过 `19.0.1-r4` 验收的方式处理 `pg_cron` 定时任务：

1. **重建默认调度任务**：执行 `pg_restore -N cron` 排除归档中的 `cron` 模式，保留目标库新装扩展生成的默认任务。
2. **保留归档任务与历史**：先在全新目标库暂停任务调度，在同一事务内安装 DocumentDB 并取消其新注册的四条默认任务，随后恢复完整归档并重新开启调度。

## 遵守加密 WAL 的物理复制边界 {#wal-limits}

在 `19.0.1-r4` 上开启全局 WAL 加密（`pg_tde.wal_encrypt = on`）时，需严格遵守以下运维边界：

- **不支持级联物理复制**（即备库再向下游备库转发流复制）。
- **备库重启重传限制**：`19.0.1-r4` 不支持物理备库重启后从加密 WAL 段首重新拉取流；若需频繁重启备库，请使用基于 TLS 传输的明文 WAL 或通过新基础备份重建备库。
- **MSSQL 临时对象边界**：在 Babelfish 实例上，T-SQL `#temp` 临时表、`@table` 表变量与查询溢出临时文件使用普通 `heap` 存储，可能以明文落盘，详见[临时表、表变量与明文落盘](/zh/docs/mssql/temporary-storage/)。
