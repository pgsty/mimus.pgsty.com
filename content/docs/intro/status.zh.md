---
title: "版本与验证范围"
description: "截至 2026 年 12 月 5 日的 Debian 13 amd64 产品验收、上游回归结果与正式发行状态。"
weight: 20
aliases: ["/docs/intro/roadmap/"]
---

## 验证到了哪一步 {#verified}

`19.0.1-r4` 候选版已通过 **Debian 13 amd64** 产品验收，受测镜像的 OCI 索引摘要为 `sha256:db9e09fa1c9294f406a53964a6b57c2543f5277743b54b15f509a5448447deae`。[冻结源码标识](/zh/docs/patches/base/#version)

| 范围 | 结果 |
| --- | --- |
| Debian 13 amd64 候选镜像 | 产品必跑项 31/31，12 个支持组合的预加载与安装顺序 97/97，Spock 专项 7/7。签发预检通过，豁免为零。 |
| 内核与备份 | 普通堆表、强制 `tde_heap` 两组核心回归各过 245/245。候选构建和断言构建共 12 份物理备份，逐份通过独立恢复与离线验页。 |
| 原生内核 | Debian 13 amd64、Ubuntu 26.04 amd64 和 arm64 均通过 `check-world`，裸数据目录交接通过 36/36。Ubuntu 的验证范围是冻结内核。 |

四项上游回归返回非零退出码。逐项复核后，失败与已有基线一致。

| 上游套件 | 退出码 | 结果 |
| --- | ---: | --- |
| Percona 全局 TDE `installcheck-world` | 2 | SQL 与隔离测试通过 622 项。TAP 通过 31 组，失败 7 组，2 组无测试。失败项包括普通工具的输出预期，以及在加密源上被拒绝的操作。 |
| pg_tde 普通 Meson | 4 | 39 通过、4 失败、3 跳过。两项缺 Perl 依赖，一项 Unicode 对齐不同，一项期望加密集群能物理升级。 |
| pg_tde 真实密钥服务 Meson | 1 | 43 通过、1 失败、2 跳过。剩余一项期望物理升级，Mimus 会拒绝该操作。 |
| Spock SQL | 2 | 通过 32/34。`matview` 和 `autoddl` 的 `DROP CASCADE` 通知顺序不同。独立 TAP 通过 30 组、663 条断言，跳过 1 组 PG17 专用测试。 |

早期在 Rocky Linux 10.3 x86-64、GCC 14.3.1 上逐层构建并验证了九层补丁。修订 pgrx 头文件前的四组件树通过 245 项核心回归。修订后，pgrx 0.20.1 的 PG19 测试通过 790 项，上游默认跳过 3 项。此前的双节点研究实验还验证了 MySQL 与 TDS 在加密表上的双向写入、订阅追赶、冲突裁决，以及明文和加密 WAL 的定点恢复。更早的 Ubuntu arm64 候选版在整合 Spock 前通过了六种配置的核心回归。

## 如何选用 {#release}

截至 2026 年 12 月 5 日，Debian 13 amd64 候选版可以进入签发。源码分支尚未上传，正式 Git 标签和镜像也待发布。选用前应以自己的驱动、业务对象和备份链做演练。Citus 与 TimescaleDB 不在支持范围，即使关闭 `pg_tde` 也有内核兼容性限制。加密 WAL 仍有两项不支持的路径（RISK-36），即级联物理复制，以及备库重启后从 WAL 段首重新接收。[备份与恢复](/zh/docs/tde/recovery/) · [Spock 接管边界](/zh/docs/spock/recovery/)
