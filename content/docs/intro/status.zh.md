---
title: 验证状态
description: 在哪个构建上测过什么，哪些失败了，哪些还完全没有测。
weight: 40
icon: fa-solid fa-flask-vial
---

内核结果来自 2026 年 11 月的 EL9 aarch64、debug + cassert 构建。各协议栏目有自己更详细的状态页：
[MySQL](/docs/mysql/status/)、[SQL Server](/docs/mssql/status/)、[Redis](/docs/redis/status/)、
[etcd](/docs/etcd/status/) 与 [S3](/docs/s3/status/)。每条结果只对它注明的构建成立。

## 已验证 {#verified}

| 范围 | 结果 | 构建 |
| --- | --- | --- |
| [协议钩子](/docs/kernel/protocol-hook/) | PG 18.6 回归 231/231；移植到 19rc1 只有 1 处冲突，回归 239/239 | `pg18-*`、`pg19-*` 补丁 |
| [钩子在其他内核分支上](/docs/mysql/design/other-kernels/) | IvorySQL 5.6、OrioleDB、Percona 18.4.2、Babelfish 6.2 内核上 MySQL 全套测试通过 | 研究构建 |
| [MySQL 协议](/docs/mysql/compatibility/) | TLS / RSA 下的 `caching_sha2_password`、预编译语句与二进制协议、`autocommit=0`、主要语义差异；Go、Java、Python 驱动与 sysbench 跑通 | OpenHalo 18 开发树 |
| [TDS 与 MySQL 同实例](/docs/mssql/status/#coexistence) | 两个端口并存，各自测试通过。建议分库，并给 Babelfish 库单独配一条 `md5` HBA 规则 | 研究底座 |
| [四种内核能力同时加载](/docs/kernel/unified-base/) | MySQL、TDS、OrioleDB、`pg_tde` 同实例预加载，各自测试无新增失败 | 研究底座 |
| 原生行为 | 不加载任何扩展时，上游 231 项回归里 229 项输出一致（2 项差在一条错误信息和 `pg_stat_io` 的行数） | 研究底座 |
| [现成扩展包](/docs/kernel/extensions/) | PostGIS、pgvector、Citus、TimescaleDB、`pg_cron`、VectorChord、`vchord_bm25`、`pg_search`、`pg_graphql`、`pgs3`、`orafce` 在 PG 18.6 + 协议钩子上原样加载通过 | PGDG / Pigsty PG 18 包 |

## 失败或受阻 {#failed}

| 范围 | 结果 |
| --- | --- |
| [OpenHalo 18 发布基线](/docs/mysql/status/) | 2026-11-07 对 tag `v18.6` 的对抗审查结论是不能作为稳定基线：分区父表 `ALTER TABLE … AUTO_INCREMENT` 导致后端崩溃、自增值倒退、序列锁死锁、自动建扩展的后台进程与恢复操作竞争。修复进行中。 |
| [Babelfish ABI](/docs/mssql/abi/) | Babelfish 既改结构体布局，也改解析节点编号（`T_OidList` 472 → 473）。现成 Citus 在 Babelfish 内核上崩溃，现成 `pg_search` 报错。 |
| [OrioleDB ABI](/docs/kernel/orioledb/) | 现成的 pgvector、VectorChord、`pg_search`、Citus、TimescaleDB 包崩溃；VectorChord 针对合并底座编译不过。 |
| [PG 19 上的 MySQL](/docs/kernel/pg19/) | `aux_mysql` 扩展针对 19rc1 有 47 个编译错误。 |

## 未验证 {#unverified}

1. **跨协议使用扩展能力**：MySQL / TDS 客户端能否读 PostGIS 的 geometry、pgvector 的 vector，能否用 MySQL 或
   T-SQL 语法调用 `<->`、`@@@` 这类运算符，能否访问 Citus 分布式表和 TimescaleDB 超表。这是 Mimus 的核心卖点，
   还没有测过。
2. **Babelfish 进内核后的全量扩展重编**：只抽样了 5 个 C 扩展和 6 个 Rust 等扩展，实际重编过的只有 Citus 和
   VectorChord。
3. **Babelfish 自带测试**：JDBC 全套（1,973 项）以及 .NET、Python TDS 驱动都没跑。
4. **Redis / etcd / S3 网关在 Mimus 内核上的集成**：`pg_redis`、`pg_etcd` 在补丁内核上的回归，网关端到端测试，
   pgsilo 与 `pgs3` 二选一。
5. **统一认证**：MySQL `caching_sha2_password`、TDS 登录（只接受 md5 HBA）、Redis ACL、etcd mTLS 租户、
   S3 SigV4 各有一套。见[认证与角色](/docs/intro/auth/)。
6. **高可用**：Patroni 切换时各协议端口的表现、HAProxy 服务定义、备库上各协议的只读行为。
7. **性能**：协议钩子本身的开销，以及各协议相对原生 PostgreSQL 的吞吐。
8. **打包矩阵**：目前只验证了 EL9 aarch64，还差 8 种系统 × 2 种架构。
9. **PostgreSQL 19**：只移植了内核钩子；Babelfish、OrioleDB 还没有 PG 19 分支。
10. **许可证合规**：GPL-3.0、AGPL-3.0、TSL、BUSL 组件合在一个发行物里的合规审查。
