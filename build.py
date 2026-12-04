"""Builds the profile widgets (SVG, dark + light) from profile.json and the GitHub API.

The cards follow the look of GitHub's own UI and github-readme-stats: GitHub's font stack,
Primer colours, Octicons and linguist language colours. Standard library only.

Run locally:  GH_TOKEN=... python build.py      (in CI the workflow passes GITHUB_TOKEN)
"""
import datetime as dt
import json
import os
import re
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).parent
OUT = ROOT / "assets"
CFG = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))
METRICS = json.loads((OUT / "metrics.json").read_text(encoding="utf-8"))

THEMES = {
    "dark": dict(bg="#0d1117", border="#30363d", title="#58a6ff", text="#e6edf3", muted="#8b949e",
                 icon="#8b949e", track="#21262d", topic_bg="#121d2f", topic="#58a6ff",
                 ok="#3fb950", ok_bg="#238636", on_ok="#ffffff"),
    "light": dict(bg="#ffffff", border="#d0d7de", title="#0969da", text="#1f2328", muted="#59636e",
                  icon="#59636e", track="#eff2f5", topic_bg="#ddf4ff", topic="#0969da",
                  ok="#1a7f37", ok_bg="#1f883d", on_ok="#ffffff"),
}
LANG_COLORS = {"Kotlin": "#A97BFF", "Python": "#3572A5", "C#": "#178600", "Rust": "#dea584",
               "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "Java": "#b07219", "C++": "#f34b7d",
               "Go": "#00ADD8", "Swift": "#F05138", "Shell": "#89e051"}
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"


# ---------- text ----------
def width(s, size, weight="regular"):
    m = METRICS[weight]
    return sum(m.get(c, 0.6) for c in s) * size


def wrap(s, size, max_w, max_lines, weight="regular"):
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if width(trial, size, weight) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = clip(lines[-1] + "…", size, max_w, weight)
    return lines


def clip(s, size, max_w, weight="regular"):
    if width(s, size, weight) <= max_w:
        return s
    while s and width(s + "…", size, weight) > max_w:
        s = s[:-1]
    return s.rstrip() + "…"


def text(x, y, s, size, fill, weight=400, anchor="start", family=None, extra=""):
    fam = f' font-family="{family}"' if family else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}"{fam} {extra}>{escape(s)}</text>')


# ---------- shapes ----------
def octicon(name, x, y, fill, size=16):
    body = (OUT / "octicons" / f"{name}.svg").read_text()
    paths = "".join(re.findall(r"<path[^>]*/>", body))
    return f'<g transform="translate({x} {y}) scale({size / 16})" fill="{fill}">{paths}</g>'


def brand(name, x, y, fill, size=16):
    d = re.search(r' d="([^"]+)"', (OUT / "icons" / f"{name}.svg").read_text()).group(1)
    return f'<path transform="translate({x} {y}) scale({size / 24})" d="{d}" fill="{fill}"/>'


def svg(w, h, t, body, css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="{FONT}"><style>{css}</style>'
            f'<rect x=".5" y=".5" rx="6" width="{w - 1}" height="{h - 1}" fill="{t["bg"]}" stroke="{t["border"]}"/>'
            f"{body}</svg>")


FADE = ("@keyframes fade{from{opacity:0}to{opacity:1}}"
        ".f{opacity:0;animation:fade .3s ease-in-out forwards}"
        "@media (prefers-reduced-motion:reduce){.f{opacity:1;animation:none}}")


def topics(x, y, items, t):
    out = []
    for it in items:
        w = width(it, 12, "semibold") + 20
        out.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="22" rx="11" fill="{t["topic_bg"]}"/>')
        out.append(text(x + 10, y + 15.5, it, 12, t["topic"], 600))
        x += w + 6
    return "".join(out)


# ---------- github ----------
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")


