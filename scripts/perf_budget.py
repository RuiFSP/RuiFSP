#!/usr/bin/env python3
"""Perf budget check — fails CI when the site grows past agreed limits.

Limits exist to keep the portfolio fast for recruiters on mediocre
connections; tighten them, don't loosen them, unless there is a reason
written down in a commit message.

Usage:
    python scripts/perf_budget.py          # check budgets, exit 1 on breach
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

# (label, path, limit_bytes)
BUDGETS = [
    ("index.html", DOCS / "index.html", 200 * 1024),
    ("BGM audio", DOCS / "assets" / "audio" / "the_mountain-final-scene-186304.mp3", 1024 * 1024),
    ("self-hosted fonts (total)", None, 120 * 1024),  # special-cased below
    ("docs/ total", None, 2 * 1024 * 1024),           # special-cased below
]

# Third-party origins that must not be requested on first load.
# The GitHub API calls at runtime are intentional and allowed.
FORBIDDEN_SNIPPETS = [
    "fonts.googleapis.com",
    "fonts.gstatic.com",
]


def folder_size(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def main() -> int:
    failures = []

    index = DOCS / "index.html"
    fonts_dir = DOCS / "assets" / "fonts"

    measured = {
        "index.html": index.stat().st_size if index.exists() else 0,
        "BGM audio": (
            (DOCS / "assets" / "audio" / "the_mountain-final-scene-186304.mp3").stat().st_size
            if (DOCS / "assets" / "audio" / "the_mountain-final-scene-186304.mp3").exists()
            else 0
        ),
        "self-hosted fonts (total)": folder_size(fonts_dir) if fonts_dir.exists() else 0,
        "docs/ total": folder_size(DOCS),
    }

    print("Perf budget:")
    for label, _path, limit in BUDGETS:
        size = measured[label]
        status = "ok" if size <= limit else "OVER"
        print(f"  [{status:>4}] {label}: {size / 1024:.1f} KB (limit {limit / 1024:.0f} KB)")
        if size > limit:
            failures.append(f"{label} is {size / 1024:.1f} KB, limit {limit / 1024:.0f} KB")

    if index.exists():
        html = index.read_text(encoding="utf-8")
        for snippet in FORBIDDEN_SNIPPETS:
            if snippet in html:
                failures.append(f"third-party reference in index.html: {snippet}")

    if failures:
        print("\nPerf budget FAILED:", file=sys.stderr)
        for f in failures:
            print(f"  - {f}", file=sys.stderr)
        return 1
    print("\nPerf budget passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
