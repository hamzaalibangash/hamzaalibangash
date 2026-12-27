#!/usr/bin/env python3
"""Generate the live activity cards from GitHub data.

    GITHUB_TOKEN=... GH_USER=hamzaalibangash python3 scripts/build_stats.py

With a token the contribution calendar comes from the GraphQL API (what the
workflow uses). Without one it is read from the public contributions page, so
the script also runs locally. If anything fails the script exits non-zero
before writing, and the README keeps showing the last good cards.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request
from http import client as http_client
from collections import Counter

from svgkit import ROOT, THEMES, Doc, card, kicker, measure, shade

USER = os.environ.get("GH_USER", "hamzaalibangash")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = ROOT / "profile"
HALF, W = 414, 840

# Flutter/React scaffolding inflates these; they say nothing about the work.
IGNORED_LANGS = {"HTML", "CSS", "SCSS", "CMake", "C++", "C", "Swift", "Objective-C", "Kotlin",
                 "Ruby", "Makefile", "Batchfile", "Dockerfile", "PowerShell", "Procfile",
                 "Hack", "Blade"}


# ── data ─────────────────────────────────────────────────────────────────────

def http(url: str, body: dict | None = None) -> bytes:
    headers = {"User-Agent": "profile-readme-builder", "Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = json.dumps(body).encode() if body else None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read()
        except urllib.error.HTTPError as exc:
            if exc.code not in (500, 502, 503, 504) or attempt == 3:
                raise
        except (urllib.error.URLError, http_client.IncompleteRead, TimeoutError, ConnectionError):
            if attempt == 3:
                raise
        time.sleep(2 ** attempt)
    raise RuntimeError("unreachable")


def calendar() -> list[tuple[dt.date, int]]:
    if TOKEN:
        q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
               weeks{contributionDays{date contributionCount}}}}}}"""
        res = json.loads(http("https://api.github.com/graphql", {"query": q, "variables": {"u": USER}}))
        if "errors" in res:
            raise RuntimeError(res["errors"])
        weeks = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        days = [(dt.date.fromisoformat(d["date"]), d["contributionCount"])
                for w in weeks for d in w["contributionDays"]]
    else:
        html = http(f"https://github.com/users/{USER}/contributions").decode()
        dates = dict(re.findall(r'data-date="([\d-]+)" id="(contribution-day-component-[\d-]+)"', html))
        dates = {v: k for k, v in dates.items()}
        counts = {}
        for cid, label in re.findall(r'for="(contribution-day-component-[\d-]+)"[^>]*>([^<]+)<', html):
            m = re.match(r"(\d+) contribution", label.replace(",", ""))
            counts[cid] = int(m.group(1)) if m else 0
        days = [(dt.date.fromisoformat(dates[c]), counts.get(c, 0)) for c in dates]
    days.sort()
    if len(days) < 300:
        raise RuntimeError(f"calendar looks wrong: {len(days)} days")
    return days


def graphql(query: str, **variables) -> dict:
    res = json.loads(http("https://api.github.com/graphql", {"query": query, "variables": variables}))
    if "errors" in res:
        raise RuntimeError(res["errors"])
    return res["data"]


