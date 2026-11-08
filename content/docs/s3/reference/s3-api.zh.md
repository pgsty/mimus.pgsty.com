---
title: "S3 接口"
description: "支持的 S3 操作、请求头与扩展。"
weight: 30
icon: fa-solid fa-cloud
---

> [!NOTE]
> 核心桶与对象 CRUD、版本控制、分段上传、SSE-S3/SSE-C 加密、Webhook 事件通知、IAM 用户与策略及服务账号属于 `pgsilo` 的 MVP 范围。基础 `AssumeRole` STS、桶生命周期过期与中止、对象锁定保留期与法务保留、桶硬配额、对象注解及只读 ZIP 解压属于**预览（Preview）**功能。

本页汇总 schema 14 PostgreSQL 后端支持的 S3 HTTP 操作、请求头与扩展边界。请求示例采用路径寻址（`/{bucket}/{key}`）。可运行的客户端与工作流示例见 [SDK 与 CLI 访问](/docs/s3/tutorial/sdk/)和[分段上传、对象锁与通知](/docs/s3/tutorial/workflows/)。

## 端点、签名与客户端 {#endpoints-and-clients}

- S3 与 STS 共用网关 API 端口（默认 `9000`），Web Console 默认使用 `9001`。切勿将 Console 端口配置为 SDK 的 S3 端点。
- 使用 AWS Signature Version 4 签名（对象与桶请求服务名为 `s3`，`AssumeRole` 服务名为 `sts`），并指定与网关一致的有效地区（region）。
- 路径寻址（path-style）开箱即用。虚拟主机寻址（virtual-hosted-style）还需配置 `MINIO_DOMAIN`、桶子域名 DNS 解析及覆盖对应域名的 TLS 证书。
- 支持在签名有效期与条件约束内使用预签名 GET/PUT URL 及 POST policy 表单上传。

| 客户端 | 主要用途 | 配置要点 |
| --- | --- | --- |
| `mcli` | 桶、对象、IAM 用户与策略、服务账号、配额及网关管理 | 管理员别名与业务凭据分离 |
| AWS CLI（`s3` / `s3api` / `sts`） | 指定版本操作、分段上传、对象标签、对象锁定与 `AssumeRole` | 显式传入 `--endpoint-url`、`--ca-bundle` 与 `--region` |
| `boto3` / AWS SDK for Go v2 | 业务应用接入与自动化测试 | 固定使用路径寻址；SDK 默认自动重试 HTTP 503 `SlowDown` |
| 自定义 SigV4 HTTP 客户端 | 调用标准 SDK 未建模的对象注解与 `x-minio-extract` ZIP 提取头 | 将完整查询参数与扩展请求头纳入签名 |
{.wide}

## 桶与对象操作 {#buckets-and-objects}

| 操作 | HTTP 形式 | 行为与限制 |
| --- | --- | --- |
| `ListBuckets` | `GET /` | 列举当前身份有权访问的桶 |
| `CreateBucket` / `HeadBucket` / `DeleteBucket` | `PUT` / `HEAD` / `DELETE /{bucket}` | 普通删桶要求桶为空；`LocationConstraint` 必须匹配有效地区 |
| `GetBucketLocation` | `GET /{bucket}?location` | 返回有效地区 |
| `ListObjects` / `ListObjectsV2` | `GET /{bucket}` / `GET /{bucket}?list-type=2` | 支持前缀、分隔符（delimiter）与分页游标 |
| `PutObject` / `GetObject` / `HeadObject` | `PUT` / `GET` / `HEAD /{bucket}/{key}` | 支持用户元数据、内容类型、条件请求、字节范围、校验和与 SSE |
| `CopyObject` | `PUT /{bucket}/{key}` + `x-amz-copy-source` | 跨键或跨桶原子复制；支持指定源版本 |
| `DeleteObject` / `DeleteObjects` | `DELETE /{bucket}/{key}` / `POST /{bucket}?delete` | 版本桶省略 `versionId` 时创建删除标记；批量删除单次最多 1000 个键 |
| `GetObjectAttributes` | `GET /{bucket}/{key}?attributes` | 返回 ETag、校验和、对象大小及分段上传元数据 |
| `SelectObjectContent` | `POST /{bucket}/{key}?select&select-type=2` | 对 CSV、JSON 与 Parquet 对象执行 S3 Select 查询 |
{.wide}

