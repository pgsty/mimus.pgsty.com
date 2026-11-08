---
title: "存储布局"
description: "表、分段、版本，以及空间如何回收。"
weight: 70
icon: fa-solid fa-hard-drive
---

> [!NOTE]
> 对象版本控制、分段上传与 SSE-S3/SSE-C 加密属于 `pgsilo` 核心 MVP 范围；对象锁定保留期与法务保留、桶生命周期规则、桶硬配额及对象注解在 MVP 版本中属于**预览（Preview）**功能。

`pgsilo` 将所有桶元数据、对象版本、字节分段、未完成分片、对象注解与 IAM 状态持久化在 PostgreSQL（schema 14）中。容量规划时需明确区分**对象可见性**、**逻辑配额扣减**与 **PostgreSQL 物理空间回收**三者之间的边界。

## 分段存储与分段上传发布 {#segments-and-multipart}

对象正文按固定大小的 `bytea` 分段存储在 `silo.object_segments` 表中。默认分段大小（`SILO_PG_SEGMENT_SIZE`）为 **8 MiB**，首次初始化数据库时可在 **1 MiB 至 64 MiB** 之间配置。常规 S3 流式读取与 `Range` 请求只按需读取目标分段，无需在网关内存中缓存完整对象。

单对象默认大小上限（`SILO_PG_MAX_OBJECT_SIZE`）为 **256 MiB**，初始化时可在 **1 MiB 至 1 GiB** 之间配置。完成合并后的分段上传对象同样受该上限约束。

未完成的分段上传分片会占用 PostgreSQL 物理表空间，但在 `CompleteMultipartUpload` 原子校验分片顺序、校验和、配额与对象锁定规则并发布完整版本之前，不计入桶的已提交逻辑配额。请通过 `AbortMultipartUpload` 或生命周期 `AbortIncompleteMultipartUpload` 规则及时清理中断的上传任务。

## 版本与删除标记 {#versions-and-delete-markers}

| 桶版本状态或操作 | 存储行为 |
| --- | --- |
| 未开启版本时的 `PUT` 覆盖 | 替换当前未版本化正文，并解除其旧注解集合的关联 |
| 开启版本后的 `PUT` 覆盖 | 发布新的 `version_id` 并保留历史版本 |
| 开启版本后不带 `versionId` 的 `DELETE` | 写入一条删除标记作为最新版本；历史版本正文仍保留并计入配额 |
| 指定 `versionId` 的 `DELETE` | 永久删除该历史版本（受对象锁定保留期或法务保留保护时除外） |
| 挂起版本控制（`Suspended`） | 新写入采用 `null` 版本覆盖语义，此前已保留的历史版本继续保留 |
| 当前最新版本为删除标记 | 不带 `versionId` 的普通 `GET` / `HEAD` 返回 `404 NoSuchKey` |
{.wide}

每个已发布版本同时具有外部 `version_id`（UUID）和内部 `object_id`（`bigint`）。独立的 S3 HTTP 请求之间不共享数据库快照；而通过 `silo_api` 执行的 SQL 事务可以在同一快照内读取业务表行与对象正文。

## 对象锁定与保留策略（预览） {#object-lock}

共用数据库写入路径对 S3 HTTP 请求和 `silo_api` SQL 调用统一强制执行治理保留（`GOVERNANCE`）、合规保留（`COMPLIANCE`）与法务保留（`legal hold`）。对象锁定要求在创建桶时开启版本控制。

- 绕过 `GOVERNANCE` 保留期要求通过 S3 发送携带 `x-amz-bypass-governance-retention: true` 请求头的请求，并具备 `s3:BypassGovernanceRetention` 权限（`iam_and_pg` 模式下还需桶 ACL 关系的 `UPDATE` 权限）。
- `COMPLIANCE` 合规保留期与开启状态的 `legal hold` 无法通过任何 S3 或 SQL 请求绕过。
- `silo_api` SQL 函数在 `put_object` / `copy_object` 时自动继承桶默认保留期，在 `delete_object` 时严格检查锁定状态，但不提供治理绕过参数。
- 对象锁定用于约束非特权 S3 与 SQL 调用方，无法阻止 PostgreSQL 超级用户或可信数据库所有者（`silo_owner`）直接修改底层数据库表。

## 服务端加密 {#encryption}

