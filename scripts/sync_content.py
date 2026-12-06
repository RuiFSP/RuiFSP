#!/usr/bin/env python3
"""Render project and career sections in README.md and docs/index.html
from content/projects.toml and content/career.toml.

Single source of truth: the content/*.toml files (edit those, not the outputs).

Usage:
    python scripts/sync_content.py          # rewrite the marked regions in place
    python scripts/sync_content.py --check  # exit 1 if any output is stale (CI)
"""
import argparse
import difflib
import html
import json
import re
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python < 3.11
    sys.exit("Python 3.11+ required (tomllib)")

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content" / "projects.toml"
README = ROOT / "README.md"
SITE = ROOT / "docs" / "index.html"

README_START = "<!-- projects:readme:start -->"
README_END = "<!-- projects:readme:end -->"
CARDS_START = "<!-- projects:cards:start -->"
CARDS_END = "<!-- projects:cards:end -->"
META_START = "// projects:meta:start"
META_END = "// projects:meta:end"
OG_START = "<!-- projects:og:start -->"
OG_END = "<!-- projects:og:end -->"
CAREER_START = "<!-- career:cards:start -->"
CAREER_END = "<!-- career:cards:end -->"

CAREER_CONTENT = ROOT / "content" / "career.toml"

DEFAULT_REPO_URL = "https://github.com/RuiFSP/{name}"


def load_projects():
    with open(CONTENT, "rb") as f:
        data = tomllib.load(f)
    projects = data.get("project", [])
    if not projects:
        sys.exit(f"error: no [[project]] entries in {CONTENT}")
    seen = set()
    for p in projects:
        name = p.get("name")
        if not name:
            sys.exit("error: every [[project]] needs a name")
        if name in seen:
            sys.exit(f"error: duplicate project name: {name}")
        seen.add(name)
        if p.get("readme"):
            for field in ("description", "stack"):
                if not p.get(field):
                    sys.exit(f"error: {name}: readme = true requires {field}")
        if p.get("featured"):
            for field in ("site_description", "result", "language"):
                if not p.get(field):
                    sys.exit(f"error: {name}: featured = true requires {field}")
        if p.get("cv"):
            for field in ("cv_title", "cv_stack"):
                if not p.get(field):
                    sys.exit(
                        f"error: {name}: cv = true requires {field} "
                        "(repo slugs read poorly on a CV — set it explicitly)"
                    )
    return projects


def load_career():
    """Load career entries; validates that each surface has its required fields."""
    with open(CAREER_CONTENT, "rb") as f:
        data = tomllib.load(f)
    entries = data.get("entry", [])
    if not entries:
        sys.exit(f"error: no [[entry]] entries in {CAREER_CONTENT}")
    for i, e in enumerate(entries, 1):
        label = e.get("site_title") or e.get("cv_heading") or f"entry #{i}"
        if e.get("site"):
            for field in ("site_year", "site_title", "site_desc", "site_icon"):
                if not e.get(field):
                    sys.exit(f"error: career {label}: site = true requires {field}")
        if e.get("cv"):
            if not e.get("cv_heading"):
                sys.exit(f"error: career {label}: cv = true requires cv_heading")
            if not e.get("roles") and not e.get("cv_text"):
                sys.exit(f"error: career {label}: cv = true requires roles or cv_text")
        if not e.get("site") and not e.get("cv"):
            sys.exit(f"error: career {label}: entry is used nowhere (set site and/or cv)")
    return entries


def repo_url(p):
    return p.get("url") or DEFAULT_REPO_URL.format(name=p["name"])


def readme_title(p):
    return p.get("title") or p["name"]


# --- renderers ---------------------------------------------------------------

def render_readme_table(projects):
    rows = ["| Project | Description | Stack |", "|---------|-------------|-------|"]
    for p in projects:
        if not p.get("readme"):
            continue
        stack = " · ".join(p["stack"])
        rows.append(
            f"| [**{readme_title(p)}**]({repo_url(p)}) | {p['description']} | {stack} |"
        )
    return "\n".join(rows)


def render_cards(projects):
    blocks = []
    for p in projects:
        if not p.get("featured"):
            continue
        desc = html.escape(p["site_description"], quote=False)
        result = html.escape(p["result"], quote=False)
        lang = html.escape(p["language"], quote=False)
        name = html.escape(p["name"], quote=False)
        url = html.escape(repo_url(p), quote=True)
        blocks.append(
            f'          <a class="repo-card" href="{url}" target="_blank" rel="noopener noreferrer">\n'
            f"            <h3>{name}</h3>\n"
            f"            <p>{desc}</p>\n"
            f'            <p class="repo-result">{result}</p>\n'
            f'            <p class="repo-meta"><span class="repo-stars">\u2014</span>'
            f'<span class="repo-lang">{lang}</span></p>\n'
            f"          </a>"
        )
    return "\n".join(blocks)


