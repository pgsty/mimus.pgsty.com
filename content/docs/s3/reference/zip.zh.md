---
title: "ZIP 解压"
description: "用 x-minio-extract 解压 ZIP 归档，以及其限制。"
weight: 60
icon: fa-solid fa-file-zipper
---

> [!NOTE]
> 只读 ZIP 成员提取（`x-minio-extract: true`）在 MVP 版本中属于**预览（Preview）**扩展功能。

自 schema 13 引入并在 schema 14 中保留，PostgreSQL 后端支持将存储在桶内的 `.zip` 归档成员作为只读虚拟对象通过 S3 读取。网关不会将文件解压到本地磁盘，也不会在 PostgreSQL 中创建独立的对象行或持久化 ZIP 索引。

## 请求形式 {#request-forms}

在指向 `.zip` 内部路径的 `GET` 或 `HEAD` 请求中添加 `x-minio-extract: true` 请求头：

```http
GET /attachments/archive.zip/docs/readme.txt HTTP/1.1
Host: s3.example.net
x-minio-extract: true
Authorization: AWS4-HMAC-SHA256 ...
```

列举归档内成员时，发送携带 `x-minio-extract: true` 且 `prefix` 包含 `.zip/` 的 `ListObjectsV2` 请求（`list-type=2`）：

```http
GET /attachments?list-type=2&prefix=archive.zip%2F HTTP/1.1
Host: s3.example.net
x-minio-extract: true
Authorization: AWS4-HMAC-SHA256 ...
```

对象键中第一个 `.zip/` 边界用于确定父归档对象。例如在 `a.zip/b.zip/c.txt` 中，父归档为 `a.zip`，目标成员路径为 `b.zip/c.txt`；服务端不会递归展开嵌套的归档文件。未携带 `x-minio-extract: true` 时，请求按普通 S3 对象键处理。可运行的 SDK 示例见[对象注解与 ZIP 解压](/docs/s3/tutorial/annotations-zip/)。

## 权限与快照隔离 {#auth-and-snapshots}

- 读取成员需要父 `.zip` 对象的 `s3:GetObject` 权限（指定 `versionId` 时需要 `s3:GetObjectVersion`）；列举成员还需 `s3:ListBucket`。在 `iam_and_pg` 联合授权模式下，仅需桶 ACL 关系的 `SELECT` 权限。
- 中央目录解析、成员解压、父版本元数据及 SSE 解密均在**同一个固定 PostgreSQL 快照**中完成。并发的 S3/SQL 覆盖写入、版本删除或桶重建不会在中途篡改已选定的归档分段。
- 支持通过父对象标准解密路径读取 SSE-C 与静态 SSE-S3 加密的 `.zip` 归档；只读热备网关（`SILO_PG_READ_ONLY=on`）同样支持处理 ZIP 提取请求。

## 格式与资源限制 {#limits}

| 项目 | 限制 |
| --- | --- |
| 压缩算法 | `Store`（`0`）与 `Deflate`（`8`） |
| ZIP64 格式 | 在下列容量上限内受支持 |
| 中央目录（Central Directory）大小 | `<= 16 MiB` |
| 中央目录条目数 | `<= 10000` 条 |
| 单个成员解压后大小 | `<= 256 MiB` |
| 归档声明的总展开大小 | `<= 1 GiB` |
| 单次请求最长执行时间 | `<= 1 分钟`（受更短的外层超时约束） |
| 成员 `Range` 或 `partNumber` 读取 | 不支持（直接拒绝） |
| ZIP 密码加密或多卷分片归档 | 不支持（直接拒绝） |
{.wide}

服务端会拒绝含尾随或损坏记录、越界偏移、重复成员名、绝对路径、`..` 路径穿越或特殊文件类型的归档。

## GET 与 HEAD 的执行成本 {#get-vs-head-cost}

在流式返回 `GET` 响应正文前，网关会先完整解压校验目标成员的展开大小与 CRC-32，随后再从同一数据库快照流式解压输出。因此每次成员 `GET` 都会执行**两遍解压**。`HEAD` 请求仅读取中央目录并返回成员元数据（`Content-Length` 为解压后大小，`Content-Type` 按扩展名推导），不解压成员正文。

请求完成或取消前会持续占用数据库连接与快照。若业务需要高并发随机读取归档内文件，建议将成员拆分为普通 S3 对象独立存储。
