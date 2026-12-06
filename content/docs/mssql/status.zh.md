---
title: "已知限制与排障"
description: "从登录失败、默认加密下的临时对象错误、连接中断及导入行数不符定位问题。"
weight: 60
---

## PG 能连，TDS 登录失败 {#login}

| 症状 | 检查什么 | 处理 |
| --- | --- | --- |
| 连接被拒，或连接后立刻报协议错误 | `psql` 使用 PG 协议，`tsql` 使用 TDS，两者各有端口。 | DBA 通过原生 `psql` 检查 `SHOW shared_preload_libraries`、`SHOW listen_addresses`、`SHOW babelfishpg_tds.port`，再查启动日志是否绑定失败。改动监听后重启，显式指定 TDS 端口。 |
| `unsupported TDS authentication` | 宽泛的 HBA 规则可能先匹配到 `scram-sha-256`。`localhost` 也可能解析到 `::1`，未命中 IPv4 规则。 | 查看服务端报告的库名、角色及来源地址，用支持的 HBA 方法匹配**物理库**和实际网段。把该规则放在前面，重载并重连。 |
| 只有关掉证书校验才能登录 | 客户端可能缺少 CA，或连接名未出现在证书中。要求更严格的驱动也可能请求了不支持的协议版本。 | 让客户端信任签发 CA，使用证书中列出的主机名，并在同一会话中查询协商结果。[实测 TLS 配置](/zh/docs/mssql/connect/#tls) |
| 初始化提示保留角色已存在，或指定用户不是属主 | 初始化会建立集群级角色并检查物理库属主，同一集群可能已初始化其他 Babelfish 库。 | 在 PG 检查属主和已有角色，连接正确的物理库。复用已有映射。需要独立映射时另起集群。保留正在使用的角色。 |
| 应用连通却找不到表 | 驱动可能选中了 `master`，原生查询也可能误用了逻辑模式名。 | TDS 端查 `DB_NAME()`，PG 端查 `current_database()`。核对映射目录及库内用户授权。[查询名称映射](/zh/docs/mssql/mapping/#lookup) |

## 持久表正常，临时对象创建失败 {#temporary}

三类 T-SQL 临时对象在有效默认值 `tde_heap` 下创建失败。报错 `Unexpected catalog OID 2601 referenced in ENR` 中的 2601 对应 `pg_am`。在运行登录的实际 TDS 连接上核对 `default_table_access_method` 和 `pg_tde.enforce_encryption`。需要临时对象时，使用 `heap/off` 并重建池中的物理连接。此时三类对象均可用，数据可能明文落盘。[运行登录配置和回滚结果](/zh/docs/mssql/temporary-storage/#settings)

需要密表的业务可由部署登录通过 TDS 建表，或在专用建表事务中选择 `tde_heap` 并核验。运行登录随后用普通 T-SQL 读写持久密表。[加密持久表部署与核验](/zh/docs/mssql/encrypted-tables/)

## 检查对象或执行组合批次时断线 {#disconnect}

早期断言构建中，检查活动 T-SQL 临时对象的存储状态时发生过后端退出，其中一次涉及默认 `heap` 上的表变量。服务器重新初始化时其他连接也中断。普通 heap 读写和回滚另有成功记录。存储诊断应针对持久关系。遇到这类断线，先看服务端日志和重新启动记录，重连核实最后一笔已提交事务，再决定哪些操作需要重放。

现已合入 r4 的两处修正涉及语句和游标引用的释放，以及仍在用的私有作用域的清理。早期组件候选的发行版和断言版均通过相应的事务、错误和游标用例，历史现场仍缺少首次错误释放者的直接证据。[修复范围与构建](/zh/docs/reference/patches/mssql/#tde-increments)

另一次隔离的 19.0.1 FreeTDS 补验中，包含可空字符串视图和临时对象的一组追加批次以客户端写入错误结束。输出不足以确定失败语句或判定服务端崩溃。应结合客户端消息和服务端日志，按应用真实的结果集形状和事务组合验收。[已验证的过程与类型用例](/zh/docs/mssql/compatibility/)

## 导入报告成功，目标行却不齐 {#bulk}

一个版本的 `freebcp` 按客户端行数报告成功，服务端却报批量报文长度错误。SQL 批次工具也可能在收到服务端错误后以成功状态退出。应检查服务端消息，再从新连接核对目标行数及固定键值的合计。批次部分提交时，先对账再重试。[驱动版本及批量写入结果](/zh/docs/mssql/compatibility/#clients)

## 无法删除登录名，或还原后服务器拒绝启动 {#recovery}

通过原生 PG 会话删除真正的 Babelfish 登录会被拒绝，应回到 TDS 端管理。如果普通原生超级用户也被误判，核对已部署的 TDS 模块是否匹配 [19.0.1 扩展树](/zh/docs/mssql/#version)。

若启动报告缺少 Babelfish 依赖，恢复匹配内核、模块文件和预加载配置，保留集群功能标记及相应 TDE 密钥。若逻辑归档因 PG 版本或迁移模式不同而被拒绝，需准备兼容目标，或按应用层迁移。[备份与升级条件](/zh/docs/mssql/operations/#logical)
