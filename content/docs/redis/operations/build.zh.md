---
title: "从源码构建"
description: "工具链、构建目标与测试目标。"
weight: 20
icon: fa-solid fa-hammer
---

从源码构建 `pgredis` 会编译 `pg_redis` PostgreSQL C 扩展与 `pgredis` Go 网关可执行文件。

## 工具链要求 {#toolchain}

{.fields}
- `PostgreSQL 18`
  服务端程序（`initdb`、`pg_ctl`、`postgres`、`psql`）、`pg_config` 以及服务端开发头文件（Debian/Ubuntu 上为 `postgresql-server-dev-18`）。
- `Go 1.27.4`
  用于编译网关与测试套件。必须启用 `CGO_ENABLED=1`，因为网关的 `MIGRATE` 实现依赖 libc 主机名解析。
- `C11 编译器`
  与 `pg_config` 导出的 PostgreSQL PGXS 编译参数兼容的 `clang` 或 `gcc`。
- `Python 3`
  用于执行 `scripts/prepare_pgx.py`（向本地 `pgx` 缓存应用读取预算补丁）以及参考测试与应用测试驱动脚本。

网关和两个 Go 测试模块都要求 Go 1.27.4。当前源码使用 `pgx` v5.12.0，附带项目的读取预算与密码预处理补丁；`v0.1.0-rc1` 安装包使用 v5.11.0。Go 客户端测试使用 `go-redis` v9.23.0。

## 构建网关与扩展 {#build}

在仓库根目录构建网关，再通过 PGXS 编译并安装 C 扩展：

```bash
make build
make -C extension PG_CONFIG=/path/to/pg_config
sudo make -C extension PG_CONFIG=/path/to/pg_config install
```

各步骤的产物如下：

- `make build` 先运行 `python3 scripts/prepare_pgx.py`，检查 `CGO_ENABLED=1`，执行 `go generate ./internal/gateway`（从 `spec/commands.json` 生成命令分发表），最后输出网关二进制 `build/pgredis`。
- `make -C extension` 基于目标 PostgreSQL 18 头文件将 `extension/pg_redis.c` 编译为 `extension/pg_redis.so`。
- `make -C extension install` 将 `pg_redis.so`、`pg_redis.control` 与 `pg_redis--*.sql`（`0.1` 至 `0.54`）复制到 `PG_CONFIG` 指定的 PostgreSQL 安装目录。

## 测试目标 {#tests}

{.wide}
| 目标 | 命令 | 覆盖范围 |
| --- | --- | --- |
| `make test` | `go test ./cmd/... ./internal/... ./tests/integration/... ./tests/load/... ./tests/probes/...` | 无需启动 PostgreSQL 即可运行的快速 Go 单元测试（RESP2/RESP3 解析与编码、命令表生成、SQL 错误探针）。 |
| `make test-integration` | `PGREDIS_INTEGRATION=1 go test -count=1 -v ...` | 初始化临时 PostgreSQL 18 集群并安装 `pg_redis`，运行端到端网关、SQL 回滚、Pub/Sub、Streams、阻塞与 Tracking 集成测试。 |
| `make test-reference` | `python3 tests/reference/prepare.py && python3 tests/reference/run.py --mode external --variant prd` | 编译固定的 Redis 7.2.4 参考二进制（`5221b82623c`），并针对 `pgredis` 运行上游 Tcl 测试套件（需安装 `tclsh`）。 |
{.wide .expand}

## 仓库目录结构 {#layout}

```filetree
pgredis/
├── cmd/pgredis/              # 网关 CLI 入口与启动参数
├── internal/
│   ├── gateway/              # 会话路由、事务/WATCH 状态、阻塞、Pub/Sub、MIGRATE
│   └── resp/                 # 二进制安全的 RESP2 与 RESP3 解析器及编码器
├── extension/
│   ├── pg_redis.c            # C 分发器、SPI 计划缓存、共享内存环、后台 worker
│   ├── pg_redis.control      # 扩展元数据（default_version = '0.54'）
│   └── pg_redis--*.sql       # 基础 schema（0.1）与直至 0.54 的升级脚本
├── patches/                  # 本地 pgx v5.12.0 读取预算补丁及早期版本
├── spec/commands.json        # Redis 7.2.4 命令规范（392 条命令）
├── examples/outbox.sql       # 事务发件箱 SQL 示例
└── tests/                    # 集成测试、参考测试、客户端、应用与负载套件
```