def commits_by_repo() -> dict[str, tuple[int, dict]]:
    """{repo: (my commit count, {language: bytes})} across every repo I committed to."""
    out: dict[str, list] = {}
    if TOKEN:
        # GraphQL sees forks, org repos and (with a PAT) private repos; one year per query.
        created = dt.datetime.fromisoformat(
            graphql("query($u:String!){user(login:$u){createdAt}}", u=USER)["user"]["createdAt"]
            .replace("Z", "+00:00"))
        q = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
                 contributionsCollection(from:$f,to:$t){commitContributionsByRepository(maxRepositories:100){
                   contributions{totalCount}
                   repository{nameWithOwner languages(first:12,orderBy:{field:SIZE,direction:DESC}){
                     edges{size node{name}}}}}}}}"""
        end = dt.datetime.now(dt.timezone.utc)
        while end > created:
            start = max(created, end - dt.timedelta(days=365))
            data = graphql(q, u=USER, f=start.isoformat(), t=end.isoformat())
            for item in data["user"]["contributionsCollection"]["commitContributionsByRepository"]:
                repo = item["repository"]
                langs = {e["node"]["name"]: e["size"] for e in repo["languages"]["edges"]}
                entry = out.setdefault(repo["nameWithOwner"], [0, langs])
                entry[0] += item["contributions"]["totalCount"]
            end = start
    else:
        # Public fallback: commit search (max 1000 results) + per-repo languages.
        for page in range(1, 21):
            if page > 1:
                time.sleep(7)  # unauthenticated search allows 10 requests a minute
            res = json.loads(http(f"https://api.github.com/search/commits?q=author:{USER}"
                                  f"&per_page=50&page={page}"))
            for item in res["items"]:
                name = item["repository"]["full_name"]
                out.setdefault(name, [0, None])[0] += 1
            if len(res["items"]) < 50:
                break
        for name, entry in out.items():
            entry[1] = json.loads(http(f"https://api.github.com/repos/{name}/languages"))
    return {k: (v[0], v[1] or {}) for k, v in out.items()}


def languages() -> list[tuple[str, int]]:
    """Each repo's language mix weighted by how many commits I made there.

    Weighting by commits rather than bytes stops generated code (Flutter
    platform folders, lockfiles) from drowning out the work itself.
    """
    total = Counter()
    for name, (commits, langs) in commits_by_repo().items():
        if name.split("/")[-1].lower() == USER.lower():
            continue  # this profile repo
        langs = {k: v for k, v in langs.items() if k not in IGNORED_LANGS}
        size = sum(langs.values())
        for lang, b in langs.items():
            total[lang] += commits * b / size
    if not total:
        raise RuntimeError("no language data")
    return [(k, round(v, 2)) for k, v in total.most_common()]


def summarize(days):
    counts = [c for _, c in days]
    total = sum(counts)
    active = sum(1 for c in counts if c)
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    current, i = 0, len(counts) - 1
    if counts[i] == 0:          # today may simply not have started yet
        i -= 1
    while i >= 0 and counts[i]:
        current += 1
        i -= 1
    best_day, best = max(days, key=lambda d: d[1])
    weekdays = Counter()
    for d, c in days:
        weekdays[d.strftime("%A")] += c
    return dict(total=total, active=active, longest=longest, current=current,
                best=best, best_day=best_day, top_weekday=weekdays.most_common(1)[0][0],
                start=days[0][0], end=days[-1][0])


# ── cards ────────────────────────────────────────────────────────────────────

def overview(s, theme):
    t = THEMES[theme]
    h, pad = 232, 26
    metrics = [
        (f"{s['total']:,}", "contributions"),
        (f"{s['active']}", "active days"),
        (f"{s['best']}", "best single day"),
        (f"{s['current']}d", "current streak"),
        (f"{s['longest']}d", "longest streak"),
        (s["top_weekday"][:3], "most active day"),
    ]
    d = Doc(HALF, h, "GitHub overview, last 12 months",
            ", ".join(f"{v} {k}" for v, k in metrics))
    card(d, t)
    kicker(d, t, pad, pad + 10, "Last 12 months")
    col, row = (HALF - 2 * pad) / 3, 76
    for i, (v, k) in enumerate(metrics):
        x, y = pad + (i % 3) * col, pad + 66 + (i // 3) * row
        d.text(x, y, v, size=28, fill=t["text"], weight=600, spacing=-0.8)
        d.text(x, y + 22, k, size=11.5, fill=t["muted"], family="mono")
    d.save(OUT / f"overview-{theme}.svg")


def ramp(theme, n):
    stops = (["#A5B4FC", "#818CF8", "#6366F1", "#22D3EE", "#2DD4BF", "#475569"] if theme == "dark"
             else ["#4F46E5", "#6366F1", "#818CF8", "#0891B2", "#0D9488", "#94A3B8"])
    return stops[:n]


def langs_card(langs, theme):
    t = THEMES[theme]
    h, pad = 232, 26
    top = langs[:5]
    other = sum(v for _, v in langs[5:])
    if other:
        top.append(("Other", other))
    total = sum(v for _, v in top)
    colors = ramp(theme, len(top))
    d = Doc(HALF, h, "Most used languages",
            ", ".join(f"{n} {v / total:.0%}" for n, v in top))
    card(d, t)
    kicker(d, t, pad, pad + 10, "Languages · weighted by commits")

    bar_w, x, y = HALF - 2 * pad, pad, pad + 34
    d.defs.append(f'<clipPath id="bar"><rect x="{pad}" y="{y}" width="{bar_w}" height="10" rx="5"/></clipPath>')
    segs = []
    for (name, v), c in zip(top, colors):
        w = bar_w * v / total
        segs.append(f'<rect x="{x:.2f}" y="{y}" width="{max(w - 2, 0.5):.2f}" height="10" fill="{c}"/>')
        x += w
    d.add(f'<g clip-path="url(#bar)">{"".join(segs)}</g>')

    col = (HALF - 2 * pad) / 2
    for i, ((name, v), c) in enumerate(zip(top, colors)):
        cx, cy = pad + (i % 2) * col, y + 52 + (i // 2) * 40
        d.add(f'<rect x="{cx}" y="{cy - 9}" width="10" height="10" rx="3" fill="{c}"/>')
        d.text(cx + 20, cy, name, size=14, fill=t["text"], weight=500)
        d.text(cx + col - 18, cy, f"{v / total * 100:.1f}%", size=12, fill=t["muted"],
               family="mono", anchor="end")
    d.save(OUT / f"languages-{theme}.svg")


def skyline(days, s, theme):
    """Isometric skyline of the contribution calendar, rising column by column."""
    t = THEMES[theme]
    w_, h_ = W, 352
    d = Doc(w_, h_, "Contribution skyline",
            f"{s['total']:,} contributions between {s['start']:%b %Y} and {s['end']:%b %Y}, "
            "drawn as a 3D city where taller buildings mean busier days.")
    card(d, t, rx=16)

    levels = (["#1A2030", "#312E81", "#4F46E5", "#818CF8", "#67E8F9"] if theme == "dark"
              else ["#E8ECF1", "#C7D2FE", "#818CF8", "#4F46E5", "#0891B2"])
    peak = max(c for _, c in days) or 1

    def level(c):
        if not c:
            return 0
        r = c / peak
        return 1 if r < .15 else 2 if r < .35 else 3 if r < .65 else 4

    first = days[0][0] - dt.timedelta(days=(days[0][0].weekday() + 1) % 7)
    W_ = (12.2, -2.1)     # one week to the right and slightly up
    D_ = (5.2, 3.9)       # one weekday toward the viewer
    ox, oy, cell = 64, 252, 0.8

    def pt(wk, dy, z=0.0):
        return (ox + wk * W_[0] + dy * D_[0], oy + wk * W_[1] + dy * D_[1] - z)

    def poly(points, fill):
        return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in points)}" fill="{fill}"/>'

    d.css.append(".b{transform-box:fill-box;transform-origin:50% 100%;"
                 "animation:rise .9s cubic-bezier(.2,.8,.2,1) both}"
                 "@keyframes rise{from{transform:scaleY(0);opacity:0}}")

    cells = []
    for date, c in days:
        wk, dy = (date - first).days // 7, (date.weekday() + 1) % 7
        cells.append((dy, wk, c))
    cells.sort()  # far rows first, then left to right: correct painter's order

    boxes = []
    for dy, wk, c in cells:
        lv = level(c)
        hgt = 2.0 if not c else 6 + 92 * math.sqrt(c / peak)
        base = levels[lv]
        a, b = pt(wk, dy), pt(wk + cell, dy)
        cc, dd = pt(wk + cell, dy + cell), pt(wk, dy + cell)
        up = lambda p: (p[0], p[1] - hgt)
        top = poly([up(a), up(b), up(cc), up(dd)], shade(base, 1.18) if lv else base)
        front = poly([dd, cc, up(cc), up(dd)], shade(base, 0.82 if theme == "dark" else 0.9))
        right = poly([b, cc, up(cc), up(b)], shade(base, 0.62 if theme == "dark" else 0.78))
        if c:
            boxes.append(f'<g class="b" style="animation-delay:{wk * 22 + dy * 8}ms">{front}{right}{top}</g>')
        else:
            boxes.append(top)
    d.add("".join(boxes))

    # month labels along the near edge
    seen = set()
    for date, _ in days:
        if date.day <= 7 and date.month not in seen and (date - days[0][0]).days > 3:
            seen.add(date.month)
            wk = (date - first).days // 7
            x, y = pt(wk, 7.6)
            d.text(x, y + 14, date.strftime("%b"), size=10.5, fill=t["muted"], family="mono")

    pad = 28
    kicker(d, t, pad, pad + 10, "Contribution skyline")
    d.text(pad, pad + 44, f"{s['total']:,}", size=30, fill=t["text"], weight=600, spacing=-0.8)
    d.text(pad + measure(f"{s['total']:,}", 30, "sans", 600, -0.8) + 10, pad + 44,
           f"contributions · {s['start']:%b %Y} – {s['end']:%b %Y}", size=13, fill=t["muted"], family="mono")

    lx = w_ - pad - 5 * 16 - measure("more", 11, "mono")
    d.text(lx - 8, h_ - pad + 2, "less", size=11, fill=t["muted"], family="mono", anchor="end")
    for i, c in enumerate(levels):
        d.add(f'<rect x="{lx + i * 16}" y="{h_ - pad - 8}" width="12" height="12" rx="3" fill="{c}"/>')
    d.text(lx + 5 * 16 + 4, h_ - pad + 2, "more", size=11, fill=t["muted"], family="mono")
    d.text(pad, h_ - pad + 2, f"best day: {s['best']} on {s['best_day']:%b %-d}  ·  longest streak: {s['longest']}d",
           size=11, fill=t["muted"], family="mono")
    d.save(OUT / f"skyline-{theme}.svg")


LANG_CACHE = OUT / "languages.json"


def main() -> int:
    try:
        days = calendar()
    except Exception as exc:  # keep the last good cards
        print(f"calendar fetch failed, leaving existing cards untouched: {exc}", file=sys.stderr)
        return 1
    try:
        langs = languages()
        OUT.mkdir(exist_ok=True)
        LANG_CACHE.write_text(json.dumps(langs, indent=1) + "\n")
    except Exception as exc:
        if not LANG_CACHE.exists():
            print(f"language fetch failed and no cache: {exc}", file=sys.stderr)
            return 1
        print(f"language fetch failed, using cached data: {exc}", file=sys.stderr)
        langs = [tuple(x) for x in json.loads(LANG_CACHE.read_text())]
    s = summarize(days)
    for theme in THEMES:
        overview(s, theme)
        langs_card(langs, theme)
        skyline(days, s, theme)
    print(f"{USER}: {s['total']} contributions, top languages: {[n for n, _ in langs[:5]]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
