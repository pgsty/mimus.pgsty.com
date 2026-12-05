---
title: "备份、恢复与迁移"
description: "按 WAL 历史选择流备工具，在独立环境验证恢复，并规划跨大版本迁移。"
weight: 30
---

## 选择物理备份路径 {#backup}

使用与源端修订配套的工具。用 `PGHOST`、`PGPORT`、`PGUSER` 指定有复制权限的连接，在受保护的介质上为 `BACKUP` 选一个新路径。源库应启用数据页校验和，备份时保留默认在线验页，备份期间暂停密钥轮换。以下示例假设使用默认表空间布局。启用加密 WAL 时，r4 不支持级联物理复制，也不支持备库重启后从 WAL 段首重新接收（RISK-36）。

**仅加密关系，WAL 始终为明文。** 如果没有服务器 WAL 密钥历史，可用配套的普通客户端做目录格式流备：

```sh
pg_basebackup -D "$BACKUP" -Fp -X stream
```

**WAL 已加密，或源端提示改用 TDE 客户端。** 曾配置过 WAL 密钥时，单看当前开关不足以选择工具。本机示例要求能够读取源端 `PGDATA`；若在另一主机备份，先安全复制源端的 `pg_tde` 元数据，并准备提供者文件、凭据及历史密钥，使备份端能够打开服务器密钥。示例的文件提供者使用绝对路径，要让备份和恢复账号在该位置读到密钥环；采用相对路径的提供者要保留相对目标目录的位置。使用目录格式并流式获取 WAL：

```sh
mkdir -m 700 "$BACKUP"
cp -Rp "$PGDATA/pg_tde" "$BACKUP/pg_tde"
pg_tde_basebackup -D "$BACKUP" -E -Fp -X stream
```

## 在独立环境读回 {#restore}

启动恢复副本前，先核对备份清单，用配套工具和密钥读完清单要求的全部 WAL 区间。单独保存预期加密对象与映射清单。缺少预期映射的备份应拒收，即使在线验页和清单校验均已通过。

1. 在隔离主机上复制完整备份，工作副本的属主设为数据库服务账号，保留原始备份。准备同大版本 Mimus 服务端、配套预加载库和原提供者材料。使用文件密钥环时，另行恢复保管的副本。若用了外部表空间，还须恢复对应文件和映射。
2. 为恢复实例配置独立端口、套接字目录，与在线复制节点及共享归档目的地隔离。用 `pg_ctl -D "$RESTORE" -l "$RESTORE_LOG" -w start` 启动工作副本。做 PITR 时，须在首次启动前准备连续 WAL 归档、恢复命令、目标及 `recovery.signal`。
3. 明确连接恢复端的数据库。对[示例表](/zh/docs/tde/tables/)执行下面的检查，预期读回提交行 `1,100`，表和索引均为加密，能力要求含 `tde`。实际备份还应与备份时的基准比较外置大字段、行数和业务约束。

```sql
SELECT id, balance FROM public.ledger ORDER BY id;
SELECT pg_tde_is_encrypted('public.ledger'::regclass),
       pg_tde_is_encrypted('public.ledger_pkey'::regclass);
SHOW mimus_required_features;
```

按保存的清单核对主表、索引和 TOAST 的物理加密状态。正常关闭恢复副本，再运行 `pg_tde_checksums --check -D "$RESTORE"`，要求退出码为 0，`Bad checksums` 为 0。

安装 `pg_tde` 即可能产生恢复依赖，早于第一张用户加密表。旧备份重放时可能跨过启用点。要在重放前配齐恢复端，保留原有标记和密钥元数据。历史密钥丢失后，即使关系文件完整，相应备份也无法读取。

## 跨大版本迁移 {#upgrade}

采用逻辑导出，在新集群恢复。先准备角色、目标扩展和目标自己的密钥，再加载加密对象。审查转储中的扩展条目、表访问方法与属主。使用目标大版本的 `pg_dump -Fc` 和 `pg_restore --exit-on-error`，随后核对约束、序列、行数据和目标加密状态。逻辑备份按明文保护，核对完成前保留源库。19.0.1 不提供带 TDE 标记集群的物理 `pg_upgrade` 路径。[Percona 备份说明](/zh/docs/tde/upstream/how-to/backup-wal-enabled/)
