---
title: "400 / 401 · MSSQL (Babelfish)"
linkTitle: "400 / 401 · MSSQL"
description: "Babelfish 解析与执行改动、PostgreSQL 19.0 移植及 TDS 接入。"
weight: 50
aliases: ["/docs/patches/mssql/"]
---

400 从 Babelfish 针对 PG19 beta 底座的改动中选取原生部分，为 T-SQL 扩展提供解析器、执行器、目录、会话和错误处理接口。`babelfishpg_tds` 负责线缆连接；`babelfishpg_tsql`、`babelfishpg_common` 和 `babelfishpg_money` 提供语言及配套类型。[Babelfish for PostgreSQL](https://babelfishpg.org/)

401 完成向 19.0 正式底座的移植，整合与 OpenHalo 重叠的监听和解析接口，接入集群启动保护，并为 Meson 补齐 Babelfish 导出工具的构建项。编译导出工具应使用完整补丁组。迁移数据库时，要在选定构建上核对 SQL Server 对象名、临时表和导出恢复。跨协议行读写验证覆盖的是在两端预先定义的表。

TDS 客户端接入和 T-SQL 兼容范围见 [MSSQL 手册](/zh/docs/mssql/)。

当前 401 还把临时 union 限定在 `pg_bswap128()` 函数内，使 pgrx 可从已安装的 PG19 头文件生成 Rust 绑定。构建扩展时应针对目标 Mimus SDK 重新生成绑定。

## r4 中的 Babelfish 与 pg_tde {#tde-increments}

r4 的内核序列止于 401，已包含最初按 402 单独测试的临时关系引用修正。配套扩展提供下表中的 T-SQL 检查和存储能力。部署登录可在 TDS 连接上执行表级选择示例。[r4 内核与扩展树](/zh/docs/reference/patches/base/#components)

| 项目 | 落点 | 用户可见的结果 |
| --- | --- | --- |
| 1 · 表级加密选项 | Babelfish 扩展 `001` | `CREATE TABLE … WITH (ENCRYPTION=ON/OFF)` 在建表前报错，防止误把明文表当成密表。 |
| 2 · 密表的索引 DDL | pg_tde 扩展 `002` | 强制加密时可从 TDS 追加索引。PG 修改参数、移表空间和重建后，原密文索引仍为密文。[索引补丁](/zh/docs/reference/patches/tde/#index-ddl) |
| 3 · 按表加密 | 发行镜像中的 SQL 示例 | 一个独立 TDS 事务建表，核验主表、两个索引和两项 TOAST 存储，全部通过才提交。[部署与核验](/zh/docs/mssql/encrypted-tables/#per-table) |
| 4 · 临时关系清理 | Babelfish 扩展 `004` 与内核 `401` | 语句和游标各自释放引用。仍被游标使用的临时关系可在过程返回后读完，最后按事务结果清理。 |

早期组件构建（`a3b80a5a99a1`）验证了这四项行为，重启后读写了七张原有持久表。r4 还在 pg_tde `010` 中修正了临时密钥清理，通过了含 TDS 的全部 45 种预加载与安装顺序。使用普通堆的 T-SQL 临时对象和查询溢写文件可能含有明文。[临时存储](/zh/docs/mssql/temporary-storage/) · [r4 组合验收](/zh/docs/reference/verification/#profiles)

Babelfish 扩展补丁 `010–013` 修正了 `nvarchar` 的 UTF-16 字节数，以及部分浮点、二进制和日期的 `CONVERT` 样式。`014` 随模块安装全文检索所需的同义词表和停用词表。[应用兼容性](/zh/docs/mssql/compatibility/#clients)
