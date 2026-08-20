#!/usr/bin/env python3
"""Regenerate the auto-updated sections of the profile README.

Reads the GitHub API and rewrites the content between marker comments:
    <!-- projects starts --> ... <!-- projects ends -->
    <!-- activity starts --> ... <!-- activity ends -->

No third-party dependencies. Run with:
    python scripts/build_readme.py [path/to/README.md]
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request

USER = os.environ.get("GH_USER", "xarmaq")
README = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("README_PATH", "README.md")
API = "https://api.github.com"

MAX_PROJECTS = 6
MAX_ACTIVITY = 6


def get(path: str):
    req = urllib.request.Request(
        f"{API}{path}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"{USER}-profile-readme",
        },
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as exc:
        print(f"! {path} -> HTTP {exc.code}", file=sys.stderr)
        return []


def day(stamp: str) -> str:
    return stamp[:10] if stamp else ""


def projects() -> str:
    repos = get(f"/users/{USER}/repos?sort=pushed&per_page=100")
    rows = []
    for repo in repos:
        if repo.get("fork") or repo.get("archived") or repo["name"] == USER:
            continue
        name = repo["name"]
        desc = (repo.get("description") or "").strip()
        lang = repo.get("language") or ""
        stars = repo.get("stargazers_count") or 0
        meta = " · ".join(x for x in (lang, f"★ {stars}" if stars else "") if x)
        line = f"[**{name}**]({repo['html_url']})"
        if meta:
            line += f" — `{meta}`"
        if desc:
            line += f"<br/><sub>{desc}</sub>"
        rows.append(f"{line}  \n<sub>updated {day(repo.get('pushed_at', ''))}</sub>\n")
        if len(rows) >= MAX_PROJECTS:
            break
    return "\n".join(rows) if rows else "_nothing public yet_"


def activity() -> str:
    events = get(f"/users/{USER}/events/public?per_page=100")
    lines = []
    for ev in events:
        kind = ev.get("type")
        repo = (ev.get("repo") or {}).get("name", "")
        if not repo:
            continue
        link = f"[{repo.split('/')[-1]}](https://github.com/{repo})"
        payload = ev.get("payload") or {}
        when = day(ev.get("created_at", ""))
        text = None
        if kind == "PushEvent":
            commits = payload.get("commits") or []
            msg = commits[-1]["message"].splitlines()[0] if commits else ""
            n = payload.get("size") or len(commits)
            text = f"pushed {n} commit{'s' if n != 1 else ''} to {link}"
            if msg:
                text += f"<br/><sub>{msg[:72]}</sub>"
        elif kind == "CreateEvent" and payload.get("ref_type") == "repository":
            text = f"created {link}"
        elif kind == "CreateEvent" and payload.get("ref_type") == "branch":
            text = f"branched `{payload.get('ref')}` in {link}"
        elif kind == "ReleaseEvent":
            tag = (payload.get("release") or {}).get("tag_name", "")
            text = f"released **{tag}** of {link}"
        elif kind == "PullRequestEvent":
            num = (payload.get("pull_request") or {}).get("number", "")
            text = f"{payload.get('action')} PR #{num} in {link}"
        elif kind == "IssuesEvent":
            num = (payload.get("issue") or {}).get("number", "")
            text = f"{payload.get('action')} issue #{num} in {link}"
        elif kind == "WatchEvent":
            text = f"starred {link}"
        elif kind == "ForkEvent":
            text = f"forked {link}"
        if text:
            lines.append(f"`{when}` {text}\n")
        if len(lines) >= MAX_ACTIVITY:
            break
    return "\n".join(lines) if lines else "_quiet week_"


def replace(text: str, marker: str, body: str) -> str:
    pattern = re.compile(
        rf"(<!-- {marker} starts -->).*?(<!-- {marker} ends -->)", re.DOTALL
    )
    if not pattern.search(text):
        print(f"! marker '{marker}' not found in {README}", file=sys.stderr)
        return text
    return pattern.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(2)}", text)


def main() -> int:
    if not os.path.exists(README):
        print(f"{README} does not exist yet — nothing to do")
        return 0
    with open(README, encoding="utf-8") as fh:
        original = fh.read()
    updated = replace(original, "projects", projects())
    updated = replace(updated, "activity", activity())
    if updated == original:
        print("no changes")
        return 0
    with open(README, "w", encoding="utf-8") as fh:
        fh.write(updated)
    print(f"updated {README}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
