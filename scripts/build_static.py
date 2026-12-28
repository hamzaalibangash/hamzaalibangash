#!/usr/bin/env python3
"""Build the hand-authored README assets (banner, sections, cards, badges).

Edit the content blocks below, then run:  python3 scripts/build_static.py
Needs: pip install -r scripts/requirements.txt
"""
from __future__ import annotations

from pathlib import Path

from svgkit import ROOT, THEMES, Doc, brand_glyph, brand_tile, card, chip, kicker, measure

OUT = ROOT / "assets"

# ── content ──────────────────────────────────────────────────────────────────

NAME = "Hamza Ali"
ROLE = "Full-Stack & Mobile Engineer"
ROTATING = [
    "// architecting MERN & NestJS backends that scale",
    "// shipping cross-platform apps with Flutter",
    "// turning product ideas into production systems",
]

SECTIONS = [
    ("about", "01", "About", "whoami"),
    ("work", "02", "Selected work", "public repos worth a look"),
    ("stack", "03", "Stack", "tools I reach for"),
    ("activity", "04", "Activity", "auto-updated from GitHub"),
]

# **double stars** mark emphasised words
ABOUT = [
    "I build products end to end: **Flutter** apps on the client, **Node.js** and **NestJS** "
    "services behind them, and data layers in **PostgreSQL** and **MongoDB**.",
    "I work freelance with teams that need one engineer to own a feature from the schema "
    "to the app store, and I care about clean architecture, predictable performance, "
    "and code the next engineer can actually read.",
]
FACTS = [
    ("Based", "Islamabad, PK"),
    ("Focus", "Mobile + Backend"),
    ("Core stack", "MERN · NestJS · Flutter"),
    ("Working", "Freelance"),
]
EXPLORING = ["GraphQL", "Riverpod / Bloc", "Postgres indexing", "CI/CD", "Local LLMs"]

PROJECTS = [
    ("mini-dashboard-widgets", "Flutter package · pub.dev", "mini_dashboard_widgets",
     "Published package of customizable stat cards and charts for Flutter dashboards. "
     "Null-safe, WASM-ready, runs on all six platforms.",
     ["Flutter", "Dart", "Open source"]),
    ("career-bird", "Web platform", "The Career Bird",
     "\u201cThe operating system for global research mobility.\u201d A production "
     "web platform I contribute to upstream.",
     ["Next.js", "TypeScript", "Supabase"]),
    ("local-llm", "Guide · open source", "Local LLM Hosting Guide",
     "Copy-paste friendly guide and scripts for running modern LLMs fully offline "
     "and wiring them into VS Code.",
     ["Linux", "Shell", "LLMs"]),
    ("ebook-reader", "Mobile app", "eBook Reader",
     "EPUB and PDF reader with Google sign-in, cloud storage, and synced reading "
     "progress and bookmarks.",
     ["Flutter", "Supabase", "Auth"]),
]

STACK = [
    ("languages", "Languages", ["ts", "js", "dart", "java", "bash"]),
    ("mobile", "Mobile", ["flutter", "reactnative", "expo", "firebase"]),
    ("frontend", "Frontend", ["react", "nextjs", "htmx", "figma"]),
    ("backend", "Backend", ["nodejs", "nestjs", "express", "flask"]),
    ("data", "Data", ["postgres", "mysql", "mssql", "sqlite", "mongodb", "supabase"]),
    ("cloud", "Cloud", ["aws", "azure", "alibaba", "hetzner", "frappe", "vercel"]),
    ("tooling", "Tooling", ["git", "github", "postman"]),
    ("exploring", "Exploring", ["graphql", "githubactions"]),
]

SOCIAL = [
    ("portfolio", "vercel", "portfolio"),
    ("linkedin", "linkedin", "linkedin"),
    ("email", "gmail", "email"),
    ("instagram", "instagram", "instagram"),
]

FOOTER = ("Open to interesting problems, freelance work, and open-source collaboration.",
          "say hello  →  hamzaaliusterzai@gmail.com")

W = 840          # GitHub README column
HALF = 414       # two cards + inline gap fit in W


# ── banner (always dark: reads as a card on both themes) ─────────────────────