单对象默认大小上限为 **256 MiB**（`SILO_PG_MAX_OBJECT_SIZE`），首次初始化数据库时最高可设为 **1 GiB**。单次 PUT、`CopyObject` 及完成后的分段上传对象均受此上限约束。

调用 `DELETE /{bucket}` 时若携带非空 `x-minio-force-delete` 请求头（包括字面字符串 `false`），除 `s3:DeleteBucket` 外还要求 `s3:ForceDeleteBucket` 权限。启用对象锁定的桶即使为空也会以 HTTP 405 拒绝强制删桶。

## 版本、条件请求、范围读取与校验和 {#versions-conditions-ranges}

使用 `GET/PUT /{bucket}?versioning` 读取或设置桶版本状态（`Enabled` 或 `Suspended`），使用 `GET /{bucket}?versions`（`ListObjectVersions`）列举历史版本与删除标记。

| 能力 | 请求头或查询参数 | 使用说明 |
| --- | --- | --- |
| 条件读取 | `versionId`、`If-Match`、`If-None-Match`、`If-Modified-Since`、`If-Unmodified-Since` | 按 HTTP 方法返回 `304 Not Modified` 或 `412 Precondition Failed` |
| 写入 / 复制目标条件 | `If-Match`、`If-None-Match` | 在对象发布边界原子校验，避免先 HEAD 再写引发竞态 |
| 条件删除 | `If-Match`、可选 `versionId` | 校验目标 ETag 后再执行删除或写入删除标记 |
| 复制源条件 | `x-amz-copy-source-if-*` | 针对所选源版本校验条件 |
| 字节范围读取 | `Range: bytes=start-end` | 支持单个字节范围读取；不能与 `partNumber` 同时传入 |
| 按分片读取 | `partNumber=N` | 按分段上传元数据读取指定分片 |
{.wide}

支持的校验和算法包括 `CRC32`、`CRC32C`、`CRC64NVME`、`SHA1`、`SHA256`、`MD5`、`SHA512`、`XXHASH64`、`XXHASH3` 与 `XXHASH128`。注意分段上传对象和加密对象的 ETag 不等于明文 MD5。

## 分段上传 {#multipart-uploads}

| 阶段 | HTTP 形式 | S3 操作 |
| --- | --- | --- |
| 初始化 | `POST /{bucket}/{key}?uploads` | `CreateMultipartUpload` |
| 上传分片 | `PUT /{bucket}/{key}?partNumber=N&uploadId=ID` | `UploadPart` |
| 复制分片 | `PUT /{bucket}/{key}?partNumber=N&uploadId=ID` + `x-amz-copy-source` | `UploadPartCopy` |
| 列举已传分片 | `GET /{bucket}/{key}?uploadId=ID` | `ListParts` |
| 列举未完成上传 | `GET /{bucket}?uploads` | `ListMultipartUploads` |
| 完成合并 | `POST /{bucket}/{key}?uploadId=ID` | `CompleteMultipartUpload` |
| 中止上传 | `DELETE /{bucket}/{key}?uploadId=ID` | `AbortMultipartUpload` |
{.wide}

分片编号范围为 `1`–`10000`，除最后一片外每片至少 **5 MiB**。未完成分片会占用数据库物理空间，但在 `CompleteMultipartUpload` 原子发布前不计入桶逻辑配额。上传失败后应显式调用 `AbortMultipartUpload` 或配置生命周期自动清理规则。

## 子资源：标签、对象锁、加密、生命周期、CORS 与通知 {#subresources}

