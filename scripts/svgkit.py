"""Tiny SVG toolkit for the profile README.

GitHub strips CSS and web fonts from Markdown, but an SVG shown through <img>
may carry its own fonts as data: URIs. Every Doc here records the characters it
draws, subsets Geist / Geist Mono down to exactly those glyphs, and embeds them
as WOFF2, so text renders identically everywhere and nothing is fetched at
view time.
"""
from __future__ import annotations

import base64
import io
import logging
import re
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = Path(__file__).resolve().parent / "fonts"
logging.getLogger("fontTools.subset").setLevel(logging.ERROR)

FAMILIES = {"sans": "Geist-VF.ttf", "mono": "GeistMono-VF.ttf"}
FALLBACK = {
    "sans": "ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif",
    "mono": "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
}

THEMES = {
    "dark": dict(
        bg="#0D1117", card="#151B23", card2="#10151C", border="#2A313C", grid="#1F2630",
        text="#E6EDF3", body="#B8C1CC", muted="#7D8590", faint="#3D4550",
        accent="#818CF8", accent_hi="#A5B4FC", accent2="#22D3EE", ok="#34D399",
        chip="#1C2330", chip_text="#C9D1D9",
    ),
    "light": dict(
        bg="#FFFFFF", card="#F6F8FA", card2="#FFFFFF", border="#D8DEE4", grid="#E6EAEF",
        text="#1F2328", body="#424A53", muted="#656D76", faint="#C5CCD3",
        accent="#4F46E5", accent_hi="#6366F1", accent2="#0891B2", ok="#1A7F37",
        chip="#EAEEF2", chip_text="#24292F",
    ),
}


# ── fonts ────────────────────────────────────────────────────────────────────

@lru_cache(maxsize=None)
def font(family: str, weight: int) -> TTFont:
    vf = TTFont(FONT_DIR / FAMILIES[family], recalcTimestamp=False)
    static = instancer.instantiateVariableFont(vf, {"wght": weight})
    buf = io.BytesIO()
    static.save(buf)
    buf.seek(0)
    return TTFont(buf, recalcTimestamp=False)


def measure(text: str, size: float, family: str = "sans", weight: int = 400,
            spacing: float = 0.0) -> float:
    f = font(family, weight)
    cmap, hmtx = f.getBestCmap(), f["hmtx"]
    upm = f["head"].unitsPerEm
    total = 0
    for ch in text:
        glyph = cmap.get(ord(ch)) or cmap.get(ord("?"))
        total += hmtx[glyph][0]
    return total * size / upm + spacing * len(text)


def font_face(family: str, weight: int, chars: str) -> str:
    f = font(family, weight)
    buf = io.BytesIO()
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "calt"]
    opts.name_IDs = []
    opts.notdef_outline = True
    sub = subset.Subsetter(opts)
    sub.populate(text=chars + " ")
    clone = TTFont(io.BytesIO(_bytes(f)), recalcTimestamp=False)
    sub.subset(clone)
    clone.flavor = "woff2"
    clone.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return (f"@font-face{{font-family:'{family}{weight}';"
            f"font-weight:{weight};src:url(data:font/woff2;base64,{b64}) format('woff2');}}")


def _bytes(f: TTFont) -> bytes:
    buf = io.BytesIO()
    f.save(buf)
    return buf.getvalue()


def wrap(text: str, width: float, size: float, family="sans", weight=400) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and measure(trial, size, family, weight) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(line)
    return lines


# ── document ─────────────────────────────────────────────────────────────────

class Doc:
    def __init__(self, w: float, h: float, title: str, desc: str = ""):
        self.w, self.h, self.title, self.desc = w, h, title, desc
        self.parts: list[str] = []
        self.defs: list[str] = []
        self.css: list[str] = []
        self.used: dict[tuple[str, int], set] = {}

    def add(self, markup: str) -> None:
        self.parts.append(markup)

    def text(self, x, y, s, size=14, fill="#fff", family="sans", weight=400,
             anchor="start", spacing=0.0, extra="", tspans=None) -> None:
        """Draw text. tspans: list of (text, weight, fill) to mix styles on one line."""
        segs = tspans or [(s, weight, fill)]
        for seg, wgt, _ in segs:
            self.used.setdefault((family, wgt), set()).update(seg)
        attrs = (f'x="{x:g}" y="{y:g}" font-size="{size}" '
                 f'text-anchor="{anchor}"' + (f' letter-spacing="{spacing}"' if spacing else ""))
        if tspans:
            inner = "".join(
                f'<tspan font-family="{self.ff(family, wgt)}" font-weight="{wgt}" fill="{fl}">{escape(seg)}</tspan>'
                for seg, wgt, fl in tspans)
            self.add(f"<text {attrs} {extra}>{inner}</text>")
        else:
            self.add(f'<text {attrs} font-family="{self.ff(family, weight)}" font-weight="{weight}" '
                     f'fill="{fill}" {extra}>{escape(s)}</text>')

    @staticmethod
    def ff(family: str, weight: int) -> str:
        return f"'{family}{weight}', {FALLBACK[family]}".replace('"', "'")

    def render(self) -> str:
        faces = "".join(font_face(fam, wgt, "".join(sorted(chars)))
                        for (fam, wgt), chars in sorted(self.used.items()))
        style = f"<style>{faces}{''.join(self.css)}</style>"
        defs = f"<defs>{''.join(self.defs)}</defs>" if self.defs else ""
        desc = f"<desc>{escape(self.desc)}</desc>" if self.desc else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'width="{self.w:g}" height="{self.h:g}" viewBox="0 0 {self.w:g} {self.h:g}" '
                f'fill="none" role="img"><title>{escape(self.title)}</title>{desc}'
                f"{style}{defs}{''.join(self.parts)}</svg>\n")

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.render())


