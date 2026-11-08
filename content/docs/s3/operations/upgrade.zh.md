---
title: "升级"
description: "schema 迁移与网关升级。"
weight: 40
icon: fa-solid fa-arrow-up-right-dots
---

跨 schema 版本升级 `pgsilo` 需要安排停写维护窗口。由于数据库 schema 迁移不会自动终止已在运行的旧网关进程，**严禁在同一 PostgreSQL 数据库上混跑不同 schema 版本的网关二进制**。

## 协调升级步骤 {#upgrade-sequence}

1. **记录当前版本并执行物理备份**：记录当前 `silo` 二进制校验值与 `schema_version`，完成可恢复的物理备份（见[备份与恢复](/docs/s3/operations/backup/)），并确认静态 SSE-S3 KMS 密钥已妥善备份。
2. **停止所有网关与 SQL 写入**：摘除客户端流量，停止全部可写网关与只读网关，关闭 systemd 或编排器的自动重启，并暂停直接调用 `silo_api` 的 SQL 写入任务。通过 `pg_stat_activity` 确认旧网关数据库会话已全部退出。
3. **在所有网关节点安装新版本二进制**并校验 SHA-256 摘要。
4. **由单个可写网关执行 schema 迁移**：仅启动**一台**连接 PostgreSQL 主库的可写网关，由其在启动事务中以 `silo_owner` 身份完成迁移。切勿使用只读网关执行迁移。
5. **核对 schema 14 与健康探针**：确认首台网关通过 `/minio/health/cluster/read` 与 `/minio/health/cluster` 检查，并在数据库中核对 `silo.meta` 台账。
6. **启动其余网关**：启动其余可写网关；等待各物理备库重放完迁移 WAL 后，再启动对应的只读热备网关。
7. **升级后验收**：恢复业务流量前，逐一验证明文与加密读取、历史版本、分段上传合并、对象注解、ZIP 解压、IAM 允许与拒绝策略，以及维护租约接管状态（`minio_pg_lifecycle_leader`）。

使用 `silo_owner` 或数据库管理员执行以下只读查询核对迁移台账：

```sql
SELECT key, value
FROM silo.meta
WHERE key = 'schema_version' OR key LIKE 'migration:%'
ORDER BY key;
```

当前版本的 `schema_version` 应为 `14`，且 `migration:0001` 至 `migration:0014` 的哈希值必须与目标 `silo` 二进制内嵌的迁移哈希完全一致。切勿向业务角色开放 `silo.meta` 权限，也不要手工修改迁移记录。

## 历次 schema 版本变更摘要 {#schema-history}

| Schema 版本 | 核心变更 | 兼容性边界 |
| --- | --- | --- |
| Schema 12 | 新增扩展校验和元数据兼容性检查（`CRC64NVME`、`SHA512`、`XXHASH*`） | Schema 12 提交后，Schema 11 二进制无法识别新校验和标志位并拒绝连接 |
| Schema 13 | 新增对象注解存储、事务级配额计数、`copy_object` 注解复制与异步孤立正文回收 | Schema 13 提交后，Schema 12 二进制拒绝连接 |
| Schema 14 | 为持久化控制面 revision 增加随机 UUID `revision_token`，用于在主备切换后识别控制面分叉并强制刷新缓存 | Schema 14 提交后，Schema 13 二进制拒绝连接 |
{.wide}

若从旧版本升级，还需按[配置：地区选择](/docs/s3/reference/configuration/#region-selection)检查各网关环境文件中是否残留了未预期的 `MINIO_REGION_NAME` 旧变量覆盖。

## 失败与回滚规则 {#rollback}

一旦 schema 迁移事务在 PostgreSQL 中提交，旧版本网关二进制将拒绝连接该数据库。若升级中断或需要回退到旧版本：

- 先在 PostgreSQL 中查询 `silo.meta` 确认迁移事务是否实际已提交（客户端连接断开不代表事务已回滚）。
- 严禁通过手动调低 `schema_version`、篡改 `migration:*` 哈希或删除新增列来强行启动旧二进制。
- 如需回退到旧 schema 版本，必须使用升级前的完整物理备份、WAL 归档及配套外部密钥执行物理恢复。