| 路径 | 行为与限制 |
| --- | --- |
| `SSE-C` | 客户端在每次读写、复制或分片上传请求中通过 HTTPS 提供客户密钥 |
| `SSE-S3`（`AES256`） | 使用网关配置的内置静态 KMS 密钥（`MINIO_KMS_SECRET_KEY` / `MINIO_KMS_SECRET_KEY_FILE`），支持显式请求与桶默认加密 |
| `SSE-KMS`（外部 KMS） | PostgreSQL 后端未实现 |
| 公有 SQL 接口（`silo_api`） | 拒绝读取加密正文，并拒绝向默认加密桶写入明文（返回 `SQLSTATE 0A000`） |
| 对象注解与 ZIP 解压 | 继承父对象版本的 SSE-C 或静态 SSE-S3 加密保护 |
{.wide}

SSE 仅加密对象分段正文与注解正文，不加密桶名、对象键或 PostgreSQL 目录元数据。请务必将静态 `MINIO_KMS_SECRET_KEY` 与数据库备份分开妥善保存——仅恢复 PostgreSQL 表而丢失静态 KMS 密钥将导致 SSE-S3 对象无法解密。

## 桶硬配额（预览） {#hard-bucket-quotas}

桶硬配额在 PostgreSQL 内部（`silo.bucket_quota`）跨网关原子扣减与校验，不依赖网关本地异步估算。计费逻辑字节（`billableBytes`）等于桶内所有保留版本的已提交对象正文字节加上关联的注解正文字节。

| 操作变化 | 对逻辑配额的影响 |
| --- | --- |
| 版本桶内覆盖同名键 | 新版本与保留的旧版本均计入配额 |
| 版本桶内不带 `versionId` 删除 | 新增零字节删除标记；历史版本正文仍占用配额 |
| 指定 `versionId` 删除版本 | 立即释放该版本正文及关联注解的逻辑配额 |
| 替换或删除对象注解 | 立即原子更新新旧字节差额 |
| `CompleteMultipartUpload` | 在发布事务提交时校验完整对象与剩余配额 |
{.wide}

例如，若版本桶保留了 4 个 256 MiB 的历史版本，即使 `ListObjectsV2` 当前仅显示 1 个可见键，也会占满 1 GiB 的桶逻辑配额。未完成的分段上传、PostgreSQL 索引、WAL 日志与旧 MVCC 行版本等物理开销不受逻辑配额限制。

使用 `mcli` 设置与查看配额：

```bash
mcli quota set pg/attachments --size 1GiB
mcli quota info pg/attachments
```

## 生命周期、后台清理与 `VACUUM` {#lifecycle-and-vacuum}

- **生命周期工作器（预览）**：多个可写网关通过数据库租约（`silo.TryLifecycleLock`）协调执行当前/历史版本过期删除、孤立删除标记清理与未完成分段上传中止；不支持远端存储分层迁移。
- **孤立注解回收**：解除注解关联（未版本化覆盖、删除版本或强制删桶）会立即释放逻辑配额，并将待回收的物理注解记录写入清理队列，由连接主库的可写网关分批删除。即使业务仅通过 SQL 调用 `silo_api`，也应至少保持一个连接主库的可写 `silo server` 网关运行，以维持后台回收与原生授权心跳。
- **PostgreSQL 物理空间回收**：删除对象或清空注解回收队列仅使旧元组对 `autovacuum` 变为可复用，不会立即缩小操作系统上的数据文件体积。长事务会阻塞 `VACUUM` 回收旧版本。运维中应分别监控桶逻辑用量、注解清理积压、死元组比例、数据库物理大小与集群 WAL 占用。

## 强制删桶限制 {#force-delete}

普通 `DeleteBucket`（`DELETE /{bucket}`）要求桶完全为空。携带 `x-minio-force-delete: true`（任何非空请求头值，包括字符串 `"false"`，均会触发强制删桶权限校验）要求调用方同时拥有 `s3:DeleteBucket` 与 `s3:ForceDeleteBucket`（`iam_and_pg` 模式下还需桶 `DELETE` 与 `UPDATE` 权限），并在单个事务内清除全部版本、删除标记、未完成上传及关联注解。启用对象锁定的桶即使为空也会以 HTTP 405 拒绝强制删桶。SQL `silo_api.drop_bucket` 不支持强制删桶。
