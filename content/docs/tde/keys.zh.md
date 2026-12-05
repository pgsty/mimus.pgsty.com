---
title: "密钥与 WAL 加密"
description: "区分数据库主密钥与服务器密钥，为恢复保留历史版本。"
weight: 20
---

## 密钥存在哪里 {#providers}

关系密钥经包裹后保存在数据目录中，由提供者持有的数据库主密钥负责解包。提供者可按数据库或全局配置。[本地示例](/zh/docs/tde/tables/)的密钥环位于数据目录之外。实际部署可选 Vault 或 KMIP 等受支持的 KMS，逐一验证所有恢复主机的连通性与身份认证。记录提供者标识、密钥名称及版本，独立保存凭据、证书及文件密钥环，使其在数据库主机丢失后仍可恢复。[Percona 密钥管理](/zh/docs/tde/upstream/global-key-provider-configuration/)

## 加密 WAL 流 {#wal}

WAL 加密覆盖全部数据库，也包括普通堆表产生的 WAL。启用前先在备份端与备库落实恢复条件。在前页的测试集群上，沿用同一个密钥目录，配置独立的服务器主密钥：

```sql
SELECT pg_tde_add_global_key_provider_file(
    'wal_provider', '/var/lib/mimus-keys/wal.per');
SELECT pg_tde_create_key_using_global_key_provider('server_key', 'wal_provider');
SELECT pg_tde_set_server_key_using_global_key_provider('server_key', 'wal_provider');
SELECT pg_tde_verify_server_key();
SELECT key_name, provider_name FROM pg_tde_server_key_info();
ALTER SYSTEM SET pg_tde.wal_encrypt = on;
```

重启后运行 `SHOW pg_tde.wal_encrypt`，预期为 `on`。旧 WAL 和备份仍需要原先的密钥与读取条件。关闭开关后，恢复链中仍可能存在历史加密段。连续归档应按 Percona 对相应归档系统的说明配置 `pg_tde_archive_decrypt` 与 `pg_tde_restore_encrypt`，并为解密后的归档单独提供保护。

## 轮换 {#rotation}

将轮换安排在所有备份作业之外。保留从最早保留的备份到目标恢复点需要的每一代数据库主密钥和服务器密钥。轮换后重新取得全备，并在另一主机恢复。即使名称相同，新生成的密钥也无法解开用丢失密钥包裹的数据。[备份与恢复](/zh/docs/tde/recovery/)
