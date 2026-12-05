---
title: "版本与验证范围"
description: "截至 2026 年 12 月 2 日的主干合入、按平台实测与正式发行状态。"
weight: 20
aliases: ["/docs/intro/roadmap/"]
---

## 验证到了哪一步 {#verified}

| 范围 | 结果 |
| --- | --- |
| 源码 | 九层补丁已合入主干。当前 401 在四组件验证树上修订了用于生成 pgrx 绑定的头文件。[当前源码标识](/zh/docs/patches/base/#version) |
| Rocky Linux 10.3 x86-64，GCC 14.3.1 | 逐层累加补丁，九个阶段各自通过编译、安装、初始化和 SQL 读写检查。401 头文件修订前的四组件树通过 245 项核心回归。 |
| 修订前四组件树的双节点研究实验 | MySQL 与 TDS 经 Spock 在加密表上双向读写。另有订阅追赶、冲突裁决、明文和加密 WAL 的定点恢复验证。 |
| 当前 401 的扩展 SDK，Rocky Linux 10.3 x86-64 | 用目标头文件重建后，pgrx 0.20.1 的 PG19 测试通过 790 项，失败 0 项，上游默认忽略 3 项。 |
| Ubuntu arm64 | 较早候选版的六种配置通过核心回归，早于本次 Spock 整合。 |

## 如何选用 {#release}

截至 2026 年 12 月 2 日，主干源码可供评估，正式 x86-64 制品验收和发行打标签仍待完成。选用前应以自己的驱动、业务对象和备份链做演练。Citus 与 TimescaleDB 不在支持范围，即使关闭 `pg_tde` 也有内核兼容性限制。[备份与恢复](/zh/docs/tde/recovery/) · [Spock 接管边界](/zh/docs/spock/recovery/)
