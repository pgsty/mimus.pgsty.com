---
title: 实例隔离、启动门禁与不支持范围
linkTitle: 部署边界与排除项
description: 说明为什么单实例只启用一种兼容协议、mimus_required_features 如何保护数据目录，以及明确排除的内核分支与扩展。
weight: 20
---

## 单实例单一兼容协议原则 {#isolation}

尽管编译到第 `401` 层的 Mimus 二进制同时包含 OpenHalo（`MySQL`）与 Babelfish（`MSSQL`）内核钩子，但每个实际运行的 `PGDATA` 实例除原生 PostgreSQL（`5432`）外**最多只启用一种**兼容协议。

- `shared_preload_libraries`、后台工作进程、语法解析钩子与自定义 GUC 作用域覆盖整个实例。
- 按实例隔离兼容入口能够确保解析分发、目录查找、连接配额与故障切换流程确定可控。需要注意，该规则属于产品支持边界，服务端启动时不做强制互斥拦截。

## 数据目录特性门禁 {#feature-lock}

普通的社区 PostgreSQL 19.0 数据目录可以直接由 Mimus 接管启动；未启用可选特性的目录（`mimus_required_features = ''`）也可交回原生 PostgreSQL 19.0 运行（`19.0.1-r4` 已通过 36/36 项裸目录交接检查）。

一旦集群首次启用透明加密（`tde`）、MySQL 目录对象、Babelfish 目录或 Spock 冲突元数据，第 `000` 层公共基础就会将该特性依赖持久化记录在数据目录中。此后重启或重放 WAL 时，Mimus 会在打开表文件前先行校验所需预加载库与内核钩子是否就位，避免运行期才暴露密文不可读或元数据错配风险。

## 明确排除的分支与扩展 {#out-of-scope}

为守住不丢数据、不崩溃的可靠性红线，以下项目明确不在 Mimus 支持范围内：

| 项目 | 排除原因 | 替代方案 |
| --- | --- | --- |
| **Citus** | Percona `pg_tde` 所需的内核存储改动与 Citus 不兼容，且与是否启用 `pg_tde` 无关；DocumentDB 依赖 Citus 的分布式模块同样排除 | 在独立的原生 PostgreSQL 集群上运行 Citus |
| **TimescaleDB** | 与 `pg_tde` 内核存储路径存在冲突，无论是否开启加密均不支持 | 在独立的原生 PostgreSQL 集群上运行 TimescaleDB |
| **OrioleDB** | 修改了表与索引访问方法的底层函数签名 | 使用独立的 OrioleDB 发行构建 |
| **IvorySQL / Oracle 协议** | Oracle TNS 线缆协议无开源实现，且 IvorySQL 修改了核心系统目录 | 通过 `orafce` 扩展使用常用 Oracle 函数与包 |
| **外部 `pg_repack`** | 会将 `tde_heap` 加密表静默重写为明文普通堆表 | 使用 PostgreSQL 19 内置的原生 **`REPACK`** 命令 |
