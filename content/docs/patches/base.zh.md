---
title: "底座 · PostgreSQL 19.0"
description: "核对社区底座、Mimus 修订号与 000 记录的数据目录要求。"
weight: 10
aliases: ["/docs/kernel/pg19/"]
---

## 识别版本 {#version}

19.0.1 表示社区 PostgreSQL **19.0**（`REL_19_0`，`5c839a2a08b9`）加 **Mimus 第 1 次修订**。冻结九层基线的主干合入提交为 `d590878c5b66`，源码树为 `e94b1957f077`。早期手册示例使用主干提交 `5c4c7d41e0d4`，树为 `98c4dca860f0`。这个构建的部分工具（例如 `pg_dump --version`）输出 PostgreSQL 19.0。请把构建修订和扩展版本一并记入备份清单。[PostgreSQL 19 手册](https://www.postgresql.org/docs/19/)

## 000 提供的公共基础 {#requirements}

000 提供共用机制，在首次使用能力时登记要求，启动时读取并检查。后续四组补丁分别补上各自的能力检查。运行中的实例可用 `SHOW mimus_required_features` 读取要求。尚未使用这些能力的集群初始为空。即使应用已断开，安装过扩展的集群在恢复时仍可能依赖相应功能。应保留登记信息，为恢复环境配齐软件。

原生 PostgreSQL 连接无需启用扩展。继续阅读[使用 psql 连接](/zh/docs/intro/auth/)或[平台验证范围](/zh/docs/intro/status/)。

## 配套扩展源码 {#components}

19.0.1 工作区的 `patch/current/series.json` 记录九层基线的内核和扩展树。标准安装前缀为 `/usr/mimus-19`，各扩展均用该安装的 `bin/pg_config` 和头文件构建。SQL 扩展版本号不足以识别本地适配。

下表列出冻结基线。构建当前源码时，`patch/current/increments/series.json` 指定各组件的后续步骤和结果树。[按两份清单构建 pg_mysql](/zh/docs/mysql/quickstart/#build) · [候选构建的增量说明](/zh/docs/patches/mssql/#tde-increments)

| 组件 | 构建输入 | 结果 Git 树 |
| --- | --- | --- |
| [pg_tde](/zh/docs/tde/) | `5424c937188c` 加序列目录的 `extensions/pg_tde-spock.diff` | `815a286d0cab` |
| [Spock](/zh/docs/spock/) | v5.0.15，`e710faa6fe21` | `8da352a31c41` |
| [pg_mysql](/zh/docs/mysql/quickstart/) | `8ec69332d1bd` 加 `extensions/pg_mysql-local.diff` | `020ab9cac5f3` |
| [Babelfish 扩展](/zh/docs/mssql/install/) | `99c35f5ebb80` | `7ae1f519a130` |

准备好表中所列的 pg_tde 扩展源码后，在扩展目录执行 `meson setup build -Dpg_config=/usr/mimus-19/bin/pg_config` 和 `meson install -C build`。构建 Spock 时，将配套内核的 bin 目录放在 PATH 首位，依次执行 `make PG_CONFIG=/usr/mimus-19/bin/pg_config` 和 `make PG_CONFIG=/usr/mimus-19/bin/pg_config install`。安装步骤需要目标前缀的写权限。