def banner() -> None:
    t = THEMES["dark"]
    d = Doc(1280, 320, f"{NAME}: {ROLE}",
            "Animated banner with a system diagram: Flutter and Next.js clients, a NestJS API, "
            "PostgreSQL and MongoDB.")
    d.defs += [
        '<linearGradient id="g" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#C7D2FE"/>'
        '<stop offset=".5" stop-color="#818CF8"/><stop offset="1" stop-color="#22D3EE"/></linearGradient>',
        '<linearGradient id="e" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#818CF8"/>'
        '<stop offset="1" stop-color="#22D3EE"/></linearGradient>',
        '<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">'
        '<circle cx="2" cy="2" r="1" fill="#E6EDF3" fill-opacity=".07"/></pattern>',
        '<radialGradient id="fade" cx="70%" cy="50%" r="70%"><stop offset="0" stop-color="#fff"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>',
        '<mask id="m"><rect width="1280" height="320" fill="url(#fade)"/></mask>',
        '<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="60"/></filter>',
        '<clipPath id="c"><rect width="1280" height="320" rx="18"/></clipPath>',
    ]
    d.css.append("""
      .cur{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}
      .role{opacity:0;animation:cycle 12s infinite}.r1{animation-delay:4s}.r2{animation-delay:8s}
      @keyframes cycle{0%{opacity:0;transform:translateY(6px)}4%,30%{opacity:1;transform:none}
        34%{opacity:0;transform:translateY(-6px)}100%{opacity:0}}
      .flow{stroke-dasharray:4 8;animation:flow 1.6s linear infinite}@keyframes flow{to{stroke-dashoffset:-24}}
      .o1{animation:d1 14s ease-in-out infinite alternate}.o2{animation:d2 18s ease-in-out infinite alternate}
      @keyframes d1{to{transform:translate(-60px,30px)}}@keyframes d2{to{transform:translate(50px,-25px)}}
      .pulse{animation:pulse 2.4s ease-in-out infinite}@keyframes pulse{0%,100%{opacity:.35}50%{opacity:1}}
    """)
    d.add('<g clip-path="url(#c)"><rect width="1280" height="320" fill="#0D1117"/>'
          '<circle class="o1" cx="1020" cy="70" r="150" fill="#6366F1" fill-opacity=".28" filter="url(#blur)"/>'
          '<circle class="o2" cx="860" cy="300" r="140" fill="#06B6D4" fill-opacity=".2" filter="url(#blur)"/>'
          '<rect width="1280" height="320" fill="url(#dots)" mask="url(#m)"/></g>'
          '<rect x=".5" y=".5" width="1279" height="319" rx="18" stroke="#2A313C"/>')

    d.text(72, 86, "", size=16, family="mono", tspans=[
        ("~/hamza ", 400, t["muted"]), ("$ ", 500, t["accent2"]), ("whoami", 400, "#C9D1D9")])
    d.text(72 + measure("~/hamza $ whoami ", 16, "mono"), 86, "▍", size=16, fill=t["accent"],
           family="mono", extra='class="cur"')
    d.text(68, 162, NAME, size=78, fill="url(#g)", weight=700, spacing=-2.5)
    d.text(72, 204, ROLE, size=26, fill=t["text"], weight=500, spacing=-0.3)
    for i, line in enumerate(ROTATING):
        d.text(72, 252, line, size=16, fill="#9DA7B3", family="mono", extra=f'class="role r{i}"')
    d.text(72, 284, "Islamabad, PK  ·  UTC+5", size=13, fill=t["muted"], family="mono")

    edges = ["M884 110C920 110 916 160 950 160", "M884 210C920 210 916 160 950 160",
             "M1100 160C1126 160 1122 110 1144 110", "M1100 160C1126 160 1122 210 1144 210"]
    for p in edges:
        d.add(f'<path d="{p}" stroke="#2A313C" stroke-width="1.5"/>')
        d.add(f'<path class="flow" d="{p}" stroke="url(#e)" stroke-width="1.5"/>')
    for x, label in [(760, "CLIENTS"), (950, "SERVICES"), (1144, "DATA")]:
        d.text(x, 70, label, size=11, fill=t["muted"], family="mono", weight=500, spacing=1.6)

    def node(x, y, w, label, dot=None):
        d.add(f'<rect x="{x}" y="{y}" width="{w}" height="40" rx="8" fill="#151B23" stroke="#2A313C"/>')
        tx = x + 16
        if dot:
            d.add(f'<circle cx="{x + 18}" cy="{y + 20}" r="4" fill="{dot}"/>')
            tx = x + 32
        d.text(tx, y + 25, label, size=14, fill="#C9D1D9", family="mono")

    node(760, 90, 124, "flutter", "#22D3EE")
    node(760, 190, 124, "next.js", "#A5B4FC")
    node(1144, 90, 106, "postgres")
    node(1144, 190, 106, "mongodb")
    d.add('<rect x="950" y="132" width="150" height="56" rx="10" fill="#151B23" stroke="url(#e)" stroke-width="1.5"/>'
          f'<circle class="pulse" cx="970" cy="160" r="4" fill="{t["ok"]}"/>')
    d.text(984, 156, "api", size=14, fill=t["text"], family="mono", weight=500)
    d.text(984, 175, "nestjs · node", size=12, fill=t["muted"], family="mono")
    d.text(760, 284, "", size=12, family="mono", tspans=[
        ("● ", 400, t["ok"]), ("all systems operational", 400, t["muted"])])
    d.save(OUT / "banner.svg")