def gh(path):
    req = urllib.request.Request(f"https://api.github.com/{path}",
                                 headers={"Accept": "application/vnd.github+json",
                                          "User-Agent": "profile-widgets"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


# ---------- cards ----------
def hero(t):
    W, H = 1000, 230
    b = []
    b.append(text(30, 62, CFG["name"], 34, t["text"], 600))
    b.append(text(30, 94, CFG["role"], 18, t["title"], 600))
    b.append(text(30, 124, CFG["line"], 15, t["muted"]))
    b.append(octicon("repo", 30, 168, t["icon"]) + text(54, 181, f"github.com/{CFG['user']}", 14, t["text"]))
    # a real BMAP exchange from airbose, typed out and decoded
    px = 520
    b.append(f'<rect x="{px}" y="24" width="452" height="182" rx="6" fill="{t["track"]}" fill-opacity=".55" '
             f'stroke="{t["border"]}"/>')
    b.append(text(px + 18, 52, "→ GET  Status.Battery", 13, t["muted"], family=MONO))
    for i, v in enumerate(["02", "02", "01", "00"]):
        x = px + 18 + i * 44
        b.append(f'<g class="f" style="animation-delay:{0.2 + i * 0.1:.1f}s">'
                 f'<rect x="{x}" y="64" width="38" height="30" rx="6" fill="{t["bg"]}" stroke="{t["border"]}"/>'
                 + text(x + 19, 84, v, 14, t["text"], 600, "middle", MONO) + "</g>")
    b.append(text(px + 18, 124, "← STATUS  len=4", 13, t["muted"], family=MONO))
    for i, v in enumerate(["02", "02", "03", "04", "12", "00", "9F", "00"]):
        x = px + 18 + i * 44
        hit = v == "12"
        b.append(f'<g class="f" style="animation-delay:{0.8 + i * 0.08:.2f}s">'
                 f'<rect x="{x}" y="136" width="38" height="30" rx="6" fill="{t["ok_bg"] if hit else t["bg"]}" '
                 f'stroke="{t["ok_bg"] if hit else t["border"]}"/>'
                 + text(x + 19, 156, v, 14, t["on_ok"] if hit else t["text"], 600, "middle", MONO) + "</g>")
    b.append(f'<g class="f" style="animation-delay:1.6s">'
             + text(px + 18, 192, "0x12 = 18 % battery", 13, t["ok"], 600, family=MONO)
             + text(px + 434, 192, "real capture · airbose", 12, t["muted"], anchor="end") + "</g>")
    return svg(W, H, t, "".join(b), FADE)


def pin(p, langs, t):
    W, H = 495, 170
    b = [octicon("repo", 25, 22, t["icon"]),
         text(50, 35, p["repo"], 16, t["title"], 600)]
    vis = "Public"
    vx = 50 + width(p["repo"], 16, "semibold") + 10
    vw = width(vis, 12, "semibold") + 14
    b.append(f'<rect x="{vx:.1f}" y="21" width="{vw:.1f}" height="20" rx="10" fill="none" stroke="{t["border"]}"/>'
             + text(vx + 7, 35, vis, 12, t["muted"], 500))
    for i, ln in enumerate(wrap(p["tagline"], 13.5, W - 50, 2)):
        b.append(text(25, 66 + i * 20, ln, 13.5, t["muted"]))
    b.append(topics(25, 104, p["topics"], t))
    x = 25
    if langs:
        name = langs[0][0]
        b.append(f'<circle cx="{x + 6}" cy="148" r="6" fill="{LANG_COLORS.get(name, t["muted"])}"/>')
        b.append(text(x + 18, 152.5, name, 13, t["text"]))
        x += 18 + width(name, 13) + 20
    b.append(octicon(p["metric_icon"], x, 140, t["icon"]))
    b.append(text(x + 22, 152.5, p["metric"], 13, t["text"]))
    return svg(W, H, t, "".join(b))


def stats(t, n_projects, total_bytes, top_lang, top_pct, last_push):
    W, H = 495, 195
    rows = [["package", "Featured projects", str(n_projects)],
            ["code", "Code in public repos", f"{total_bytes / 1e6:.1f} MB"]] + CFG["stats"] + \
           [["rocket", "Last push", last_push.strftime("%b %d").replace(" 0", " ")]]
    b = [text(25, 35, f"{CFG['name'].split()[0]}'s Engineering Stats", 18, t["title"], 600)]
    for i, (ic, label, val) in enumerate(rows):
        y = 52 + i * 22
        b.append(f'<g class="f" style="animation-delay:{0.15 + i * 0.15:.2f}s">'
                 + octicon(ic, 25, y, t["icon"])
                 + text(50, y + 12.5, label + ":", 14, t["text"], 600)
                 + text(240, y + 12.5, val, 14, t["text"], 600) + "</g>")
    # ring: share of the top language, drawn like the readme-stats rank circle
    cx, cy, r = 405, 110, 48
    c = 2 * 3.14159 * r
    col = LANG_COLORS.get(top_lang, t["title"])
    b.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{col}" stroke-opacity=".2" stroke-width="6"/>')
    b.append(f'<circle class="ring" cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{col}" stroke-width="6" '
             f'stroke-linecap="round" stroke-dasharray="{c:.1f}" stroke-dashoffset="{c * (1 - top_pct):.1f}" '
             f'transform="rotate(-90 {cx} {cy})"/>')
    b.append(text(cx, cy + 3, f"{top_pct * 100:.0f}%", 24, t["text"], 700, "middle"))
    b.append(text(cx, cy + 23, top_lang, 13, t["muted"], 600, "middle"))
    css = FADE + (f"@keyframes ring{{from{{stroke-dashoffset:{c:.1f}}}}}"
                  ".ring{animation:ring 1s ease-in-out forwards}"
                  "@media (prefers-reduced-motion:reduce){.ring{animation:none}}")
    return svg(W, H, t, "".join(b), css)


def languages(t, langs):
    W, H = 495, 195
    total = sum(v for _, v in langs) or 1
    top = langs[:6]
    b = [text(25, 35, "Most Used Languages", 18, t["title"], 600)]
    b.append(f'<mask id="m"><rect x="25" y="55" width="445" height="8" rx="4" fill="#fff"/></mask>')
    x = 25.0
    for name, n in top:
        w = 445 * n / sum(v for _, v in top)
        b.append(f'<rect mask="url(#m)" x="{x:.1f}" y="55" width="{w:.1f}" height="8" '
                 f'fill="{LANG_COLORS.get(name, t["muted"])}"/>')
        x += w
    for i, (name, n) in enumerate(top):
        cx = 25 + (i % 2) * 230
        y = 100 + (i // 2) * 32
        b.append(f'<g class="f" style="animation-delay:{0.15 + i * 0.15:.2f}s">'
                 f'<circle cx="{cx + 6}" cy="{y - 4}" r="6" fill="{LANG_COLORS.get(name, t["muted"])}"/>'
                 + text(cx + 20, y + 1, name, 14, t["text"], 600)
                 + text(cx + 26 + width(name, 14, "semibold"), y + 1, f"{n * 100 / total:.1f}%", 14, t["muted"])
                 + "</g>")
    return svg(W, H, t, "".join(b), FADE)


def shipped(t, commits):
    W, H = 495, 170
    b = [octicon("history", 25, 22, t["icon"]), text(50, 35, "Recently shipped", 16, t["title"], 600)]
    for i, (when, repo, msg) in enumerate(commits[:4]):
        y = 70 + i * 26
        b.append(octicon("git-commit", 25, y - 12, t["icon"]))
        b.append(text(48, y, repo, 13, t["text"], 600))
        mx = 48 + width(repo, 13, "semibold") + 8
        b.append(text(mx, y, clip(msg, 13, 418 - mx), 13, t["muted"]))
        b.append(text(470, y, when.strftime("%b %d").replace(" 0", " "), 12, t["muted"], anchor="end"))
    return svg(W, H, t, "".join(b))


def toolbox(t):
    W, H = 1000, 170
    b = [octicon("stack", 25, 22, t["icon"]), text(50, 35, "Tech Stack", 16, t["title"], 600)]
    col_w = (W - 50) / len(CFG["toolbox"])
    for i, g in enumerate(CFG["toolbox"]):
        x = 25 + i * col_w
        b.append(text(x, 66, g["group"], 12, t["muted"], 600))
        for j, (ic, label) in enumerate(g["items"]):
            y = 92 + j * 22
            tx = x
            if ic:
                b.append(brand(ic, x, y - 12, CFG["brand_colors"].get(ic, t["text"]), 15))
                tx += 22
            b.append(text(tx, y, clip(label, 13.5, col_w - (tx - x) - 8), 13.5, t["text"]))
    return svg(W, H, t, "".join(b))


def main():
    repos = [r for r in gh(f"users/{CFG['user']}/repos?per_page=100&type=owner")
             if not r["fork"] and r["name"].lower() != CFG["user"].lower()]
    langs_per_repo, overall = {}, {}
    for r in repos:
        l = {k: v for k, v in gh(f"repos/{CFG['user']}/{r['name']}/languages").items()
             if k not in CFG["exclude_languages"]}
        langs_per_repo[r["name"]] = sorted(l.items(), key=lambda kv: -kv[1])
        for k, v in l.items():
            overall[k] = overall.get(k, 0) + v
    overall = sorted(overall.items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in overall)
    last_push = max(dt.datetime.fromisoformat(r["pushed_at"].replace("Z", "+00:00")) for r in repos)

    commits = []
    for r in repos:
        for c in gh(f"repos/{CFG['user']}/{r['name']}/commits?per_page=3"):
            msg = c["commit"]["message"].splitlines()[0]
            if msg.lower().startswith("merge") or "[bot]" in ((c.get("author") or {}).get("login") or ""):
                continue
            when = dt.datetime.fromisoformat(c["commit"]["committer"]["date"].replace("Z", "+00:00"))
            commits.append((when, r["name"], msg))
    commits.sort(key=lambda c: c[0], reverse=True)
    seen, picked = set(), []
    for c in commits:  # one per repo, so the list shows breadth
        if c[1] not in seen:
            picked.append(c)
            seen.add(c[1])

    for old in OUT.glob("*.svg"):
        old.unlink()
    for name, t in THEMES.items():
        files = {"hero": hero(t),
                 "stats": stats(t, len(CFG["projects"]), total, overall[0][0], overall[0][1] / total, last_push),
                 "languages": languages(t, overall),
                 "shipped": shipped(t, picked),
                 "toolbox": toolbox(t)}
        for p in CFG["projects"]:
            files[f"pin-{p['repo'].lower()}"] = pin(p, langs_per_repo.get(p["repo"], []), t)
        for key, body in files.items():
            (OUT / f"{key}-{name}.svg").write_text(body, encoding="utf-8")
    print("languages:", overall[:6])
    print("shipped:", [(c[1], c[2][:40]) for c in picked[:4]])


if __name__ == "__main__":
    main()
