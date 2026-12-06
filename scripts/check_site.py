#!/usr/bin/env python3
"""Site checks for mimus.pgsty.com (site extension, not an OINK feature).

    python3 scripts/check_site.py --public <build dir>

Errors exit 1. Checks:
  1. every content page has its language peer (page.md <-> page.zh.md) with the same weight,
     draft state and explicit heading IDs, and a non-empty description;
  2. no stray space between two CJK characters in Chinese content and data;
  3. no private material or local paths in content/ and data/;
  4. no links to companion sites that are not live;
  5. every internal link and #anchor in the built HTML resolves;
  6. every page and asset listed in the PG.CENTER import records is present;
  7. each language's navigation and full-text manual agree on the published chapters.
Drafts are reported, not failed.
"""
import argparse
import hashlib
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
DATA = ROOT / "data"
BASE_HOST = "mimus.pgsty.com"

PRIVATE = [
    (re.compile(r"\b(?:IDEA|SPEC|ADR|QS|RISK)-[0-9]+\b", re.ASCII), "internal record identifier"),
    (re.compile(r"/Users/|/private/tmp|~/pgsty"), "local path"),
    (re.compile(r"\b(records|archives|private-handoffs|\.work|evidence|research_notes)/"), "private directory"),
    (re.compile(r"HANDOFF|RESUME_PROMPT|CONTINUE-PROMPT|NEXT_SESSION"), "handoff or prompt file"),
    (re.compile(r"gateway(-tls)?-env\.sh"), "environment script"),
    (re.compile(r"(?i)(secret_?key|password)\s*[:=]\s*['\"]?[A-Za-z0-9/+]{12,}"), "credential-like value"),
]
NOT_LIVE = re.compile(r"https?://(pgredis|pgetcd|pgsilo|pgtde|bablefish|oriole)\.pgsty\.com")
CJK = r"㐀-䶿一-鿿　-〿＀-￯"
CJK_SPACE = re.compile(rf"[{CJK}] +[{CJK}]")
HEADING_ID = re.compile(r"^#{2,6} .*\{#([A-Za-z0-9_-]+)\}\s*$", re.M)
FENCE = re.compile(r"^(```|~~~).*?^\1", re.M | re.S)

errors, notes = [], []


def front_matter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    fm = {}
    if m:
        for line in m.group(1).splitlines():
            km = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
            if km:
                fm[km.group(1)] = km.group(2).strip().strip('"').strip("'")
    return fm, (text[m.end():] if m else text)


def check_pairs():
    drafts = {}
    for en in sorted(CONTENT.rglob("*.md")):
        if en.name.endswith(".zh.md"):
            continue
        zh = en.with_name(en.name[:-3] + ".zh.md")
        rel = en.relative_to(ROOT)
        if not zh.exists():
            errors.append(f"{rel}: missing Chinese peer {zh.name}")
            continue
        fe, be = front_matter(en.read_text(encoding="utf-8"))
        fz, bz = front_matter(zh.read_text(encoding="utf-8"))
        for key in ("weight", "draft", "date"):
            if fe.get(key) != fz.get(key):
                errors.append(f"{rel}: {key} differs from peer ({fe.get(key)!r} vs {fz.get(key)!r})")
        for lang, fm in (("en", fe), ("zh", fz)):
            if not fm.get("description"):
                errors.append(f"{rel} [{lang}]: missing description")
        ide = HEADING_ID.findall(FENCE.sub("", be))
        idz = HEADING_ID.findall(FENCE.sub("", bz))
        if ide != idz:
            errors.append(f"{rel}: heading IDs differ from peer: {ide} vs {idz}")
        if fe.get("draft") == "true":
            section = rel.parts[2] if len(rel.parts) > 3 else rel.parts[1]
            drafts[section] = drafts.get(section, 0) + 1
    for zh in sorted(CONTENT.rglob("*.zh.md")):
        en = zh.with_name(zh.name[:-6] + ".md")
        if not en.exists():
            errors.append(f"{zh.relative_to(ROOT)}: missing English peer {en.name}")
    if drafts:
        total = sum(drafts.values())
        notes.append(f"{total} draft page pairs remain: "
                     + ", ".join(f"{k} {v}" for k, v in sorted(drafts.items())))


def check_text():
    files = list(CONTENT.rglob("*.md")) + list(DATA.rglob("*.yaml")) + list(DATA.rglob("*.json"))
    for f in files:
        text = f.read_text(encoding="utf-8")
        rel = f.relative_to(ROOT)
        body = FENCE.sub("", text)
        for rx, label in PRIVATE:
            for m in rx.finditer(body):
                errors.append(f"{rel}: {label}: {m.group(0)!r}")
        for m in NOT_LIVE.finditer(text):
            errors.append(f"{rel}: link to a companion site that is not live: {m.group(0)}")
        if f.name.endswith(".zh.md") or f.stem == "zh":
            for m in CJK_SPACE.finditer(body):
                errors.append(f"{rel}: stray space between CJK characters: {m.group(0)!r}")


