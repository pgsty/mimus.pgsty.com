---
title: 内核补丁
description: 一个社区底座，四组上游导入与 Mimus 适配，按构建顺序排列。
weight: 20
icon: fa-solid fa-layer-group
menus:
  main:
    identifier: docs-patches
    parent: docs
    weight: 20
    params:
      icon: fa-solid fa-layer-group
aliases:
- "/docs/kernel/"
---

先读[底座](/zh/docs/patches/base/)，确认 PostgreSQL 版本和数据目录记录的能力要求。之后每组分两层，前一层引入上游改动，后一层完成与已有内核及配套扩展的整合。构建到 401 即包含全部四组，部署时可仅用原生 PG，或按实例启用一种兼容协议。TDE 与 Spock 分别提供存储加密和复制。