# ── section headers ──────────────────────────────────────────────────────────

def section(slug, num, title, caption, theme):
    t = THEMES[theme]
    d = Doc(W, 64, f"{num} {title}")
    d.defs.append(f'<linearGradient id="l" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t["accent"]}"/>'
                  f'<stop offset=".35" stop-color="{t["border"]}"/><stop offset="1" stop-color="{t["border"]}" stop-opacity="0"/></linearGradient>')
    d.text(2, 40, num, size=13, fill=t["accent"], family="mono", weight=500)
    d.text(32, 41, title, size=24, fill=t["text"], weight=600, spacing=-0.4)
    x0 = 32 + measure(title, 24, "sans", 600, -0.4) + 18
    cap_w = measure(caption, 12, "mono")
    d.add(f'<rect x="{x0:g}" y="35.5" width="{W - x0 - cap_w - 20:g}" height="1" fill="url(#l)"/>')
    d.text(W - 2, 40, caption, size=12, fill=t["muted"], family="mono", anchor="end")
    d.save(OUT / "sections" / f"{slug}-{theme}.svg")


# ── about ────────────────────────────────────────────────────────────────────

def rich_lines(para: str, width: float, size: float, t: dict):
    """Word-wrap text whose **starred** words render bold and bright."""
    words, bold = [], False
    for chunk in para.split("**"):
        for j, w in enumerate(chunk.split()):
            style = (600 if bold else 400, t["text"] if bold else t["body"])
            glued = j == 0 and words and not chunk[:1].isspace() and not bold
            if glued:   # punctuation right after a bold word: keep it attached
                words[-1] = words[-1] + [(w, *style)]
            else:
                words.append([(w, *style)])
        bold = not bold
    lines, cur, cur_w = [], [], 0.0
    space = measure(" ", size)
    for word in words:
        ww = sum(measure(w, size, "sans", wgt) for w, wgt, _ in word)
        if cur and cur_w + space + ww > width:
            lines.append(cur)
            cur, cur_w = [], 0.0
        x = cur_w + (space if cur else 0)
        for w, wgt, fill in word:
            cur.append((x, w, wgt, fill))
            x += measure(w, size, "sans", wgt)
        cur_w = x
    if cur:
        lines.append(cur)
    return lines


