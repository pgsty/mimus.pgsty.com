---
title: "注解"
description: "注解接口及其策略动作。"
weight: 50
icon: fa-solid fa-note-sticky
---

> [!NOTE]
> 对象注解协议在 MVP 版本中属于**预览（Preview）**扩展功能。四个 `s3:*ObjectAnnotation` 策略动作的解析依赖 `pgsilo` 分支所引用的未公开发布 `silo-pkg` 提交（`27697e8`）。

对象注解（Annotation）是附加在特定父对象版本上的命名 UTF-8 文本正文，常用于存放 OCR 识别文本、分类标签 JSON 或审核结果。该协议自 schema 13 引入并在 schema 14 中保留，独立于 S3 用户元数据（`x-amz-meta-*`）与对象标签。更新注解不会重写父对象正文，也不会生成新的父对象版本。

## HTTP 请求与权限 {#requests-and-permissions}

请求路径指向真实父对象键，并对完整路径、查询参数及请求头执行标准 AWS SigV4 签名：

| 操作 | HTTP 请求 | 所需 IAM 动作 | 联合授权额外桶权限（`iam_and_pg`） |
| --- | --- | --- | --- |
| 写入或替换 | `PUT /{bucket}/{key}?annotation=&annotationName=labels.json` | `s3:PutObjectAnnotation` | `INSERT` |
| 读取正文 | `GET /{bucket}/{key}?annotation=&annotationName=labels.json` | `s3:GetObjectAnnotation` | `SELECT` |
| 列举名称 | `GET /{bucket}/{key}?annotation=` | `s3:ListObjectAnnotations` | `SELECT` |
| 删除注解 | `DELETE /{bucket}/{key}?annotation=&annotationName=labels.json` | `s3:DeleteObjectAnnotation` | `DELETE` |
{.wide}

- 普通 `s3:GetObject` 与 `s3:PutObject` 权限**不包含**注解操作权限。IAM 策略中的资源 ARN 仍写为父对象路径（`arn:aws:s3:::bucket/key` 或前缀）。
- 查询参数 `annotation` 必须恰好出现一次且值为空。`PUT` 与 `DELETE` 必须提供非空 `annotationName`。`GET` 不带 `annotationName` 时列举父版本上的全部注解，带 `annotationName` 时读取对应注解正文。注解不支持 `HEAD` 请求。
- `PUT` 成功返回 HTTP `200`，`DELETE` 成功返回 HTTP `204`，`GET` 正文返回 `Content-Type: text/plain; charset=utf-8`，响应头中的 `ETag` 与 `Last-Modified` 描述注解自身，`x-amz-version-id` 标识父对象版本。

## 大小与命名限制 {#bounds}

| 项目 | 上限 |
| --- | --- |
| 每个父对象版本的注解数量 | `1000` |
| 单份明文正文大小 | `1` 字节 – `1 MiB` |
| 注解名称（`annotationName`） | `1` – `512` 个 UTF-8 字节（禁止含非法 XML 控制字符） |
| 正文编码 | 合法 UTF-8 |
{.wide}

服务端将 `annotationName` 视为扁平标识符而非文件路径。注解正文字节计入桶的逻辑硬配额。

列举请求（`GET /{bucket}/{key}?annotation=`）单次返回完整集合（最多 1000 项），不使用普通 S3 分页参数：

```xml
<ListObjectAnnotationsOutput>
  <Annotation>
    <AnnotationName>labels.json</AnnotationName>
    <Size>18</Size>
    <ETag>"ANNOTATION_ETAG"</ETag>
    <LastModified>2026-10-08T00:00:00Z</LastModified>
  </Annotation>
</ListObjectAnnotationsOutput>
```

## 父版本选择与条件更新 {#parent-selection}

传入 `versionId` 可指定特定历史父版本；省略时默认操作当前可见父对象（排除删除标记）。

`PUT` 与 `DELETE` 支持携带 `x-amz-object-if-match: "<PARENT_ETAG>"` 原子校验父对象 ETag（`iam_and_pg` 模式下还需桶 `SELECT` 权限）。注意该请求头比对的是**父对象正文**的 ETag，而非旧注解的 ETag。

```http
PUT /attachments/invoices/1001.txt?annotation=&annotationName=labels.json HTTP/1.1
Host: s3.example.net
x-amz-object-if-match: "PARENT_OBJECT_ETAG"
Content-Type: text/plain; charset=utf-8
Authorization: AWS4-HMAC-SHA256 ...

{"reviewed":true}
```

可运行的 Python 签名请求示例见[对象注解与 ZIP 解压](/docs/s3/tutorial/annotations-zip/)。

## 生命周期、复制与加密 {#lifecycle-copy-encryption}

- **独立可变性**：注解本身没有版本历史。更新注解不会改变父对象正文、ETag、修改时间、标签、对象锁定保留期或法务保留状态。父对象的对象锁定**不能**使注解变为不可篡改记录。
- **解除关联与后台清理**：覆盖未版本化对象会丢弃旧注解集合；删除特定父版本仅解除该版本关联的注解。解除关联会立即释放桶逻辑配额，随后由连接主库的可写网关在后台分批删除物理数据行。
- **复制指令**：S3 `CopyObject` 支持 `x-amz-annotation-directive: COPY`（默认）或 `EXCLUDE`。复制非空注解集合需额外具备源桶 `s3:GetObjectAnnotation` 与目标桶 `s3:PutObjectAnnotation` 权限。SQL `silo_api.copy_object` 默认原子复制明文注解，不提供 `EXCLUDE` 参数。
- **加密继承**：注解自动继承父对象版本的 SSE-C 或静态 SSE-S3 加密保护，`PUT` 与 `GET` 均需提供匹配的密钥。公有 SQL 接口不提供注解读写函数，且拒绝复制含加密注解的对象。

## 常见错误码 {#errors}

| 错误码或状态 | 含义 |
| --- | --- |
| `InvalidArgument`（HTTP 400） | 查询参数格式非法、名称/正文不是合法 UTF-8 或包含不支持的请求头 |
| `TooManyAnnotations`（HTTP 400） | 父版本上的注解数量已达 1000 上限 |
| `NoSuchAnnotation`（HTTP 404） | 所选父版本上不存在指定的 `annotationName` |
| `AccessDenied`（HTTP 403） | 缺少 `s3:*ObjectAnnotation` 权限、父对象策略拒绝或原生数据库权限不足 |
| `PreconditionFailed`（HTTP 412） | `x-amz-object-if-match` 与父版本当前 ETag 不匹配 |
{.wide}
