# Mimus documentation site (`~/mimus/docs`)

Scope: this repository (`~/mimus/docs`, published at `https://mimus.pgsty.com/`). User instructions and workspace rules in `../AGENTS.md` take precedence.

## Mission

Public bilingual (English and Simplified Chinese) documentation for **PGSTY MIMUS** (`19.0.1`) on **PostgreSQL 19.0**: session wire protocols (`PostgreSQL`, `MySQL` via OpenHalo / `pg_mysql`, `MSSQL` via `Babelfish`), service wire gateways (`MongoDB` via `DocumentDB`, `Redis` via `pgredis`, `etcd` via `pgetcd`, `S3` via `pgsilo`, plus `Kafka` exploration), transparent encryption (`PG TDE`), multi-master logical replication (`pgEdge` / `Spock`), and native extensions.

## Build baseline (OINK v1.9.0)

- Theme: `github.com/pgsty/oink v1.9.0` pinned in `go.mod` / `go.sum`; Hugo ≥ 0.170 (plain CSS, no Node, npm, or Sass compiler); Go 1.27+; Python 3.
- Never pass `--panicOnWarning` or set `HUGO_PANICONWARNING`. Read every build warning.
- `make serve` previews on `http://127.0.0.1:1340/`; `make check` is the verification gate.

## Repository layout

```text
hugo.yaml                        site configuration, native versions, menus, command palette
data/home/{en,zh}.yaml           home page sections (OINK Landing registry)
data/footer/{en,zh}.yaml         fat footer columns (shown on the home page)
data/upstreams.yaml              upstream provenance definitions for imported manuals
data/licenses.yaml               custom SPDX license mappings
assets/css/project.css           plain CSS scoped to .mimus-* classes (site extension)
assets/icons/logo.svg            site mark
static/images/hero-*.svg         light/dark EN/ZH hub-and-spoke Hero diagrams
static/images/arch-*.svg         light/dark EN/ZH 9-layer kernel diagrams (in docs)
scripts/hero_diagram.py          SVG generator for static/images/hero-*.svg (site extension)
scripts/arch_diagram.py          SVG generator for static/images/arch-*.svg (site extension)
scripts/check_site.py            bilingual, link, privacy, asset and LLM-index checks (site extension)
layouts/alias.html               relative-URI alias redirect preserving query and fragment (site extension)
content/
  _index{,.zh}.md                home page metadata (footer_style: fat)
  docs/                          v19.0.1 manual (LLMSFULL enabled on root)
    tutorials/                   Quadrant 1: step-by-step hands-on labs
    guides/                      Quadrant 2: operational how-to playbooks
    concepts/                    Quadrant 3: architecture, hooks vs gateways, boundaries
    reference/                   Quadrant 4: protocol matrix, GUCs, verification, patches/
    tde/                         PG TDE guides + upstream/ Percona 2.3.0 self-root manual
    spock/                       pgEdge guides + upstream/ pgEdge self-root manuals
    mysql/                       MySQL (pg_mysql 1.0) manual + _content.gotmpl redirects
    mssql/                       MSSQL (Babelfish) TDS and T-SQL manual
    mongo/                       MongoDB (DocumentDB) manual
    redis/ etcd/ s3/             Service gateway self-root manuals (pgredis, pgetcd, pgsilo)
    kafka/                       Kafka protocol exploration notes
  release/                       version_shared release notes (layout: releases)
  blog/                          version_shared historical design and research articles
  license{,.zh}.md               version_shared site license and upstream attributions
```

## Hard rules

- **Bilingual parity**: English at `/`, Simplified Chinese at `/zh/`. Every `page.md` has a paired `page.zh.md` with identical `weight`, `draft`, `date`, and explicit `{#id}` heading anchors in the same order. Never mix languages or leave stray spaces between CJK characters.
- **Accuracy**: Bind every figure, test count, and digest to its verified build, commit/tree, platform, and date. Keep limitations and exclusions (`Citus`, `TimescaleDB`, `OrioleDB`, external `pg_repack`, single compatibility listener per instance, encrypted-WAL replication limits, T-SQL temporary heap plaintext) explicit. Never link to non-live companion domains.
- **Privacy**: Never include internal `IDEA-*` / `SPEC-*` / `ADR-*` / `QS-*` / `RISK-*` identifiers, local filesystem paths, handoff prompts, or credentials in public content or data.
- **OINK native first**: Use `> [!NOTE]` / `> [!DETAILS]` callouts, `{.steps}`, `{.cards}`, `{.fields}`, fenced tabs, and `data/home/<lang>.yaml` sections before adding custom HTML or CSS.

## Verification gate

```sh
make check
python3 ~/pgsty/oink/bin/check-output-security.py --public /tmp/mimus-site-check --base-url https://mimus.pgsty.com/
python3 ~/pgsty/oink/bin/check-version-links.py --public /tmp/mimus-site-check --base-url https://mimus.pgsty.com/
```
