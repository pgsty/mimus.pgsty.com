---
title: PRD
description: Mimus 产品需求工作稿 v0.1：定位、用户、范围分级、设计约束、内核组合方案、风险、调研清单、执行阶段与验收标准。
weight: 20
icon: fa-solid fa-file-lines
---

v0.1 · 2026-11-08 · 依据[第一轮讨论](/docs/plan/brainstorm/)与 2026-11-07 的研究笔记。标记说明见[规划](/docs/plan/#markers)。

## 一句话定位 {#positioning}

**Mimus 是 Pigsty 的一个内核发行版：以 PostgreSQL 18 为底，自带透明加密（TDE）和 SQL Server、MySQL 兼容等内核能力，
预装并预配置一组关键扩展与服务组件，通过 Pigsty 一键交付。**【已定】

Pigsty 目前分别提供十余种内核（`pg_mode`：pgsql、citus、mssql、mysql、ivory、pgtde、polar、gpsql、agens、oriole、pgedge 等），
每种只解决一类需求。客户的需求常常是组合：例如从 SQL Server 迁到 PG，同时必须有 TDE。Mimus 把这些能力凝结到一个内核里，
再加一个开箱即用的预置模式。

## 目标用户与场景 {#users}

按优先级从高到低排列：

| 用户 | 需求证据 | 状态 |
| --- | --- | --- |
| 有 TDE 合规需求的企业 | 有客户明确点名 | 已定 |
| 从 SQL Server 迁到 PG 的企业 | Babelfish 有实际用户；有一个客户同时要 SQL Server 迁移和 TDE | 已定（整体需求规模存疑） |
| 从 MySQL 迁到 PG 的企业 | 用户基数大，但目前是假想需求 | 已定 |
| 想用一个 PG 代替 Redis、etcd、MinIO 等的开发者 | 探索性需求；对应组件外置，可以独立成项 | 已定 |

**灯塔场景**【已定】：一个 SQL Server 应用迁到 Mimus，经 TDS 协议继续使用 T-SQL；业务数据和 WAL 加密存放；
在 Pigsty 上以 Patroni 高可用、pgBackRest 备份运行。客户细节见[待定问题](#open-questions)。

## 产品形态 {#form}

| 部分 | 内容 | 状态 |
| --- | --- | --- |
| 内核 | PostgreSQL 18.x 加 Mimus 内核补丁，补丁许可证为 PostgreSQL License；先基于 18.6，18.7 发布后切换 | 已定 |
| 扩展 | 按 Mimus 内核重编的扩展包，保留各自许可证 | 已定 |
| 服务组件 | Redis、etcd、S3、MongoDB 网关等，外置、可选，也能用于原生 PG | 已定 |
| 交付 | RPM、DEB 包，加上 Pigsty 配置模板（预置模式） | 已定 |
| 仓库 | 新建独立仓库；OpenHalo 仓库保持不动 | 已定（仓库名待定） |
| 商业 | 各组件独立打包，整体作为商业版本提供 | 已定（开放程度待定） |

## 范围分级 {#scope}

### 核心：内核能力 {#core}

| 能力 | 来源 | 顺序 | 状态 |
| --- | --- | --- | --- |
| TDE | Percona 存储层补丁（约 650 行，4 块）+ `pg_tde` | 必需 | 已定 |
| SQL Server（TDS + T-SQL） | Babelfish 内核补丁 + 4 个扩展 | 第二 | 待研究：取决于改动成本，见[风险](#risks) |
| MySQL | 协议钩子 + `aux_mysql`（OpenHalo 18） | 第三 | 待研究：与 SQL Server 一起决定取舍 |

### 关键扩展 {#extensions}

| 扩展 | 级别 | 备注 |
| --- | --- | --- |
| PostGIS | 关键 | |
| TimescaleDB | 关键 | 与 Percona 内核、OrioleDB 都有冲突记录，见 R-2、R-3 |
| DocumentDB | 关键 | 同时承担 MongoDB 兼容，需在 Mimus 内核上验证 |
| OrioleDB | 关键 | 不是普通扩展：它需要自己的内核补丁，实际属于内核能力，见 R-3 |
| Citus | 可选 | |
| 其余 Pigsty 扩展 | 待定 | 重编范围待定 |

### 服务组件 {#services}

全部要做，作为可选组件【已定】：Redis（pgredis）、etcd（pgetcd）、S3（pgsilo 或 `pgs3`）、MongoDB 网关（FerretDB 或 DocumentDB 自带网关）。
组件标识前缀（如 `mimus-resp`、`mimus-etcd`、`mimus-s3`）【待定】。

### 不做 {#non-goals}

【已定】

- Elasticsearch、ClickHouse、Cassandra 协议。
- Oracle 兼容：由 IvorySQL 产品线单独承担。
- Kafka 协议：本阶段不做，需要时直接用 PG 表。
- 跨协议使用扩展能力：MySQL、T-SQL 方言里不暴露 PostGIS、pgvector 等类型和运算符的映射。
- 与原生 Redis、etcd、MinIO 比拼性能。

## 设计约束 {#constraints}

1. **外围工具可用是底线。**【已定】Patroni、pgBackRest、pg_exporter 以及 Pigsty 的其余外围组件，必须能用在 Mimus 内核上。
   允许为此修改 Pigsty 的模板。
2. **ABI 可以谈判。**【已定】Mimus 可以有自己的 ABI 和扩展构建矩阵，扩展由我们重编。补丁写法仍优先"只加不改"，以降低重编和变基的成本。
3. **平台。**【已定】覆盖 Pigsty 支持的操作系统和架构；首发子集【待定】。
4. **性能。**【已定】中小规模可用；不承诺与原生 PG 或原版产品持平。
5. **跟进上游。**【已定】跟随 PG 18 小版本；接受长期维护补丁版内核，用 coding agent 降低跟进成本。
6. **许可证。**【已定】组件独立打包，各自保留许可证。

## 内核组合方案 {#kernel-options}

核心能力取一到三个，再决定 OrioleDB，可以组合出下面几种内核。工作量为 11-07 研究的粗估，按一名熟悉 PG 内核的工程师计。

| 方案 | 内核组成 | ABI | 对扩展的影响 | 跟进小版本 | 粗估 |
| --- | --- | --- | --- | --- | --- |
| T | PG 18 + Percona 存储补丁 | 基本兼容：1 处内部结构、2 个函数签名变化 | 冒烟测试中现成包可用；Percona 文档称不兼容 Citus、TimescaleDB（R-2） | Percona 当天到 +1 天 | Pigsty 已有 pgtde 模式 |
| T+M | T + 协议钩子 + `aux_mysql` | 同 T | 同 T | 与官方同周 | 1–1.5 人月 |
| T+S | T + Babelfish | 独立 ABI：结构体布局和节点编号都变 | 全部扩展重编；Citus 有一处重名要改源码 | 约 +7 周（以 18.6 为例，Babelfish 晚 48 天） | 待细化 |
| T+S+M | T+S + MySQL（经 Babelfish 协议接口，+2 文件补丁） | 同 T+S | 同 T+S | 同 T+S | 研究已实测共存，待细化 |
| F | T+S+M + OrioleDB | 同上，另加 TableAM 签名变化 | TimescaleDB 压缩、Citus 列存、VectorChord 要改源码才能编译；OrioleDB 表不能用 pg_tde 加密 | 同上 | 3–4 人月到 beta |

**倾向**【倾向】：Mimus 18 的内核取 **T+S+M**；OrioleDB 放到第二阶段，作为研究项保留。理由：OrioleDB 与关键扩展 TimescaleDB 编译冲突，
OrioleDB 表又不能被 TDE 加密，而 TDE 是底子。等 R-1、R-2、R-3 的调研结果出来后最终确定。

## 风险与已知冲突 {#risks}

| 编号 | 风险 | 依据 | 影响 |
| --- | --- | --- | --- |
| R-1 | Babelfish 的表变量 `@t` 和 `#temp` 只支持 heap。默认表访问方法设为 `tde_heap` 时，二者报 `Unexpected catalog OID 2601 referenced in ENR`。T-SQL 的 `CREATE TABLE`、`SELECT INTO`、`TRUNCATE` 重写在默认 `tde_heap` 下已验证无明文 | 统一底座研究 §8.3 R5（未修）、§8.5 | **阻断灯塔场景**：要么修 Babelfish，让临时对象固定使用 heap；要么放弃"默认加密"，改为逐表加密 |
| R-2 | Percona 文档写明其内核不兼容 Citus 和 TimescaleDB，原因是 pg_tde 需要的内核改动，即使不启用 pg_tde 也一样；11-07 的冒烟测试中现成包加载通过 | Percona pg_tde 文档"Limitations"；研究 ABI-COMPAT §1 | TimescaleDB 是关键扩展；冒烟测试不能代表完整功能 |
| R-3 | OrioleDB 进内核后：TimescaleDB 压缩、Citus 列存、VectorChord 要改源码；OrioleDB 表只有 WAL 被加密，数据文件、undo 不加密；要求 ICU 排序规则；与 Babelfish 有 3 处运行时冲突（已有小修） | 研究 §4.3、§8.3 R2–R4、ABI-COMPAT | 与 TDE、TimescaleDB 两个核心诉求冲突 |
| R-4 | 开启 WAL 加密后：pgBackRest 必须经 `pg_tde_archive_decrypt` 和 `pg_tde_restore_encrypt` 包装，并关闭 `archive-async`、`archive-header-check`、`checksum-page`；Patroni 要改用 `pg_tde_basebackup` 和 `pg_tde_rewind`；Barman、`pg_receivewal`、`pg_createsubscriber` 不支持 | Percona pg_tde 文档；Pigsty 的 pgBackRest 模板默认 `archive-async=y` | Pigsty 模板必须为 Mimus 单独分支 |
| R-5 | 小版本跟进：带 Babelfish 后，Mimus 要等 Babelfish 跟进，以 18.6 为例晚约 7 周；每次变基约 3–5 人日（研究估算） | 研究 §7.2 | 安全补丁发布滞后 |
| R-6 | 协议框架要合流：MySQL 走我们的钩子，或走 Babelfish 的协议接口加 2 文件补丁；两者同时存在会有两套等价 API | 研究 §6.3 | 内核设计的第一个决定 |
| R-7 | Babelfish 模式的实例不宜兼作普通 PG：预加载后上游回归有 2 项不同，初始化 Babelfish 后 9 项不同；TDS 登录只接受 `md5` HBA 规则 | 研究 §8.2、§8.7 | 部署约束：SQL Server 用专门的集群或数据库 |
| R-8 | PG 19：所需接口一个都没进上游；Babelfish、OrioleDB 还没有 PG 19 分支；`aux_mysql` 对 19rc1 有 47 个编译错误 | 研究 §7.2、PG_TDE-UPSTREAM | Mimus 19 的时间受制于上游分支 |
| R-9 | Pigsty 现有打包落后：babelfish 模式在 PG 17，openhalo 模式在 PG 14 | Pigsty `conf/demo/kernel.yml` | 需要新做 PG 18 的 Babelfish 包 |
| R-10 | 现有文档与新方向冲突：设计记录 D4、D6、D8，简介的路线图，首页时间线和"核心卖点"说法 | 本站 | 定稿后需要回写 |

## 调研清单 {#research}

### 已有的信息 {#known}

- Mimus 范围结论稿、统一底座研究（含合并、冲突、组合矩阵、工作量）、ABI 实测、pg_tde 上游前景。
- OpenHalo 18 移植报告与对抗审查报告；扩展生态冒烟矩阵。
- pgredis、pgetcd、pgsilo 的测试结果与性能数字；本站各协议栏目。
- Pigsty 分别打包 Percona、Babelfish、OrioleDB、openHalo 内核的经验。

### 待调研 {#todo}

按优先级排列，均由 Claude 负责，结果写回本栏目。

| 编号 | 调研 | 产出 | 决定什么 |
| --- | --- | --- | --- |
| Q1 | 修 R-1 的可行性：让 Babelfish 临时对象固定用 heap；在默认 `tde_heap` 下跑 T-SQL 全路径（含存储过程、触发器、临时表） | 补丁草案与工作量；无明文验证 | 灯塔场景能否"默认加密" |
| Q2 | Percona 内核上 TimescaleDB、Citus 的完整功能测试：超表、压缩、连续聚合、分布式表 | 测试矩阵；不兼容的原因定位 | R-2 是否成立，TimescaleDB 怎么处理 |
| Q3 | 外围工具矩阵：Patroni 切换与 `pg_tde_rewind`、pgBackRest 全量与时间点恢复（WAL 加密开与关）、pg_exporter，分别在 T 和 T+S 内核上 | 通过与失败清单；Pigsty 模板需要改动的地方 | 约束 1 能否满足 |
| Q4 | T+S 合并成本细化：去掉 OrioleDB 后的冲突、协议接口合流（R-6）、Babelfish 18.6 构建（ANTLR4 依赖） | 工作量与补丁清单 | 是否选 T+S 或 T+S+M |
| Q5 | 内核补丁维护方式：Babelfish、OrioleDB、Percona 如何维护 PG 补丁并跟进小版本 | 推荐的仓库结构与变基流程 | 新仓库怎么组织 |
| Q6 | 扩展重编范围与成功率：关键扩展先行，再看 Pigsty 扩展仓库在 Mimus ABI 下能编译多少 | 分级清单 | 首发带哪些扩展 |
| Q7 | DocumentDB 与 FerretDB 在 Mimus 内核上的加载与基本测试 | 冒烟结果 | MongoDB 是否进首发 |
| Q8 | OrioleDB 进内核的代价：对 TimescaleDB、PostGIS、DocumentDB、pgvector 的影响；加密覆盖 | 冲突清单与工作量 | OrioleDB 进不进 Mimus 18 |

## 执行阶段 {#phases}

无外部时间锚点，按阶段推进，每个阶段有明确的退出条件。

| 阶段 | 内容 | 退出条件 |
| --- | --- | --- |
| 0（进行中） | OpenHalo 18 阻断问题修复；文档站 | OpenHalo 审查的必修项清零 |
| 1 | 调研 Q1–Q5；定内核组合、扩展清单、补丁维护方式 | PRD 升到 v0.2，内核组合"已定" |
| 2 | 新建内核仓库与补丁队列；18.6 构建；RPM、DEB；Pigsty 预置模式与模板分支 | 在 EL9 与一个 Debian 系发行版上用 Pigsty 一键部署成功 |
| 3 | 灯塔场景验收：SQL Server 应用 + TDE + Patroni 切换 + pgBackRest 时间点恢复 + 监控 | [验收标准](#acceptance)全部通过 |
| 4 | 跟进 18.7：完整走一遍小版本变基、构建、回归 | 记录实际人日，修订 R-5 |
| 5 | 服务组件进入预置模式：Redis、etcd、S3、MongoDB | 各组件在 Mimus 内核上端到端通过 |

## 验收标准 {#acceptance}

Mimus 18 首个预览版【倾向】：

1. PG 官方回归、隔离测试、TAP 测试在 Mimus 内核上通过；与上游的差异逐条说明原因。
2. `pg_tde` 回归通过；开启 WAL 加密；heap、`tde_heap`、T-SQL 各条建表与重写路径的数据文件和 WAL 中无明文。
3. Babelfish：TDS 登录与 T-SQL 冒烟通过；默认 `tde_heap` 下临时表、表变量可用（R-1 已修）；JDBC 测试套件跑过一次并分级处理失败项。
4. 若包含 MySQL：OpenHalo 的 MySQL 测试套件通过，外部驱动测试失败项已分级。
5. 关键扩展功能测试通过：PostGIS、TimescaleDB（含压缩）、DocumentDB、pgvector。
6. Pigsty 上：一键部署；Patroni 计划内与计划外切换；pgBackRest 全量备份与时间点恢复；pg_exporter 指标正常。
7. 独立的对抗审查没有阻断项。

## 待定问题 {#open-questions}

第二轮讨论要回答：

1. **名称**：主体名称的准确拼写；新仓库名；Pigsty 中的 `pg_mode` 与包名。
2. **方向确认**：是否确认从"ABI 兼容的 Mimus 1"转向"统一底座"？确认后同步修订 D4、D6、D8、路线图与首页。
3. **OrioleDB**：在 R-3 的冲突下，是否仍进 Mimus 18 的内核，还是放到第二阶段？
4. **灯塔客户**：数据规模；T-SQL 用法（存储过程、触发器、临时表的多少，与 R-1 直接相关）；客户端（.NET、JDBC、ODBC）；
   是否要求 WAL 加密；密钥管理方式（Vault、OpenBao、KMIP、本地文件）；是否有国密算法要求（pg_tde 使用 AES）；
   操作系统；高可用要求；期望上线时间。
5. **TDE 粒度**：全库默认加密，还是逐表加密？
6. **MySQL**：是否进入第一个 Mimus 内核？进的话，走协议钩子还是 Babelfish 的协议接口？
7. **商业版本的开放程度**：内核源码是否公开？RPM、DEB 放公开仓库还是只提供给客户？与 Pigsty Pro 的关系？
8. **扩展重编范围**：只做关键扩展，还是 Pigsty 扩展仓库全量？
9. **首发平台**：Pigsty 全部操作系统与架构，还是先 EL9、EL10 加一个 Debian 系？
10. **过渡方案**：在 Mimus 就绪前，灯塔客户是否需要临时方案？Pigsty 现有的 mssql 模式是 Babelfish 内核，没有 Percona 补丁，
    做不了 TDE；临时方案只能是 mssql 模式加磁盘或文件系统级加密。
11. **本栏目是否公开**：文档站上线时，`/docs/plan` 是否随站发布？若发布，客户信息是否需要进一步匿名化？
