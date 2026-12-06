#!/usr/bin/env python3
"""Fetch public GitHub stats nightly -> docs/data.json (no token, stdlib only).

Avoids unauthenticated rate-limit hits on every page load.
Site JS prefers ./data.json and falls back to live API.

Failure policy: if the API is unreachable but a previous data.json exists,
keep it and exit 0 (the nightly run stays green; the site serves the last
known snapshot). Only fail when there is no usable snapshot at all.
"""
import json
import os
import sys
import urllib.request

USER = os.environ.get("GITHUB_USER", "RuiFSP")
OUT = os.path.join(os.path.dirname(__file__), "..", "docs", "data.json")

def get(url):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "RuiFSP-portfolio-stats",
    })
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)

def try_get(url, default, label):
    """Non-fatal fetch: log and return the default instead of raising."""
    try:
        return get(url)
    except Exception as e:
        print(f"warning: {label} failed ({e}); using {default!r}")
        return default

def main():
    user = try_get(f"https://api.github.com/users/{USER}", {}, "user profile")
    repos = try_get(f"https://api.github.com/users/{USER}/repos?per_page=100", None, "repos list")

    if repos is None:
        # No repo data at all: keep the previous snapshot if there is one.
        if os.path.exists(OUT):
            print(f"repos fetch failed; keeping existing {OUT}")
            return 0
        print("error: repos fetch failed and no previous snapshot exists", file=sys.stderr)
        return 1

    # search API is rate-limit sensitive; tolerate failure
    prs = try_get(f"https://api.github.com/search/issues?q=type:pr+author:{USER}",
                  {"total_count": 0}, "PR search")
    issues = try_get(f"https://api.github.com/search/issues?q=type:issue+author:{USER}",
                     {"total_count": 0}, "issue search")

    # Recent events for the site's activity feed. The site prefers this
    # snapshot over the live events API so fresh browsers (CI runners,
    # corporate NAT) never hit the unauthenticated rate limit — Chrome
    # logs the 403 as a console error even when JS catches it.
    events = try_get(f"https://api.github.com/users/{USER}/events/public?per_page=8",
                     None, "events feed")
    if events is None:
        # Failed: keep the previous snapshot's events instead of emptying
        # the feed (same policy as the rest of the snapshot).
        events = []
        if os.path.exists(OUT):
            try:
                with open(OUT, encoding="utf-8") as f:
                    events = json.load(f).get("events", []) or []
                print(f"events fetch failed; kept {len(events)} previous events")
            except Exception as e:
                print(f"warning: could not reuse previous events ({e})")
    events = events[:6]

    slim_repos = [{
        "name": r.get("name"),
        "html_url": r.get("html_url"),
        "description": r.get("description"),
        "stargazers_count": r.get("stargazers_count", 0),
        "forks_count": r.get("forks_count", 0),
        "language": r.get("language"),
        "fork": r.get("fork", False),
        "pushed_at": r.get("pushed_at"),
        "size": r.get("size", 0),
    } for r in repos]

    data = {
        "user": {"login": user.get("login"), "followers": user.get("followers", 0)},
        "repos": slim_repos,
        "prs_total": prs.get("total_count", 0),
        "issues_total": issues.get("total_count", 0),
        "events": events,
    }
    # Note: no timestamp field on purpose. update-stats.yml only opens a PR
    # when docs/data.json actually changes; a fetched_at that ticks every run
    # would make it PR nightly regardless.

    # Atomic write so a crash mid-write can never truncate data.json.
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, OUT)
    print(f"Wrote {OUT}: {len(slim_repos)} repos, prs={data['prs_total']}, issues={data['issues_total']}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