def js_str(s):
    # json.dumps gives valid JS string literals; keep UTF-8 chars raw to match
    # the existing file style (em dashes, emoji are not escaped).
    return json.dumps(s, ensure_ascii=False)


def render_featured_meta(projects):
    featured = [p for p in projects if p.get("featured")]
    meta = ",\n".join(
        f"        {js_str(p['name'])}: {js_str(p['site_description'])}" for p in featured
    )
    results = ",\n".join(
        f"        {js_str(p['name'])}: {js_str(p['result'])}" for p in featured
    )
    return (
        "      var FEATURED_META = {\n"
        + meta
        + "\n      };\n"
        + "      var FEATURED_RESULTS = {\n"
        + results
        + "\n      };"
    )


def render_og_description(projects):
    n = sum(1 for p in projects if p.get("featured"))
    return (
        '  <meta property="og:description" content="Portfolio: '
        f"{n} production build{'s' if n != 1 else ''} "
        "(ML, data, LLM, full-stack) with metrics, live GitHub telemetry, "
        'CV download, and contact." />'
    )


def render_career_cards(entries):
    cards = []
    for e in entries:
        if not e.get("site"):
            continue
        year = html.escape(str(e["site_year"]), quote=False)
        title = html.escape(e["site_title"], quote=False)
        desc = html.escape(e["site_desc"], quote=False)
        icon = html.escape(e["site_icon"], quote=True)
        cards.append(
            '          <div class="career-card">\n'
            f'            <p class="career-year">{year}</p>\n'
            f'            <img class="career-icon" src="{icon}" alt="" />\n'
            f'            <p class="career-title">{title}</p>\n'
            f'            <p class="career-desc">{desc}</p>\n'
            "          </div>"
        )
    return "\n".join(cards)


# --- region replacement ------------------------------------------------------

def replace_region(text, start, end, body, label):
    i = text.find(start)
    j = text.find(end)
    if i == -1 or j == -1:
        sys.exit(f"error: markers for {label} not found ({start!r} / {end!r})")
    if j < i:
        sys.exit(f"error: markers for {label} are out of order")
    # Re-emit the end marker with the start marker's indentation so repeated
    # runs stay stable regardless of how the file was originally formatted.
    line_start = text.rfind("\n", 0, i) + 1
    indent = text[line_start:i] if text[line_start:i].strip() == "" else ""
    return (
        text[: i + len(start)]
        + "\n"
        + body
        + "\n"
        + indent
        + end
        + text[j + len(end):]
    )


def build_outputs(projects, career_entries):
    """Return {path: new_content} for every file we manage."""
    outputs = {}

    readme = README.read_text(encoding="utf-8")
    outputs[README] = replace_region(
        readme, README_START, README_END, render_readme_table(projects), "README table"
    )

    site = SITE.read_text(encoding="utf-8")
    site = replace_region(
        site, CARDS_START, CARDS_END, render_cards(projects), "site repo cards"
    )
    site = replace_region(
        site, META_START, META_END, render_featured_meta(projects), "site FEATURED_META"
    )
    site = replace_region(
        site, OG_START, OG_END, render_og_description(projects), "og:description"
    )
    site = replace_region(
        site, CAREER_START, CAREER_END, render_career_cards(career_entries),
        "site career cards",
    )
    outputs[SITE] = site
    return outputs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="verify outputs are up to date instead of writing")
    args = ap.parse_args()

    projects = load_projects()
    career_entries = load_career()
    outputs = build_outputs(projects, career_entries)

    stale = []
    for path, new in outputs.items():
        current = path.read_text(encoding="utf-8")
        if current == new:
            continue
        stale.append(path)
        if args.check:
            diff = difflib.unified_diff(
                current.splitlines(keepends=True),
                new.splitlines(keepends=True),
                fromfile=str(path.relative_to(ROOT)),
                tofile=f"{path.relative_to(ROOT)} (regenerated)",
            )
            sys.stderr.writelines(diff)
        else:
            path.write_text(new, encoding="utf-8")
            print(f"updated {path.relative_to(ROOT)}")

    if args.check:
        if stale:
            names = ", ".join(str(p.relative_to(ROOT)) for p in stale)
            sys.exit(
                f"error: stale generated content: {names}\n"
                "Run: python scripts/sync_content.py"
            )
        print("generated content is up to date")
    elif not stale:
        print("already up to date")


if __name__ == "__main__":
    main()
