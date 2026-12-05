---
title: Kernel Patches
description: One community base and four pairs of upstream imports and Mimus adaptations, in build order.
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

Start at [Base](/docs/patches/base/) for the PostgreSQL version and the data directory’s feature requirements. Then follow the pairs in order. The first layer of each pair carries selected upstream changes. The second integrates them with the preceding layers and the matching extension. A server built through 401 contains all four groups. Use native PostgreSQL alone or enable one compatibility listener per instance. TDE and Spock serve storage and replication independently.