| 子资源 | 方法 | 范围与状态 |
| --- | --- | --- |
| 对象 `?tagging` | `GET` / `PUT` / `DELETE` | 每个对象版本最多 10 个键值标签（MVP） |
| 桶 `?tagging` | `GET` / `PUT` / `DELETE` | 桶级标签集合（MVP） |
| 桶 `?policy` | `GET` / `PUT` / `DELETE` | 持久化桶策略；在 `iam_and_pg` 模式下与数据库角色权限共同生效（MVP） |
| 桶 `?encryption` | `GET` / `PUT` / `DELETE` | 基于内置静态 KMS 的默认 `AES256` 加密；不支持外部 SSE-KMS（MVP） |
| 桶 `?cors` | `GET` / `PUT` / `DELETE`、`OPTIONS` | 桶级跨域规则；不免除 SigV4 签名或 IAM 权限校验（MVP） |
| 桶 `?notification` | `GET` / `PUT` | 将 S3 对象事件投递至已配置的 Webhook 目标（MVP） |
| 桶 `?object-lock` | `GET` / `PUT`（建桶时启用） | 版本桶上的默认 `GOVERNANCE` 或 `COMPLIANCE` 保留策略（预览） |
| 对象 `?retention`、`?legal-hold` | `GET` / `PUT` | 版本级保留期与法务保留；治理绕过需携带 `x-amz-bypass-governance-retention: true` 及 `s3:BypassGovernanceRetention` 权限（预览） |
| 桶 `?lifecycle` | `GET` / `PUT` / `DELETE` | 当前/非当前版本过期、孤立删除标记清理与未完成分段上传中止；不支持远端分层迁移（预览） |
{.wide}

### Webhook 事件通知 {#notifications}

1. 管理员在网关配置 `MINIO_NOTIFY_WEBHOOK_ENABLE_<ID>=on` 与 `MINIO_NOTIFY_WEBHOOK_ENDPOINT_<ID>=https://...`。
2. 桶管理员通过 `PutBucketNotificationConfiguration` 或 `mcli event add` 绑定目标 ARN（格式 `arn:minio:sqs:<region>:<ID>:webhook`）与事件类型。

S3 HTTP 写入及后台生命周期清理会在数据库事务提交后异步投递通知（至少一次投递，消费端需自行去重）。**通过 `silo_api` 直接执行的 SQL 写入不会发送 S3 桶事件通知。**

## IAM 服务账号与 STS {#iam-and-sts}

IAM 用户、用户组、策略、服务账号与 STS 状态持久化在 PostgreSQL 中，统一通过 `mcli admin user`、`mcli admin policy` 与 `mcli admin user svcacct` 管理。

- **服务账号（Service Account）**：隶属于父 IAM 用户，可附加最多 2048 字节的会话策略进一步收窄父账号权限；显式有效期须介于签发后 **15 分钟至 365 天**之间（也可不设过期时间）。
- **基础 `AssumeRole` STS（预览）**：使用普通 IAM 用户的 SigV4 凭据向根路径发送表单 `POST /`（`Action=AssumeRole&Version=2011-06-15`）。未设置服务端 `MINIO_STS_DURATION` 时，`DurationSeconds` 默认为 `3600`（1 小时），允许范围为 `900`–`31536000` 秒（15 分钟至 365 天）。
- 服务账号与 STS 临时凭据不能再次调用 `AssumeRole` 递归延长凭据链。
- 不支持用 PostgreSQL 数据库用户名和密码直接换取 STS 凭据；外部 OIDC/LDAP 身份源（`AssumeRoleWithWebIdentity`、`AssumeRoleWithLDAPIdentity`）不在 `pgsilo` 已验证范围内。

## 不支持的 S3 接口 {#unsupported}

PostgreSQL 后端未实现桶/站点复制、远端存储分层、`RestoreObject`、细粒度对象 ACL、S3 Inventory、静态网站托管、桶访问日志、Transfer Acceleration、RequestPayment、BitTorrent 及外部 KMS 的 SSE-KMS。完整矩阵见[兼容性](/docs/s3/compatibility/)。
