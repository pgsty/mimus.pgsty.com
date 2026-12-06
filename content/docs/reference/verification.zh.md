---
title: "19.0.1-r4 验证与测试矩阵"
linkTitle: "验证与测试矩阵"
description: "截至 2026 年 12 月 6 日的 Debian 13 amd64 产品验收、上游回归结果与正式发行状态。"
weight: 30
aliases: ["/docs/intro/status/", "/docs/intro/roadmap/"]
---

## 验证到了哪一步 {#verified}

`19.0.1-r4` 候选版于 2026 年 12 月 5 日通过 **Debian 13 amd64** 产品验收。[受测镜像摘要](#image) · [冻结源码标识](/zh/docs/reference/patches/base/#version)

| 范围 | 结果 |
| --- | --- |
| Debian 13 amd64 候选镜像 | 产品必跑项 31/31，12 个支持组合的预加载与安装顺序 97/97，Spock 专项 7/7。签发预检通过，豁免为零。 |
| 内核与备份 | 普通堆表、强制 `tde_heap` 两组核心回归各过 245/245。候选构建和断言构建共 12 份物理备份，逐份通过独立恢复与离线验页。 |
| 原生内核 | Debian 13 amd64、Ubuntu 26.04 amd64 和 arm64 均通过 `check-world`，裸数据目录交接通过 36/36。Ubuntu 的验证范围是冻结内核。 |

## 哪些配置跑过组合测试 {#profiles}

12 个配置来自三种客户端入口与四种加密、复制配置的组合。每个配置都检验了不同的预加载和 SQL 扩展安装顺序。所有配置均可通过原生 PostgreSQL 连接。

| 客户端入口 | 受测的加密与复制配置 | 通过的顺序 |
| --- | --- | ---: |
| 仅 PostgreSQL | 均关闭、仅 PG TDE、仅 Spock、两者同时启用 | 7/7 |
| PostgreSQL + MySQL | 均关闭、仅 PG TDE、仅 Spock、两者同时启用 | 45/45 |
| PostgreSQL + TDS（MSSQL） | 均关闭、仅 PG TDE、仅 Spock、两者同时启用 | 45/45 |

单节点 MongoDB 网关另有独立的逻辑恢复验收。[DocumentDB 恢复范围](/zh/docs/concepts/architecture/#documentdb)

## 上游回归结果 {#upstream}

四项上游回归返回非零退出码。逐项复核后，失败与已有基线一致。

| 上游套件 | 退出码 | 结果 |
| --- | ---: | --- |
| Percona 全局 TDE `installcheck-world` | 2 | SQL 与隔离测试通过 622 项。TAP 通过 31 组，失败 7 组，2 组无测试。失败项包括普通工具的输出预期，以及在加密源上被拒绝的操作。 |
| pg_tde 普通 Meson | 4 | 39 通过、4 失败、3 跳过。两项缺 Perl 依赖，一项 Unicode 对齐不同，一项期望加密集群能物理升级。 |
| pg_tde 真实密钥服务 Meson | 1 | 43 通过、1 失败、2 跳过。剩余一项期望物理升级，Mimus 会拒绝该操作。 |
| Spock SQL | 2 | 通过 32/34。`matview` 和 `autoddl` 的 `DROP CASCADE` 通知顺序不同。独立 TAP 通过 30 组、663 条断言，跳过 1 组 PG17 专用测试。 |

## 早期构建记录 {#earlier}

早期在 Rocky Linux 10.3 x86-64、GCC 14.3.1 上逐层构建并验证了九层补丁。修订 pgrx 头文件前的四组件树通过 245 项核心回归。修订后，pgrx 0.20.1 的 PG19 测试通过 790 项，上游默认跳过 3 项。此前的双节点研究实验还验证了 MySQL 与 TDS 在加密表上的双向写入、订阅追赶、冲突裁决，以及明文和加密 WAL 的定点恢复。更早的 Ubuntu arm64 候选版在整合 Spock 前通过了六种配置的核心回归。

## 受测镜像摘要 {#image}

下列摘要标识验收实际使用的 Debian 13 镜像。核对发布镜像时，应解析其 `linux/amd64` 平台清单，读取 `config.digest` 与受测平台配置摘要比较。

| OCI 对象 | 受测 SHA-256 摘要 |
| --- | --- |
| 镜像索引 | `sha256:db9e09fa1c9294f406a53964a6b57c2543f5277743b54b15f509a5448447deae` |
| 平台清单 | `sha256:0c7c251ae65d5ca3e298d11de32085358e6b7e5c0c2418161af5b7bd6667db61` |
| 平台配置 | `sha256:11ddd23673aaeaa39dc80f11988c0e4ed3c2493bbb6625a0cf5d64a8e727c79f` |

## 如何选用 {#release}

截至 2026 年 12 月 6 日，内核与 `pg_mysql` 的受测提交均已进入公开仓库，可从源码构建。正式 Git 标签和已验镜像仍待签发。[19.0.1 交付状态](/zh/release/19.0.1/#availability) · [源码编译教程](/zh/docs/tutorials/build-and-run/#build)

即使关闭 `pg_tde`，Citus 与 TimescaleDB 也不在支持范围内。启用 WAL 加密时，r4 不支持级联物理复制，也不支持备库重启后从 WAL 段首重新接收。请用部署所需的密钥、软件和备份链演练恢复。[备份与恢复](/zh/docs/tde/recovery/) · [pgEdge 接管边界](/zh/docs/spock/recovery/)
