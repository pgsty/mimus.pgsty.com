---
title: "使用 etcdctl"
description: "通过双向 TLS 用 etcdctl 写入、读取、监视键并使用租约。"
weight: 10
icon: fa-solid fa-terminal
---

本练习演示写入键、从快照修订号开始订阅变更，以及通过撤销租约删除键。运行前需准备好已启动的开发租户（见[快速上手](/docs/etcd/quickstart/)）、`etcdctl` `3.6.15`（或 `3.7.2`）与 `jq`，并将 `/tutorial/` 前缀留给本练习使用。

## 配置客户端 {#connect}

在每个终端中设置以下环境变量，将端点地址与证书路径替换为租户的实际路径：

```bash
export ETCDCTL_API=3
export ETCDCTL_ENDPOINTS=https://pgetcd.example.test:2379
export ETCDCTL_CACERT=/path/to/server-ca.crt
export ETCDCTL_CERT=/path/to/tenant-client.crt
export ETCDCTL_KEY=/path/to/tenant-client.key
export ETCDCTL_DIAL_TIMEOUT=5s
export ETCDCTL_COMMAND_TIMEOUT=10s

etcdctl version
etcdctl endpoint status --write-out=table
```

端点主机名或 IP 必须与网关服务端证书（`server.crt`）匹配，客户端证书（`tenant-client.crt`）必须包含该租户的 URI SAN（`spiffe://pgetcd/tenant/demo`）。`ETCDCTL_CACERT` 指向签发网关服务端证书的 CA。

`etcdctl endpoint status` 会输出租户的逻辑成员 ID、当前修订号、对外声明版本（`3.6.0`）以及 PostgreSQL 关系表大小。从 `v0.1.0-rc2` 起，`etcdctl endpoint health` 会显示 healthy；在 `v0.1.0-rc1` 上它会失败，因为当时 `Maintenance.Alarm` 尚未实现。若命令报错，见[故障排查](/docs/etcd/operations/troubleshooting/)。

## 读写键值 {#kv}

在 `/tutorial/` 下写入并读取一个键：

```bash
etcdctl put /tutorial/hello world
etcdctl get /tutorial/hello
etcdctl get /tutorial/ --prefix --write-out=json
```

第一条命令返回 `OK`，第二条打印键名与 `world`。JSON 输出包含 `header.revision` 以及键的 `create_revision`、`mod_revision` 和 `version`（JSON 中的键和值均为 base64 编码）。

再次写入相同的值：

```bash
etcdctl put /tutorial/hello world
etcdctl get /tutorial/hello --write-out=json
```

即使值没有变化，`version` 与 `mod_revision` 依然递增。不要在脚本中写死修订号数值；同一租户内的其他写入或租约过期也会推进修订号。

## 先读取快照，再订阅 {#watch}

在第一个终端中读取前缀快照，并从 `header.revision + 1` 开始启动 Watch：

```bash
TUTORIAL_SNAPSHOT=$(etcdctl get /tutorial/ --prefix --write-out=json)
printf '%s\n' "$TUTORIAL_SNAPSHOT" | jq .
TUTORIAL_START=$(printf '%s\n' "$TUTORIAL_SNAPSHOT" | jq '.header.revision + 1')
etcdctl --command-timeout=0s watch /tutorial/ --prefix --prev-kv --rev="$TUTORIAL_START"
```

在第二个终端中使用相同的 `ETCDCTL_*` 变量，更新并删除该键：

```bash
etcdctl put /tutorial/hello updated
etcdctl del /tutorial/hello
```

第一个终端会依次打印带原值（`--prev-kv`）的 `PUT` 与 `DELETE` 事件。显式传入 `--rev="$TUTORIAL_START"` 后，只要该修订尚未被逻辑压缩，快照读取与 Watch 注册之间提交的变更也会完整送达。

按 `Ctrl-C` 停止 Watch。若请求的起始修订号已被压缩，重新读取一次 `get` 快照再启动新的 Watch。关于 Watch 流数与缓冲限制，见[故障排查——容量限制](/docs/etcd/operations/troubleshooting/#capacity)。

> [!NOTE]
> `jq` 使用 IEEE 754 双精度浮点数。生产应用中若修订号可能超过 $2^{53} - 1$，应使用保留 64 位整数的客户端计算 `revision + 1`，参见[使用 Go 客户端](/docs/etcd/tutorial/go-client/)。

## 绑定并撤销租约 {#lease}

申请一个 30 秒租约：

```bash
etcdctl lease grant 30
```

复制返回结果中的十六进制租约 ID，并将 `/tutorial/leased` 绑定到该租约：

```bash
TUTORIAL_LEASE=0123456789abcdef
etcdctl put /tutorial/leased temporary --lease="$TUTORIAL_LEASE"
etcdctl lease timetolive "$TUTORIAL_LEASE" --keys
etcdctl lease revoke "$TUTORIAL_LEASE"
etcdctl get /tutorial/leased
```

撤销租约会在同一个 PostgreSQL 事务内原子删除 `/tutorial/leased`，因此最后一条 `get` 不返回任何结果。

若要持续续期，可申请新租约后运行 `etcdctl --command-timeout=0s lease keep-alive <lease-id>`。PostgreSQL 重启后的租约恢复机制见[Watch、租约与历史](/docs/etcd/architecture/watch-lease/#worker)。

## 清理 {#cleanup}

删除 `/tutorial/` 下剩余的键：

```bash
etcdctl del /tutorial/ --prefix
```

条件事务示例请继续阅读[使用 Go 客户端](/docs/etcd/tutorial/go-client/)。
