---
title: 编译扩展、执行 REPACK 与验证业务负载
linkTitle: 扩展与负载验证
description: 使用 Mimus 的 pg_config 构建 C 与 Rust pgrx 扩展，通过 PostgreSQL 19 原生 REPACK 安全整理加密表，并验证应用 SQL 负载。
weight: 30
aliases: ["/docs/intro/scope/", "/docs/kernel/abi/", "/docs/kernel/extensions/"]
---

## 选择扩展二进制 {#abi}

构建原生 C 扩展与 Rust（`pgrx 0.20.1`）扩展时，请始终指定目标 `/usr/mimus-19` 安装目录的 `pg_config` 与服务端头文件：

```sh
export PATH="/usr/mimus-19/bin:$PATH"
make PG_CONFIG=/usr/mimus-19/bin/pg_config
sudo make PG_CONFIG=/usr/mimus-19/bin/pg_config install
```

相同的 PostgreSQL 19 大版本号仅代表 SQL 基线一致，不等于所有第三方预编译二进制包都可直接混用——统一内核中集成了 Babelfish 的解析与执行钩子以及存储、复制接口。Mimus `19.0.1-r4` 已修复并验证与 `pgrx 0.20.1` 的头文件绑定兼容性（通过 790 项 PG 19 测试）。依赖 **Citus** 或 **TimescaleDB** 的业务请部署独立的社区 PostgreSQL 集群。

## 验证业务负载 {#application}

迁移真实应用前，建议在目标协议与存储组合上完成端到端预检：

1. 验证业务驱动的建连握手、TLS 协商、口令认证与参数绑定。
2. 同时通过所选兼容协议（`MySQL`、`MSSQL` 或 `MongoDB`）与原生 `psql` 测试代表性 DDL、并发读写、自增或生成键、空值语义、排序规则与异常返回。
3. 执行一次完整备份并恢复到第二台独立实例，对恢复后的数据重跑业务冒烟用例。受测组合矩阵见 [19.0.1-r4 验证矩阵](/zh/docs/reference/verification/)。

## 存储与第三方扩展 {#storage}

Mimus 不整合 **OrioleDB**；即使未启用 `pg_tde`，**Citus** 与 **TimescaleDB** 也不在支持范围内。

在 PostgreSQL 19 上重整表存储时，请统一使用内置的原生 **`REPACK`** 命令，**切勿对加密表运行外部 `pg_repack` 扩展**。实测外部 `pg_repack 1.5.3` 会将 `tde_heap` 加密表静默重写为普通明文堆表，而上层查询不会报错。完成任何表重写操作后，都应通过 `pg_tde_is_encrypted()` 复核主表、索引及 TOAST 表的加密状态，详见 [PG TDE 加密覆盖范围](/zh/docs/tde/tables/#coverage)。
