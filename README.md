# Mimus documentation

This repository contains the English and Simplified Chinese manuals for **PGSTY MIMUS** on PostgreSQL 19.0 and its wire-protocol, storage and replication extensions. The current edition is `v19.0.1`. The candidate notes identify the public source commits, tested platforms and pending release artifacts. [English manual](content/docs/_index.md) · [中文手册](content/docs/_index.zh.md) · [19.0.1 candidate notes](content/release/19.0.1.md)

## Build locally

The verified toolchain uses Hugo 0.171.0, Go 1.27.4 and Python 3, with plain CSS and no Node or Sass dependency. The site pins OINK `v1.9.1` in [go.mod](go.mod).

```sh
make serve   # preview at http://127.0.0.1:1340/
make build   # write the production site to public/
make check   # build and check bilingual pages, links, anchors and imported assets
```

Landing sections live in `data/home/{en,zh}.yaml`, footer columns in `data/footer/{en,zh}.yaml`, and bilingual manuals under `content/docs/` organized around four quadrants (`tutorials/`, `guides/`, `concepts/`, `reference/`) plus dedicated capability and wire-protocol manuals (`tde/`, `spock/`, `mysql/`, `mssql/`, `mongo/`, `redis/`, `etcd/`, `s3/`, `kafka/`). Regenerate the homepage Hero SVGs with `python3 scripts/hero_diagram.py` and the 9-layer kernel SVGs with `python3 scripts/arch_diagram.py`.

Each language publishes `navigation.json`, `llms.txt` and the full manual bundle at `docs/llms-full.txt`. Keep redirects for existing bookmarks, including the MySQL section anchors mapped in `content/docs/mysql/_content.gotmpl`. [License and attribution](content/license.md)
