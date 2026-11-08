---
title: "参考"
description: "配置、SQL 接口、S3 接口、授权、注解、ZIP 与存储。"
weight: 50
icon: fa-solid fa-book-bookmark
---

本节汇总 `pgsilo` PostgreSQL 后端（schema 14）的配置变量、SQL 函数、HTTP 接口、授权规则与存储语义。部署步骤见[安装部署](/docs/s3/operations/install/)，各组件职责见[架构设计](/docs/s3/architecture/)。

## 参考目录 {#pages}

| 页面 | 说明 |
| --- | --- |
| [配置](/docs/s3/reference/configuration/) | `SILO_PG_*` 环境变量、连接池预算、并发请求排队、TLS、地区选择与持久化参数 |
| [SQL 接口](/docs/s3/reference/sql-api/) | 全部 11 个 `silo_api` 公有函数的签名、返回列、事务规则与 `SQLSTATE` 错误码（预览） |
| [S3 接口](/docs/s3/reference/s3-api/) | 桶与对象操作、分段上传、条件请求、事件通知、服务账号与 STS |
| [授权](/docs/s3/reference/authorization/) | 数据库所有者、SQL 应用角色与 S3 IAM 的职责边界，以及 `iam_and_pg` 联合授权（预览） |
| [注解](/docs/s3/reference/annotations/) | 对象版本上的命名 UTF-8 文本附件、自定义 IAM 动作、父对象条件校验与复制指令（预览） |
| [ZIP 解压](/docs/s3/reference/zip/) | 通过 `x-minio-extract: true` 只读访问归档成员、快照隔离与资源上限（预览） |
| [存储布局](/docs/s3/reference/storage/) | 分段存储、版本生命周期、对象锁定、SSE 加密、桶硬配额与 PostgreSQL 空间回收 |
| [兼容性](/docs/s3/compatibility/) | 支持的 S3 操作、MVP 与预览分级、硬限制及不适用的 MinIO/EC 特性 |
{.wide}
