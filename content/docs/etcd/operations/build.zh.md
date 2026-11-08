---
title: "从源码构建"
description: "工具链、锁定的版本与构建命令。"
weight: 30
icon: fa-solid fa-hammer
---

本页说明 `pgetcd` `v0.1.0-rc2`（提交 `81691bc`）的仓库目录结构、锁定构建依赖、编译命令与验证套件。构建完成后如需启动本地开发租户，见[快速上手](/docs/etcd/quickstart/)。

## 仓库目录结构 {#sources}

| 路径 | 职责 |
| --- | --- |
| `cmd/pgetcd` | 网关二进制入口（支持 `--tenant-config`、`--version` 及内部测试模式） |
| `internal/gateway`、`internal/watch` | etcd v3 gRPC 服务处理器、Watch 会话复用与有界事件投递 |
| `internal/pgstore`、`internal/pgprobe` | 认证 SQL 发布连接池、事务边界控制与 PostgreSQL 状态探测 |
| `internal/tenant`、`internal/tenantservice`、`internal/transport` | 租户 JSON 校验、就绪状态生命周期与双向 TLS 监听器 |
| `extension/pg_etcd.c`、`extension/pg_kvcore` | C/PGXS PostgreSQL 扩展、修订与事务引擎、`_tail_v2` 及 Lease 后台工作进程 |
| `versions.lock.json`、`go.mod`、`go.sum` | 锁定的上游参考版本与 Go 模块校验和 |
| `tests/`、`scripts/` | SQL 测试套件、官方客户端探针、Watch 并发竞争测试与历史门禁检查脚本 |
{.wide}

## 工具链与锁定版本 {#versions}

根目录构建（`v0.1.0-rc2`；依赖于 2026-10-22 在 `root-go1273-20261022` 完成依赖升级）要求以下组件版本：

| 组件 | 锁定版本 | 说明 |
| --- | --- | --- |
| Go | `1.27.3` | 静态编译网关二进制（`CGO_ENABLED=0`） |
| PostgreSQL | `18.6`（`REL_18_6`） | 编译扩展需服务端头文件（`postgresql-server-dev-18`）与 `pg_config` |
| etcd Go API 与 `clientv3` | `v3.7.2` | 使用标准 `google.golang.org/protobuf` 绑定 |
| gRPC / protobuf | `v1.84.0` / `v1.36.12` | 直接复用上游生成的 Go protobuf 代码，构建时无需运行 `protoc` |
| `pgx` | `v5.11.0` | PostgreSQL 驱动与连接池 |
| 参考服务端（仅测试） | etcd `v3.6.15`、`v3.7.2`；Kubernetes `v1.36.4`、`v1.37.1` | 在 `versions.lock.json` 中锁定，用于差分对照与存储探针测试 |
{.wide}

## 构建命令 {#build}

### 构建网关（`pgetcd`） {#build-gateway}

为当前开发机编译网关二进制：

```bash
go build -o .cache/docs-dev/pgetcd ./cmd/pgetcd
```

交叉编译可复现的 Linux 静态二进制（`v0.1.0-rc1` 与 `v0.1.0-rc2` 的压缩包在 `amd64` 与 `arm64` 上均使用此命令）：

```bash
CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -trimpath -ldflags "-s -w" -o pgetcd ./cmd/pgetcd
CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build -trimpath -ldflags "-s -w" -o pgetcd ./cmd/pgetcd
```

### 构建 PostgreSQL 扩展（`pg_etcd`） {#build-extension}

针对目标 PostgreSQL 18 安装路径编译并安装 C/PGXS 扩展：

```bash
make -C extension PG_CONFIG=/path/to/postgresql/bin/pg_config
make -C extension PG_CONFIG=/path/to/postgresql/bin/pg_config install
```

该命令会将 `lib/pg_etcd.so`、`share/extension/pg_etcd.control` 与 `share/extension/pg_etcd--0.1.0.sql` 安装到对应目录。若在干净的 Debian 13 容器（`postgres:18.6`）中构建，先安装 `build-essential` 与 `postgresql-server-dev-18`，再执行 `make -C extension`。注意在 Debian 13 上构建的二进制依赖 `glibc` 2.38+；若目标系统为 EL8/EL9、Debian 12 或 Ubuntu 22.04，请直接在目标发行版环境中编译。

## 验证命令 {#verification}

| 命令 | 验证范围 |
| --- | --- |
| `go build ./cmd/...` | 编译网关及辅助命令包 |
| `go vet ./...` | 对全部非隔离包执行静态检查（`v0.1.0-rc2`，提交 `81691bc`，为 `0` 告警） |
| `go test ./...` | 运行单元与包级测试（`v0.1.0-rc2`，提交 `81691bc`，Linux amd64，为 `5,176 PASS / 0 FAIL / 49 SKIP`；无外部夹具的集成测试会自动跳过） |
| `make -C extension PG_CONFIG=...` | 零警告编译 `pg_etcd.so` |
| `python3 tests/sql/run-p1-native.py` | 启动独立的临时 PostgreSQL 实例并执行 SQL ABI 测试套件 |
| `python3 tests/sql/run-p1-multidb.py` | 在独立临时实例上验证 8 数据库 Lease 工作进程监管与多租户隔离 |
{.wide}

> [!NOTE]
> 仓库中还包含用于审计 2026-10-08 冻结候选归档数据的 `make p0-gate`、`make p1-gate`、`make p2-gate`，以及用 `-tags pgetcd_p3` 隔离的 P3 native/cgroup 测试。对于 `v0.1.0-rcN`，请按[状态](/docs/etcd/status/#regression)页列出的精简发布回归清单执行验证。
