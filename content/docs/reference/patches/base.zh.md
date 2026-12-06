---
title: "底座 · PostgreSQL 19.0"
description: "核对社区底座、Mimus 修订号与 000 记录的数据目录要求。"
weight: 10
aliases: ["/docs/patches/base/", "/docs/kernel/pg19/"]
---

## 识别版本 {#version}

19.0.1 表示社区 PostgreSQL **19.0**（`REL_19_0`，`5c839a2a08b9`）加 **Mimus 第 1 次修订**。`19.0.1-r4` 的序列末提交 `7af97b6707f5` 与 `pgsty/mimus` 的集成提交 `0d8a551aa121` 同树，候选构建使用的内核树为 `07fbb73680de`。这个构建的部分工具（例如 `pg_dump --version`）输出 PostgreSQL 19.0。请把构建修订和扩展版本一并记入备份清单。[PostgreSQL 19 手册](https://www.postgresql.org/docs/19/)

## 000 提供的公共基础 {#requirements}

000 提供共用机制，在首次使用能力时登记要求，启动时读取并检查。后续四组补丁分别补上各自的能力检查。运行中的实例可用 `SHOW mimus_required_features` 读取要求。尚未使用这些能力的集群初始为空。即使应用已断开，安装过扩展的集群在恢复时仍可能依赖相应功能。应保留登记信息，为恢复环境配齐软件。

原生 PostgreSQL 连接无需启用扩展。继续阅读[使用 psql 连接](/zh/docs/guides/instance-planning/#auth)或[平台验证范围](/zh/docs/reference/verification/)。

## 配套扩展源码 {#components}

r4 在 `patch/series.json` 冻结九层内核补丁与配套扩展输入。清单格式为 8，补丁仓库提交为 `4089ead024de`。内核依次应用 `000`、`100`、`101`、`200`、`201`、`300`、`301`、`400`、`401`。标准安装前缀为 `/usr/mimus-19`，各扩展均用该安装的 `bin/pg_config` 和头文件构建。SQL 扩展版本号不足以识别本地适配。

自行构建 MySQL 接入时，`mimus/` 已包含整合后的内核，同级 `pg_mysql/` 仓库提供完整扩展。[从两个源码仓库构建](/zh/docs/mysql/quickstart/#build)

| 组件 | 构建输入 | 结果 Git 树 |
| --- | --- | --- |
| [pg_tde](/zh/docs/tde/) | `pg_tde/` 的 `5424c937188c`，按清单顺序应用 `ext-pg-tde-` 补丁 `000`、`002`、`007`、`008`、`009`、`010` | `c62d1e2dceae` |
| [pgEdge (Spock)](/zh/docs/spock/) | `spock/` 的 5.0.15，冻结提交 `e710faa6fe21126d898fa660e9b6dc8ed0da9438` | `8da352a31c41` |
| [pg_mysql](/zh/docs/mysql/quickstart/) | `pg_mysql/` 的 `1e631f9802c5` | `53dd9be3e87b` |
| [Babelfish 扩展](/zh/docs/mssql/install/) | `babelfish/babelfish_extensions/` 的 `99c35f5ebb80` 加 `ext-babelfish-` 补丁 `001`、`004`、`010`、`011`、`012`、`013`、`014` | `891436a7f948` |

单节点 DocumentDB 使用 `documentdb-1.2-0.tar.gz`（SHA-256 为 `72069b5b0b48d571dd01b2e9ff587fc56e66762c7ecefecc76e9a7335e46dd6e`）。候选构建应用 `ext-documentdb-001-extension-config-dump.patch`，让逻辑归档包含集合元数据。配套的独立网关为 1.2.0。[网关与恢复范围](/zh/docs/concepts/architecture/#documentdb)

准备好表中所列的 pg_tde 扩展源码，确认子模块 `subprojects/libkmip` 对应提交 `1bf36d7ecdb8` 后，在扩展目录执行 `meson setup build -Dpg_config=/usr/mimus-19/bin/pg_config` 和 `meson install -C build`。构建 Spock 时，将配套内核的 bin 目录放在 PATH 首位，依次执行 `make PG_CONFIG=/usr/mimus-19/bin/pg_config` 和 `make PG_CONFIG=/usr/mimus-19/bin/pg_config install`。安装步骤需要目标前缀的写权限。