def check_imports(public):
    for component, section in (("percona", "tde"), ("pgedge", "spock")):
        section_path = Path("docs", section, "upstream")
        assets = ROOT / "static" / section_path / "assets"
        record = assets / "pgcenter-import.json"
        if not record.is_file():
            errors.append(f"{record.relative_to(ROOT)}: missing import record")
            continue
        manifest = json.loads(record.read_text(encoding="utf-8"))
        for page in manifest["pages"]:
            source = Path(page["target"]).relative_to(Path("content") / component)
            if not (CONTENT / section_path / source).is_file():
                errors.append(f"{section_path / source}: missing imported page")
            if public:
                lang = "zh" if page["language"] == "zh" else ""
                route = Path(page["route"]).relative_to(Path("/") / lang / component)
                if not (public / lang / section_path / route / "index.html").is_file():
                    errors.append(f"{section_path / source}: missing published page")
        for asset in manifest["assets"]:
            name = Path(asset["target"]).relative_to(Path("static") / component / "assets")
            file = assets / name
            if not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest() != asset["sha256"]:
                errors.append(f"{file.relative_to(ROOT)}: differs from the imported asset")


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.hrefs = set(), []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if a.get("name"):
            self.ids.add(a["name"])
        if tag == "a" and a.get("href"):
            self.hrefs.append(a["href"])


def check_links(public: Path):
    pages = {}
    for html in public.rglob("*.html"):
        p = Links()
        p.feed(html.read_text(encoding="utf-8", errors="replace"))
        pages[html] = p

    def target(path):
        f = public / path.lstrip("/")
        if path.endswith("/") or f.is_dir():
            f = f / "index.html"
        return f if f.exists() else None

    broken = set()
    for html, p in pages.items():
        base = "/" + html.relative_to(public).as_posix()
        for href in p.hrefs:
            u = urlparse(href)
            if u.scheme and u.scheme not in ("https", "http"):
                continue
            if u.netloc and u.netloc != BASE_HOST:
                continue
            if not u.path and u.fragment:
                if unquote(u.fragment) not in p.ids:
                    broken.add((html.relative_to(public).as_posix(), href))
                continue
            path = u.path if u.path.startswith("/") else urlparse(urljoin(base, href)).path
            t = target(unquote(path))
            if t is None:
                broken.add((html.relative_to(public).as_posix(), href))
            elif u.fragment and t.suffix == ".html":
                tp = pages.get(t)
                if tp and unquote(u.fragment) not in tp.ids:
                    broken.add((html.relative_to(public).as_posix(), href))
    for src, href in sorted(broken):
        errors.append(f"public/{src}: broken link {href}")


def check_reader_indexes(public: Path):
    """The public manual has paired slugs and exports every chapter in both languages."""
    ids_by_language = {}
    for lang, prefix in (("en", ""), ("zh", "/zh")):
        root = public / prefix.lstrip("/")
        nav, llms, bundle = (root / name for name in ("navigation.json", "llms.txt", "docs/llms-full.txt"))
        missing = [file for file in (nav, llms, bundle) if not file.is_file()]
        if missing:
            errors.extend(f"{file}: missing reader index" for file in missing)
            continue
        tree = json.loads(nav.read_text(encoding="utf-8"))
        if tree["language"] != lang:
            errors.append(f"{nav}: expected language {lang}")
        ids, chapters = set(), set()
        pending = [tree["root"]]
        while pending:
            page = pending.pop()
            slug = page["id"]
            ids.add(slug)
            url = f"https://{BASE_HOST}{prefix}{slug}"
            if page["url"] != url or page.get("markdown") != url + "index.md":
                errors.append(f"{nav}: incorrect HTML or Markdown address for {slug}")
            if not (root / slug.lstrip("/") / "index.md").is_file():
                errors.append(f"{nav}: missing Markdown for {slug}")
            if slug.startswith("/docs/"):
                chapters.add(url + "index.md")
            pending.extend(page.get("children", []))
        sources = re.findall(r"^Source: (https?://\S+)$", bundle.read_text(encoding="utf-8"), re.M)
        if set(sources) != chapters or len(sources) != len(chapters):
            errors.append(f"{bundle}: full-text sources differ from the manual navigation")
        index = llms.read_text(encoding="utf-8")
        for file in (nav, bundle):
            if f"https://{BASE_HOST}/{file.relative_to(public).as_posix()}" not in index:
                errors.append(f"{llms}: missing link to {file.name}")
        ids_by_language[lang] = ids
    if len(ids_by_language) == 2 and ids_by_language["en"] != ids_by_language["zh"]:
        unpaired = ids_by_language["en"] ^ ids_by_language["zh"]
        errors.append(f"navigation.json: unpaired page IDs: {sorted(unpaired)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--public", type=Path, help="built site directory (skip link checks if absent)")
    args = ap.parse_args()
    if not (CONTENT / "docs" / "_index.md").is_file():
        ap.error(f"missing Docs source under {CONTENT}")
    print(f"Checking {CONTENT} and {args.public or DATA}")
    check_pairs()
    check_text()
    check_imports(args.public)
    if args.public:
        if not (args.public / "index.html").exists():
            errors.append(f"{args.public}: no index.html; build first")
        else:
            check_links(args.public)
            check_reader_indexes(args.public)
    for n in notes:
        print("note:", n)
    for e in errors:
        print("error:", e)
    print(f"check_site: {len(errors)} error(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
