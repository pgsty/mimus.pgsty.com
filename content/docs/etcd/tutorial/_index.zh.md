---
title: "教程"
description: "通过 etcdctl 与 Go 客户端使用 pgetcd。"
weight: 20
icon: fa-solid fa-graduation-cap
---

本组教程访问已运行的开发租户，并读写 `/tutorial/` 前缀下的键。练习期间请将该前缀留给教程使用。

1. 若尚未准备开发租户，先按[快速上手](/docs/etcd/quickstart/)启动租户，并准备好访问端点与租户客户端证书。
2. 阅读[使用 etcdctl](/docs/etcd/tutorial/etcdctl/)，完成键值读写、基于快照修订号的 Watch 订阅，以及租约绑定与撤销。
3. 阅读[使用 Go 客户端](/docs/etcd/tutorial/go-client/)，使用官方 `clientv3` 执行条件 `Txn` 并从指定修订号开始订阅变更。
{.steps}

支持的 RPC 与资源限制见[兼容性](/docs/etcd/compatibility/)。
