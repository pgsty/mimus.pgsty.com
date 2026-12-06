---
title: "限制与排障"
description: "定位连接与迁移错误，识别还需业务演练的场景。"
weight: 60
---

## 连接问题 {#connections}

| 现象 | 检查什么 | 处理 |
|---|---|---|
| `mysql` 查找套接字文件，或报协议错误 | MySQL 监听仅支持 TCP；5432 通常使用 PostgreSQL 协议。 | 使用 `--protocol=TCP -h 127.0.0.1 -P 3306`，或按实际配置替换地址和端口。 |
| 配置变更后连接被拒 | 用 `psql` 查 `SHOW shared_preload_libraries` 和 `pg_settings.pending_restart`；在日志中找 `MySQL protocol listening on port` 或端口绑定告警。 | 更改预加载、地址或端口后重启。检查端口冲突、`mysql.listener_on` 及 `mysql.port` 是否为 0。 |
| 尚未执行 SQL 就登录失败 | 用 **PostgreSQL 目标库名**、角色、客户端 IP 和 TLS 模式核对首条匹配的 HBA 规则。检查角色的 `LOGIN`、口令有效期及验证器类型。 | 修正规则并重载 HBA，重新连接并校验证书。SHA-2 缓存未命中时使用 TLS，或使用已配置 RSA 交换的客户端。 |
| 普通角色被提示需要安装扩展 | 在 `psql` 查 `SHOW mysql.database`，再连接该库检查 `pg_extension`。 | 超级用户在目标库执行 `CREATE EXTENSION pg_mysql`，并为应用角色授予所需 schema 权限。 |
| 能登录但看不到表 | 对照 MySQL 的 `SELECT DATABASE()`、原生 `SELECT current_database()` 和表所在的 schema。 | MySQL 中使用 `USE app`；原生连接进入目标库并用 `app.notes` 等限定名访问。 |
| 找不到模块，或移除预加载项后实例拒绝启动 | 查对应安装的 `pg_config --pkglibdir`、预加载列表与启动日志。安装 MySQL 对象后，集群可在 `mimus_required_features` 中记录 `mysql`。 | 恢复配套内核、模块及预加载设置。若只想关闭端口，可设 `mysql.listener_on=off` 后重启，保留必需的回调。[内核检查](/zh/docs/reference/patches/mysql/) |

## 结果不符或恢复失败 {#gaps}

| 观察结果 | 检查与处理 |
|---|---|
| 大正整数 ID 报 1264、文本报 1366、日期或时间报 1292 | 对照源端值域、原始字节或时间值，回放前显式转换。[类型示例](/zh/docs/mysql/compatibility/#semantics) |
| 唯一键冲突或排序结果与源库不同 | DDL 后立即执行 `SHOW WARNINGS`，再执行 `SHOW CREATE TABLE`。核对有效排序规则、前缀与候选重复值。若是比较器版本警告，先盘点依赖的索引和分区键，再重建并校验。[排序规则示例](/zh/docs/mysql/compatibility/#collation) |
| 关闭外键检查后仍报错 | 核对被引用键是否唯一，以及每张引用表的属主。重新开启检查也不会修复历史孤儿行。[外键行为](/zh/docs/mysql/compatibility/#constraints) |
| 转储文件已有行数据，但工具退出码非零 | 该转储不完整。检查生成列、触发器定义和客户端准确版本。Oracle 5.7.32 默认导出起步示例的自增表时返回 2。[已演练的替代办法](/zh/docs/mysql/operations/#mysql-dump) |
| `pgcmp` 安装时与 `bit` 到 `bytea` 的类型转换冲突 | 将 `pgcmp` 与 `pg_mysql` 安装在不同的 PostgreSQL 数据库中。 |

## 切换前需确认的边界 {#summary}

MySQL 方言存储过程、MySQL Unix 套接字、`KILL [QUERY]`、`COM_CHANGE_USER` 和 MySQL GTID 复制均不可用。依赖这些接口的应用需要先改造。一致性报表与排他维护还须考虑[实测事务行为](/zh/docs/mysql/compatibility/#transactions)。

其他驱动及连接池重置策略、MySQL 8 专属元数据与语言排序细则、任意持久化 DDL、业务自定义触发器都需要应用级验证。握手版本、ORM 登录或一次查询成功均不足以覆盖这些路径。生产密钥提供方恢复、大量键共用同一前缀时的性能也需要按业务环境演练。[驱动覆盖](/zh/docs/mysql/drivers/) · [恢复覆盖](/zh/docs/mysql/operations/)
