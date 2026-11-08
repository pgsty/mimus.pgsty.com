---
title: "备份与恢复"
description: "用 PostgreSQL 工具备份并恢复对象与 IAM。"
weight: 30
icon: fa-solid fa-box-archive
---

由于 `pgsilo` 网关完全无状态，备份 PostgreSQL 集群即可一次性备份所有对象正文、历史版本、分段上传分片、对象注解、桶策略与 IAM 账号。完整的灾难恢复依赖三部分：**PostgreSQL 集群物理备份**、**连续归档的 WAL 日志流**以及**独立保存的外部密钥与配置**（尤其是静态 SSE-S3 KMS 密钥）。

## 保留完整恢复集 {#recovery-set}

PostgreSQL 数据库在事务一致性下统一保存以下状态：

- 对象字节分段、版本元数据与删除标记
- 未完成的分段上传状态与已上传分片
- 对象注解元数据、注解正文及孤立正文清理队列
- 桶配置、硬配额、对象锁定策略、S3 IAM 用户/策略/服务账号及 PostgreSQL 原生角色绑定（`silo.native_auth_principals`）
- schema 迁移台账（`silo.meta`）与控制面 revision token

物理备份会自动包含数据库角色 OID 与表 OID，但以下外部材料必须独立备份：

- 与数据库 `schema_version`（`14`）匹配的 `silo` 二进制版本及校验值记录
- 网关环境配置（`/etc/default/silo`）、S3 根凭据（`MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD`），以及加密现存对象使用过的全部静态 SSE-S3 密钥（`MINIO_KMS_SECRET_KEY` / `MINIO_KMS_SECRET_KEY_FILE`）及其密钥 ID
- PostgreSQL 与 S3 的 TLS 证书、私钥、CA 证书链及 Webhook 通知目标凭据

> [!CAUTION]
> 切勿将 PostgreSQL 备份仓库或静态 KMS 密钥的唯一副本存放在依赖该数据库运行的同一个 `pgsilo` S3 服务中。一旦丢失对应的静态 SSE-S3 密钥或客户端 SSE-C 密钥，即使恢复了 PostgreSQL 数据行也无法解密对象明文。

## 使用 pgBackRest 执行物理备份 {#pgbackrest}

在 PostgreSQL 集群上配置好独立的 `pgBackRest` 备份仓库、WAL 持续归档与保留策略后，在数据库节点上执行检查与全量物理备份：

```bash
sudo -u postgres pgbackrest --stanza=YOUR_STANZA check
sudo -u postgres pgbackrest --stanza=YOUR_STANZA --type=full backup
sudo -u postgres pgbackrest --stanza=YOUR_STANZA info
```

检查 `pgbackrest info` 输出的备份时间戳、状态及可恢复的 WAL 连续范围。

## 演练物理恢复与时间点恢复（PITR） {#rehearse-restore}

1. **确定恢复目标**（时间戳、LSN 或事务 ID），并准备隔离的 PostgreSQL 恢复环境，避免与原生产环境冲突。
2. **恢复数据库并重放 WAL**：使用 `pgBackRest` 将集群恢复至目标状态，并准备与恢复后 `schema_version`（`14`）兼容的 `silo` 二进制版本。
3. **安装匹配的外部配置与密钥**：恢复 `/etc/default/silo`、静态 `MINIO_KMS_SECRET_KEY` 及 TLS 证书，仅启动隶属于恢复环境的网关进程。
4. **全面校验数据与权限**：
   - 核对明文对象与 SSE-S3 加密对象的 SHA-256 哈希、版本列表与删除标记。
   - 验证分段上传合并、对象注解读取与 ZIP 成员提取。
   - 分别测试 S3 IAM 用户与 `silo_api` SQL 角色的允许和拒绝请求，核对桶硬配额与对象锁定保留期。
   - 复核恢复时间点*之后*发生过的用户禁用或撤权操作——时间点恢复会将 IAM 快照一并回滚至当时的历史授权状态。
5. **检查健康状态与维护租约**：开放业务流量前，确认 `/minio/health/cluster/read`、`/minio/health/cluster` 与 `minio_pg_lifecycle_leader` 均正常。

同一 SQL 事务中提交的业务表行与 `silo_api` 对象操作会原子恢复到同一时间点。注意恢复数据库无法撤回回滚点之前已向外部发送的 Webhook 事件通知，消费端需具备去重能力。

## 为什么 `pg_dump` 逻辑导出不能直接用于跨集群迁移 {#logical-dump-limits}

`pg_dump` 虽可导出 SQL 表结构与数据，但 `pgsilo` 在 `silo.bucket_acl` 和 `silo.native_auth_principals` 表中持久化了 PostgreSQL 内部的**角色 OID** 与**表关系 OID**（`regclass` / `oid`）。将逻辑备份恢复到新集群或重建角色后，OID 会发生变化，导致原生授权与 SQL 桶权限查找失效。

当前 `pgsilo` 版本未提供跨集群自动重映射 OID 的工具。生产环境的完整灾难恢复必须使用物理集群备份与恢复（`pgBackRest` / `pg_basebackup` + WAL 重放），切勿手动修改 `silo.*` 私有表中的 OID 列。
