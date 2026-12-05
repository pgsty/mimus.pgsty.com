---
title: "扩展与应用兼容性"
description: "如何选择扩展二进制，并验证业务实际使用的 SQL 与数据类型。"
weight: 30
aliases: ["/docs/kernel/abi/","/docs/kernel/extensions/"]
---

## 选择扩展二进制 {#abi}

用目标 Mimus 安装目录的 `pg_config` 和头文件构建原生扩展。PostgreSQL 大版本标明 SQL 底座，第三方模块还需单独核对二进制兼容性。完整内核包含 Babelfish 的解析与执行改动，以及存储和复制接口。依赖 Citus 或 TimescaleDB 的业务应选用另一个支持该扩展的 PostgreSQL 实例。

## 验证业务负载 {#application}

测试驱动建连、参数绑定、代表性 DDL、读写，以及在另一实例中恢复数据。分别通过所选兼容协议与原生 PG 检查空值、类型和排序规则、生成的主键及错误处理。四组件联测使用了整数列共享表，可以据此设计驱动验收的起点。[已验证范围](/zh/docs/intro/status/)

## 存储与第三方扩展 {#storage}

Mimus 不整合 OrioleDB。即使关闭 TDE，也不支持 Citus 或 TimescaleDB。整理表使用 PostgreSQL 19 原生的 `REPACK`。实测外部 `pg_repack` 1.5.3 曾把加密存储重写为普通堆，查询仍能读回原数据。重写后应检查主表、索引和 TOAST 的加密状态。[PG TDE](/zh/docs/tde/tables/#coverage)
