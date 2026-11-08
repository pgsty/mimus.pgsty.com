---
title: "Tutorials"
description: "Use pgetcd from etcdctl and from a Go client."
weight: 20
icon: fa-solid fa-graduation-cap
---

These tutorials run against a development tenant and write keys under the `/tutorial/` prefix. Reserve `/tutorial/` for these exercises.

1. Complete [Quick start](/docs/etcd/quickstart/) first if you do not have a running tenant, and keep the endpoint address and tenant client certificates ready.
2. Follow [Use etcdctl](/docs/etcd/tutorial/etcdctl/) to read and write keys, watch prefix changes from a snapshot revision, and attach or revoke a Lease.
3. Follow [Use the Go client](/docs/etcd/tutorial/go-client/) to execute a conditional `Txn` and watch a key from a known revision with `clientv3`.
{.steps}

For the full list of supported RPCs and limits, see [Compatibility](/docs/etcd/compatibility/).
