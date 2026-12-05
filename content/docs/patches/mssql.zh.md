---
title: "400 / 401 · SQL Server"
description: "Babelfish 解析与执行改动、PostgreSQL 19.0 移植及 TDS 接入。"
weight: 50
---

400 从 Babelfish 针对 PG19 beta 底座的改动中选取原生部分，为 T-SQL 扩展提供解析器、执行器、目录、会话和错误处理接口。`babelfishpg_tds` 负责线缆连接；`babelfishpg_tsql`、`babelfishpg_common` 和 `babelfishpg_money` 提供语言及配套类型。[Babelfish for PostgreSQL](https://babelfishpg.org/)

401 完成向 19.0 正式底座的移植，整合与 OpenHalo 重叠的监听和解析接口，接入集群启动保护，并为 Meson 补齐 Babelfish 导出工具的构建项。编译导出工具应使用完整补丁组。迁移数据库时，要在选定构建上核对 SQL Server 对象名、临时表和导出恢复。跨协议行读写验证覆盖的是在两端预先定义的表。

TDS 客户端接入和 T-SQL 兼容范围见 [SQL Server 手册](/zh/docs/mssql/)。

当前 401 还把临时 union 限定在 `pg_bswap128()` 函数内，使 pgrx 可从已安装的 PG19 头文件生成 Rust 绑定。构建扩展时应针对目标 Mimus SDK 重新生成绑定。

## Babelfish 与 pg_tde 的四项增量 {#tde-increments}

这四项已在冻结九层基线之上的 19.0.1 候选构建验收。同一版本号也用于较早的基线镜像。Debian 13 x86-64 验收镜像 ID 前缀为 `a3b80a5a99a1`，镜像内的 `/usr/mimus-19/share/mimus/increments.json` 记录补丁的 SHA-256 和每步输入、输出树。最终的内核、Babelfish 扩展、pg_tde 扩展树依次为 `a5c4770bf6b4`、`c97c68290e5d`、`043d79f80d1c`。

| 项目 | 落点 | 用户可见的结果 |
| --- | --- | --- |
| 1 · 表级加密选项 | Babelfish 扩展 `001` | `CREATE TABLE … WITH (ENCRYPTION=ON/OFF)` 在建表前报错，防止误把明文表当成密表。 |
| 2 · 密表的索引 DDL | pg_tde 扩展 `002` | 强制加密时可从 TDS 追加索引。PG 修改参数、移表空间和重建后，原密文索引仍为密文。[索引补丁](/zh/docs/patches/tde/#index-ddl) |
| 3 · 按表加密 | 发行镜像中的 SQL 示例 | 一个独立 TDS 事务建表，核验主表、两个索引和两项 TOAST 存储，全部通过才提交。[部署与核验](/zh/docs/mssql/encrypted-tables/#per-table) |
| 4 · 临时关系清理 | Babelfish 扩展 `004` 与内核 `402` | 语句和游标各自释放引用。仍被游标使用的临时关系可在过程返回后读完，最后按事务结果清理。 |

发行版与断言版均通过四项验收，重启后各自读写了七张原有持久表。发行版六组配置各通过 245 项原生 PG 回归。第 5 项已关闭，三类 T-SQL 临时对象使用 `heap/off`，临时关系和查询溢写可明文落盘。[临时对象与落盘范围](/zh/docs/mssql/temporary-storage/)
