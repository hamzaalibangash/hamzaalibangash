#!/usr/bin/env python3
"""Build the self-contained stack cards and social badges used by README.md.

Icons come from skillicons.dev (cached in scripts/icons/) and are inlined, so the README does not
depend on any third-party image service at render time.

    python3 scripts/build_assets.py
"""
import re
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
OUT_STACK = ROOT / "assets" / "stack"
OUT_SOCIAL = ROOT / "assets" / "social"
ICON_CACHE = Path(__file__).resolve().parent / "icons"

THEMES = {
    "dark": dict(bg="#0D1117", card="#161B22", border="#30363D", label="#7D8590",
                 text="#E6EDF3", accent="#818CF8", accent2="#22D3EE"),
    "light": dict(bg="#FFFFFF", card="#F6F8FA", border="#D0D7DE", label="#656D76",
                  text="#1F2328", accent="#4F46E5", accent2="#0891B2"),
}

STACK = [
    ("languages", "Languages", ["ts", "js", "dart", "java", "bash"]),
    ("mobile", "Mobile", ["flutter", "firebase"]),
    ("frontend", "Frontend", ["react", "nextjs", "figma"]),
    ("backend", "Backend", ["nodejs", "nestjs", "express"]),
    ("data", "Data", ["postgres", "mongodb", "supabase"]),
    ("cloud", "Cloud & DevOps", ["aws", "azure", "docker", "vercel", "linux"]),
    ("tooling", "Tooling", ["git", "github", "postman"]),
    ("exploring", "Exploring", ["graphql", "githubactions"]),
]

SOCIAL = [
    ("portfolio", "vercel", "portfolio"),
    ("linkedin", "linkedin", "linkedin"),
    ("email", "gmail", "email"),
    ("instagram", "instagram", "instagram"),
]

MONO = "ui-monospace, SFMono-Regular, 'JetBrains Mono', Menlo, Consolas, monospace"
_cache: dict = {}


def icon(name: str, theme: str) -> str:
    """Return the inner 256x256 <svg> of a skillicons icon, ids made unique."""
    key = (name, theme)
    if key not in _cache:
        cached = ICON_CACHE / f"{name}-{theme}.svg"
        if not cached.exists():
            url = f"https://skillicons.dev/icons?i={name}&theme={theme}"
            req = urllib.request.Request(url, headers={"User-Agent": "readme-asset-builder"})
            cached.write_bytes(urllib.request.urlopen(req, timeout=30).read())
        raw = cached.read_text()
        inner = re.search(r"<g[^>]*>\s*(<svg.*</svg>)\s*</g>", raw, re.S).group(1)
        prefix = f"{name}-{theme}-"
        inner = re.sub(r'id="([^"]+)"', lambda m: f'id="{prefix}{m.group(1)}"', inner)
        inner = re.sub(r"url\(#([^)]+)\)", lambda m: f"url(#{prefix}{m.group(1)})", inner)
        inner = re.sub(r'href="#([^"]+)"', lambda m: f'href="#{prefix}{m.group(1)}"', inner)
        _cache[key] = inner
    return _cache[key]


def place(svg: str, x: float, y: float, size: float) -> str:
    return re.sub(r"^<svg\b[^>]*?>",
                  f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 256 256" fill="none">',
                  svg, count=1)


def stack_card(label: str, icons: list, t: dict, theme: str) -> str:
    w, h, pad, size, gap = 412, 116, 22, 48, 14
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">',
        f"<title>{escape(label)}: {', '.join(icons)}</title>",
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="{t["card"]}" stroke="{t["border"]}"/>',
        f'<rect x="{pad}" y="25" width="6" height="6" rx="1.5" fill="{t["accent"]}"/>',
        f'<text x="{pad+14}" y="32" font-family="{MONO}" font-size="12" letter-spacing="1.6" '
        f'fill="{t["label"]}">{escape(label.upper())}</text>',
        f'<text x="{w-pad}" y="32" text-anchor="end" font-family="{MONO}" font-size="12" '
        f'fill="{t["border"]}">{len(icons):02d}</text>',
    ]
    for i, name in enumerate(icons):
        out.append(place(icon(name, theme), pad + i * (size + gap), 48, size))
    out.append("</svg>")
    return "\n".join(out)


def social_badge(icon_name: str, label: str, t: dict, theme: str) -> str:
    char_w, h, size = 8.4, 40, 20
    w = round(14 + size + 10 + len(label) * char_w + 14)
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">',
        f"<title>{escape(label)}</title>",
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="20" fill="{t["card"]}" stroke="{t["border"]}"/>',
        place(icon(icon_name, theme), 14, (h - size) / 2, size),
        f'<text x="{14+size+10}" y="25" font-family="{MONO}" font-size="14" fill="{t["text"]}">{escape(label)}</text>',
        "</svg>",
    ])


def main() -> None:
    OUT_STACK.mkdir(parents=True, exist_ok=True)
    OUT_SOCIAL.mkdir(parents=True, exist_ok=True)
    for theme, t in THEMES.items():
        for slug, label, icons in STACK:
            (OUT_STACK / f"{slug}-{theme}.svg").write_text(stack_card(label, icons, t, theme))
        for slug, icon_name, label in SOCIAL:
            (OUT_SOCIAL / f"{slug}-{theme}.svg").write_text(social_badge(icon_name, label, t, theme))
    print(f"wrote {len(STACK) * 2} stack cards and {len(SOCIAL) * 2} social badges")


if __name__ == "__main__":
    main()
