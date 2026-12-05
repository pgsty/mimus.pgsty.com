# Mimus documentation

This repository contains the English and Simplified Chinese manuals for the Mimus PostgreSQL kernel and its companion extensions. Start with the [English manual](https://mimus.pgsty.com/docs/intro/) or the [中文手册](https://mimus.pgsty.com/zh/docs/intro/).

## Build locally

Use Hugo Extended, Go and Python 3. The site pins its Oink theme in [go.mod](go.mod).

```sh
make serve   # preview at http://127.0.0.1:1340/
make build   # write the production site to public/
make check   # build and check bilingual pages, links, anchors and imported assets
```

Edit both languages together under `content/`. The [license and attribution page](content/license.md) lists the terms for original material, translations and imported manuals.