# ── helpers ──────────────────────────────────────────────────────────────────

def shade(hex_color: str, factor: float) -> str:
    """factor > 1 lightens toward white, < 1 darkens toward black."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    if factor >= 1:
        t = factor - 1
        r, g, b = (round(c + (255 - c) * t) for c in (r, g, b))
    else:
        r, g, b = (round(c * factor) for c in (r, g, b))
    return f"#{r:02X}{g:02X}{b:02X}"


def card(doc: Doc, t: dict, x=0.5, y=0.5, w=None, h=None, rx=14) -> None:
    w = (doc.w - 1) if w is None else w
    h = (doc.h - 1) if h is None else h
    doc.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
            f'fill="{t["card"]}" stroke="{t["border"]}"/>')


def chip(doc: Doc, t: dict, x: float, y: float, label: str, size=11) -> float:
    """Draw a pill; return its width."""
    w = measure(label, size, "mono", 500) + 18
    doc.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="22" rx="11" fill="{t["chip"]}"/>')
    doc.text(x + 9, y + 15, label, size=size, fill=t["chip_text"], family="mono", weight=500)
    return w


def kicker(doc: Doc, t: dict, x: float, y: float, label: str) -> None:
    doc.add(f'<rect x="{x:g}" y="{y - 7:g}" width="6" height="6" rx="1.5" fill="{t["accent"]}"/>')
    doc.text(x + 14, y, label.upper(), size=11, fill=t["muted"], family="mono", weight=500, spacing=1.6)


# ── brand icons (Simple Icons, CC0) ─────────────────────────────────────────

ICON_DIR = Path(__file__).resolve().parent / "icons"

# key -> (simple-icons slug, brand hex). One source, one style.
BRANDS = {
    "ts": ("typescript", "3178C6"), "js": ("javascript", "F7DF1E"), "dart": ("dart", "0175C2"),
    "java": ("openjdk", "ED8B00"), "bash": ("gnubash", "4EAA25"),
    "flutter": ("flutter", "02569B"), "reactnative": ("react", "61DAFB"), "expo": ("expo", "1C2024"),
    "firebase": ("firebase", "DD2C00"),
    "react": ("react", "61DAFB"), "nextjs": ("nextdotjs", "000000"), "htmx": ("htmx", "3366CC"),
    "figma": ("figma", "F24E1E"),
    "nodejs": ("nodedotjs", "5FA04E"), "nestjs": ("nestjs", "E0234E"), "express": ("express", "0A0A0A"),
    "flask": ("flask", "3BABC3"),
    "postgres": ("postgresql", "4169E1"), "mysql": ("mysql", "4479A1"),
    "mssql": ("microsoftsqlserver", "CC2927"), "sqlite": ("sqlite", "003B57"),
    "mongodb": ("mongodb", "47A248"), "supabase": ("supabase", "3FCF8E"),
    "aws": ("amazonwebservices", "FF9900"), "azure": ("microsoftazure", "0078D4"),
    "alibaba": ("alibabacloud", "FF6A00"), "hetzner": ("hetzner", "D50C2D"),
    "frappe": ("frappe", "0089FF"), "vercel": ("vercel", "000000"),
    "git": ("git", "F03C2E"), "github": ("github", "181717"), "postman": ("postman", "FF6C37"),
    "graphql": ("graphql", "E10098"), "githubactions": ("githubactions", "2088FF"),
    "linkedin": ("linkedin", "0A66C2"), "instagram": ("instagram", "FF0069"), "gmail": ("gmail", "EA4335"),
}
TILE = {"dark": ("#1E2530", "#2C3440"), "light": ("#FFFFFF", "#D8DEE4")}


def _lum(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]


def contrast(a: str, b: str) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def readable(color: str, bg: str, theme: str, minimum: float = 3.0) -> str:
    """Nudge a brand colour toward white (dark theme) or black (light) until legible."""
    step = 1.0
    out = color
    while contrast(out, bg) < minimum and step < 2.0:
        step += 0.06
        out = shade(color, step) if theme == "dark" else shade(color, 2 - step)
    return out


def _path(key: str) -> str:
    slug, _ = BRANDS[key]
    raw = (ICON_DIR / f"{slug}.svg").read_text()
    return re.search(r'<path d="([^"]+)"', raw).group(1)


# Hand-picked where the formula would muddy a brand colour.
OVERRIDES = {("js", "light"): "#E0B800"}


def brand_color(key: str, theme: str, bg: str) -> str:
    if (key, theme) in OVERRIDES:
        return OVERRIDES[(key, theme)]
    base = "#" + BRANDS[key][1]
    if _lum(base) < 0.03:       # black marks (Next.js, Vercel, GitHub…) flip to the text colour
        return THEMES[theme]["text"]
    return readable(base, bg, theme)


def brand_glyph(key: str, theme: str, x: float, y: float, size: float, bg: str) -> str:
    color = brand_color(key, theme, bg)
    k = size / 24
    return f'<path transform="translate({x:g} {y:g}) scale({k:g})" fill="{color}" d="{_path(key)}"/>'


def brand_tile(key: str, theme: str, x: float, y: float, size: float) -> str:
    fill, stroke = TILE[theme]
    inner = size * 0.54
    off = (size - inner) / 2
    return (f'<rect x="{x + .5:g}" y="{y + .5:g}" width="{size - 1:g}" height="{size - 1:g}" '
            f'rx="{size * 0.26:g}" fill="{fill}" stroke="{stroke}"/>'
            + brand_glyph(key, theme, x + off, y + off, inner, fill))
