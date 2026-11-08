---
title: "教程"
description: "SQL 访问、SDK、版本控制、加密、注解与多步骤 S3 工作流。"
weight: 20
icon: fa-solid fa-graduation-cap
---

请先完成[快速上手](/docs/s3/quickstart/)，并保留其中创建的 `silo` 数据库、`attachments` 桶、`app-s3` 用户以及受信任的网关 CA 证书。

| 教程 | 内容 |
| --- | --- |
| [用 SQL 操作对象](/docs/s3/tutorial/sql/) | 在同一事务中提交或回滚业务行与对象；授予 `silo_api` 与 `silo_bucket` 权限；分页列举与分段读取（预览） |
| [使用 S3 SDK](/docs/s3/tutorial/sdk/) | 使用 AWS CLI、`boto3`、预签名 URL 与桶 CORS 连接网关 |
| [版本控制](/docs/s3/tutorial/versioning/) | 开启版本控制，读取历史版本，配置生命周期规则与桶硬配额 |
| [加密](/docs/s3/tutorial/encryption/) | 配置静态密钥 SSE-S3，使用客户端持有的 SSE-C 密钥，了解密钥恢复与 SQL 边界 |
| [注解与 ZIP](/docs/s3/tutorial/annotations-zip/) | 通过 SigV4 请求为对象版本附加 UTF-8 注解，直接读取或列举 ZIP 归档成员（预览） |
| [分片上传、对象锁定与 STS](/docs/s3/tutorial/workflows/) | 分片上传与失败清理、设置保留期与法律保留、发送桶通知或 SQL outbox 事件、使用服务账号与 STS 临时凭据 |

根凭据仅用于管理操作。日常 S3 应用请使用受限的 IAM 策略，并将 PostgreSQL 登录角色与 S3 访问密钥分开管理。
