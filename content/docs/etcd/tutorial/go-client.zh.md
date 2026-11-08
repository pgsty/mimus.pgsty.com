---
title: "使用 Go 客户端"
description: "用租户证书连接 clientv3，执行事务与 Watch。"
weight: 20
icon: fa-brands fa-golang
---

本例使用官方 `go.etcd.io/etcd/client/v3`（`pgetcd` 的 `go.mod` 固定为 `v3.7.2`）通过双向 TLS 连接开发租户，在 `/tutorial/go-client` 上执行条件 `Txn`，并从 `Header.Revision + 1` 开始订阅后续写入。

运行前请先按[使用 etcdctl](/docs/etcd/tutorial/etcdctl/#connect) 设置 `ETCDCTL_*` 环境变量。

## 编写程序 {#code}

在 `pgetcd` 仓库下创建 `.cache/tutorial-client/main.go`（`.cache/` 已由 Git 忽略）：

```go
package main

import (
	"context"
	"crypto/tls"
	"crypto/x509"
	"errors"
	"fmt"
	"os"
	"time"

	clientv3 "go.etcd.io/etcd/client/v3"
)

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

func run() error {
	if len(os.Args) != 5 {
		return errors.New("usage: client <endpoint> <server-ca> <client-cert> <client-key>")
	}
	ca, err := os.ReadFile(os.Args[2])
	if err != nil {
		return err
	}
	roots := x509.NewCertPool()
	if !roots.AppendCertsFromPEM(ca) {
		return errors.New("invalid server CA")
	}
	cert, err := tls.LoadX509KeyPair(os.Args[3], os.Args[4])
	if err != nil {
		return err
	}
	client, err := clientv3.New(clientv3.Config{
		Endpoints:   []string{os.Args[1]},
		DialTimeout: 5 * time.Second,
		TLS: &tls.Config{
			MinVersion:   tls.VersionTLS12,
			RootCAs:      roots,
			Certificates: []tls.Certificate{cert},
		},
	})
	if err != nil {
		return err
	}
	defer client.Close()

	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	const key = "/tutorial/go-client"
	initial, err := client.Txn(ctx).
		If(clientv3.Compare(clientv3.Version(key), "=", 0)).
		Then(clientv3.OpPut(key, "hello")).
		Else(clientv3.OpGet(key)).
		Commit()
	if err != nil {
		return fmt.Errorf("initial transaction: %w", err)
	}
	fmt.Printf("created=%t revision=%d\n", initial.Succeeded, initial.Header.Revision)

	changes := client.Watch(ctx, key, clientv3.WithRev(initial.Header.Revision+1))
	written, err := client.Put(ctx, key, "updated")
	if err != nil {
		return fmt.Errorf("put: %w", err)
	}
	for response := range changes {
		if err := response.Err(); err != nil {
			return fmt.Errorf("watch: %w", err)
		}
		for _, event := range response.Events {
			if event.Kv.ModRevision == written.Header.Revision {
				fmt.Printf("%s %s=%s revision=%d\n",
					event.Type, event.Kv.Key, event.Kv.Value, event.Kv.ModRevision)
				return nil
			}
		}
	}
	if err := ctx.Err(); err != nil {
		return err
	}
	return errors.New("watch closed before the write was observed")
}
```

## 运行程序 {#run}

在 `pgetcd` 仓库根目录执行：

```bash
go run ./.cache/tutorial-client \
  "$ETCDCTL_ENDPOINTS" "$ETCDCTL_CACERT" "$ETCDCTL_CERT" "$ETCDCTL_KEY"
```

`ETCDCTL_ENDPOINTS` 中只传入一个端点 URL。首次运行会打印 `created=true`，随后打印值为 `updated` 的 `PUT` 事件；由于键的 `Version` 已不再为 `0`，再次运行会打印 `created=false`。

Watch 从 `initial.Header.Revision + 1` 启动可以消除注册竞争：即使 `Put` 在 Watch 流完成注册前就已经提交，`pg_etcd` 仍会从历史表中回放 `initial.Header.Revision + 1` 及其后的事件。

所有操作共用 15 秒超时上下文。如果写入超时或提交结果未知，不要盲目重放非幂等写入，应先[检查写入是否已经提交](/docs/etcd/operations/troubleshooting/#unknown-commit)。

## 清理与生产注意事项 {#next}

练习结束后删除示例键：

```bash
etcdctl del /tutorial/go-client
```

在生产环境编写 `clientv3` 消费端时：

- 处理完某个修订号的全部事件后，再持久化消费端的续读修订号。
- 若 Watch 响应携带 `CompactRevision > 0`（`ErrCompacted`），重新执行一次 `Get` 快照，并从新的 `Header.Revision + 1` 重建 Watch。
- 若启用了流式分片（fragmentation），必须等到 `More == false` 后才能将该修订视为完整修订。

Watch 追尾与租约生命周期的更多细节见[Watch、租约与历史](/docs/etcd/architecture/watch-lease/)。
