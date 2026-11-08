# mimus.pgsty.com

Documentation site for **Mimus**, a PostgreSQL 18 base that speaks MySQL, SQL Server, MongoDB, Redis, etcd and S3
protocols on the same data. English at `/`, Simplified Chinese at `/zh/`. Built with Hugo Extended and the
[OINK](https://oink.pgsty.com/) theme v1.5.1. Not deployed yet.

## Preview and build

Requirements: Hugo Extended ≥ 0.168.0, Go ≥ 1.27.3, Python 3 (checks only).

```bash
make serve       # http://127.0.0.1:1340/, pinned OINK v1.5.1
make drafts      # same, including draft placeholders waiting for migration
make build       # production files in ignored public/
make check       # strict build to a temp dir + bin/check_site.py
```

All targets disable Go workspaces and module replacements, except `make dev`, which previews a sibling `../oink`
checkout for theme development.

## Layout

- `content/docs/intro/`, `content/docs/kernel/`: positioning, architecture, scope, status, roadmap, kernel.
- `content/docs/<protocol>/`: `mysql`, `mssql`, `mongo`, `redis`, `etcd`, `s3`, `kafka`; each is its own sidebar
  root with its own accent colour.
- `content/blog/`, `content/about/`.
- `data/home/`, `data/footer/`: landing and footer data per language.
- `bin/arch_diagram.py`: generates `static/images/arch-*.svg`. `bin/check_site.py`: site checks.
- `plan/`: migration plan, source inventories and agent prompts. Not published.

Read `AGENTS.md` before editing content.