def about(theme):
    t = THEMES[theme]
    pad, size, lh = 36, 17, 29
    paras = [rich_lines(p, W - 2 * pad, size, t) for p in ABOUT]
    text_h = sum(len(p) for p in paras) * lh + (len(paras) - 1) * 14
    facts_y = pad + 6 + text_h + 26
    explore_y = facts_y + 72
    h = explore_y + 22 + pad
    plain = " ".join(p.replace("**", "") for p in ABOUT)
    d = Doc(W, h, "About Hamza", plain)
    card(d, t)

    y = pad + 18
    for p in paras:
        for line in p:
            for x, w, wgt, fill in line:
                d.text(pad + x, y, w, size=size, fill=fill, weight=wgt)
            y += lh
        y += 14

    d.add(f'<rect x="{pad}" y="{facts_y - 6}" width="{W - 2 * pad}" height="1" fill="{t["border"]}"/>')
    col = (W - 2 * pad) / len(FACTS)
    for i, (k, v) in enumerate(FACTS):
        x = pad + i * col
        d.text(x, facts_y + 22, k.upper(), size=11, fill=t["muted"], family="mono", weight=500, spacing=1.6)
        d.text(x, facts_y + 46, v, size=15, fill=t["text"], weight=500)

    d.text(pad, explore_y + 15, "EXPLORING", size=11, fill=t["muted"], family="mono", weight=500, spacing=1.6)
    x = pad + measure("EXPLORING", 11, "mono", 500, 1.6) + 16
    for item in EXPLORING:
        x += chip(d, t, x, explore_y, item) + 8
    d.save(OUT / "about" / f"about-{theme}.svg")


# ── projects ─────────────────────────────────────────────────────────────────

def project(slug, kick, title, desc, tags, theme):
    from svgkit import wrap
    t = THEMES[theme]
    pad, h = 26, 212
    d = Doc(HALF, h, title, desc)
    card(d, t)
    kicker(d, t, pad, pad + 10, kick)
    d.text(HALF - pad, pad + 12, "↗", size=16, fill=t["muted"], family="mono", anchor="end")
    d.text(pad, pad + 46, title, size=20, fill=t["text"], weight=600, spacing=-0.3)
    for i, line in enumerate(wrap(desc, HALF - 2 * pad, 14, "sans", 400)[:3]):
        d.text(pad, pad + 74 + i * 21, line, size=14, fill=t["body"])
    x = pad
    for tag in tags:
        x += chip(d, t, x, h - pad - 22, tag) + 6
    d.save(OUT / "work" / f"{slug}-{theme}.svg")


# ── stack + social ───────────────────────────────────────────────────────────

def stack_card(slug, label, icons, theme):
    t = THEMES[theme]
    pad, size, gap, h = 24, 48, 14, 120
    d = Doc(HALF, h, f"{label}: {', '.join(icons)}")
    card(d, t, rx=12)
    kicker(d, t, pad, 34, label)
    d.text(HALF - pad, 34, f"{len(icons):02d}", size=11, fill=t["faint"], family="mono", weight=500, anchor="end")
    for i, name in enumerate(icons):
        d.add(brand_tile(name, theme, pad + i * (size + gap), 50, size))
    d.save(OUT / "stack" / f"{slug}-{theme}.svg")


def social(slug, icon_name, label, theme):
    t = THEMES[theme]
    h, size = 40, 20
    w = round(14 + size + 10 + measure(label, 14, "mono") + 16)
    d = Doc(w, h, label)
    d.add(f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="20" fill="{t["card"]}" stroke="{t["border"]}"/>')
    d.add(brand_glyph(icon_name, theme, 15, (h - size) / 2 + 1, size - 2, t["card"]))
    d.text(14 + size + 10, 25, label, size=14, fill=t["text"], family="mono")
    d.save(OUT / "social" / f"{slug}-{theme}.svg")


def footer(theme):
    t = THEMES[theme]
    d = Doc(W, 96, FOOTER[0])
    d.defs.append(f'<linearGradient id="l" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t["border"]}" stop-opacity="0"/>'
                  f'<stop offset=".5" stop-color="{t["accent"]}"/><stop offset="1" stop-color="{t["border"]}" stop-opacity="0"/></linearGradient>')
    d.add(f'<rect x="0" y="8" width="{W}" height="1" fill="url(#l)"/>')
    d.text(W / 2, 52, FOOTER[0], size=15, fill=t["body"], anchor="middle")
    d.text(W / 2, 80, FOOTER[1], size=13, fill=t["accent"], family="mono", weight=500, anchor="middle")
    d.save(OUT / "footer" / f"footer-{theme}.svg")


def main() -> None:
    banner()
    for theme in THEMES:
        for s in SECTIONS:
            section(*s, theme)
        about(theme)
        for p in PROJECTS:
            project(*p, theme)
        for s in STACK:
            stack_card(*s, theme)
        for s in SOCIAL:
            social(*s, theme)
        footer(theme)
    print("static assets written to", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
