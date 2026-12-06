"""Shared pieces: text metrics, icons, themes, and an SVG canvas that remembers
what it drew so the layout lint can check it afterwards."""

from __future__ import annotations

import json
import math
import os
import re
from html import escape

HERE = os.path.dirname(os.path.abspath(__file__))

FONT = "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', 'SF Mono', Menlo, Consolas, monospace"

# --------------------------------------------------------------------------- metrics
_MET = json.load(open(os.path.join(HERE, "metrics.json"), encoding="utf-8"))
SAFETY = 1.03  # fallback fonts run a little wider than Inter


def _key(mono, weight):
    if mono:
        return "Mono-700" if weight >= 600 else "Mono-500"
    return f"Inter-{min((400, 500, 600, 700), key=lambda w: abs(w - weight))}"


def text_w(s, size=14, weight=400, mono=False):
    m = _MET[_key(mono, weight)]
    adv, kern = m["adv"], m["kern"]
    w = sum(adv.get(c, adv["n"]) for c in s)
    w += sum(kern.get(s[i:i + 2], 0) for i in range(len(s) - 1))
    return w * size / 1000 * SAFETY


def wrap(s, width, size=14, weight=400, mono=False, max_lines=None):
    """Greedy word wrap. Returns a list of lines."""
    if isinstance(s, list):
        return s
    words, lines, cur = str(s).split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if cur and text_w(t, size, weight, mono) > width:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".,;") + "…"
    return lines or [""]


IDENT = re.compile(r"^[\w.$/:-]+(\(.*\))?$")


def looks_like_code(s):
    """Identifiers (read_logs, POST /v1/x, env=prod, f()) render in mono."""
    s = str(s)
    if " " in s and not re.match(r"^(GET|POST|PUT|PATCH|DELETE) /", s):
        return bool(re.match(r"^[\w.]+\(.*\)$", s))
    return bool(IDENT.match(s) or "=" in s) and any(c in s for c in "_()/.=:") and len(s) > 2


# --------------------------------------------------------------------------- icons
_ICONS = None


def icon_names():
    global _ICONS
    if _ICONS is None:
        _ICONS = json.load(open(os.path.join(HERE, "icons.json")))
    return _ICONS


ICON_ALIASES = {
    "agent": "robot", "ai": "robot", "llm": "robot", "bot": "robot",
    "person": "user", "human": "user", "operator": "user", "team": "users",
    "db": "database", "postgres": "database", "mysql": "database", "sql": "database",
    "service": "server", "vm": "server", "container": "box", "docker": "docker",
    "gateway": "network", "proxy": "network", "lb": "load-balancer",
    "secret": "key", "credential": "key", "token": "key", "policy": "shield-check",
    "auth": "lock", "queue": "queue", "cache": "layers", "file": "file-text",
    "doc": "file-text", "config": "settings", "cli": "terminal-screen", "test": "beaker",
    "tests": "beaker", "trace": "activity", "metrics": "bar-chart", "logs": "list",
    "browser": "globe", "web": "globe", "api": "api", "repo": "git-repo",
    "branch": "git-branch", "pr": "git-pull-request", "ci": "check-circle",
    "mcp": "plug", "plugin": "plug", "function": "code", "code": "code",
    "storage": "hard-drive", "bucket": "hard-drive", "event": "zap",
    "schedule": "clock", "cron": "clock", "email": "mail", "k8s": "kubernetes",
}


def icon_paths(name):
    icons = icon_names()
    if not name:
        return None
    key = name[:-3] if name.endswith("-24") else name
    key = ICON_ALIASES.get(key, key)
    if key not in icons:
        return None
    out = []
    for p in icons[key]:
        out.append((p[0], p[1], len(p) > 2 and p[2] == 1, p[3] if len(p) > 3 else None))
    return out


def search_icons(words):
    icons = icon_names()
    hits = sorted(k for k in icons if all(w in k for w in words))
    alias = [f"{a} -> {t}" for a, t in ICON_ALIASES.items() if any(w in a for w in words)]
    return hits, alias


# --------------------------------------------------------------------------- themes
BASE = {
    "light": dict(
        bg="#FFFFFF", text="#14161A", muted="#5F6672", faint="#9AA0AA", line="#3B3D45",
        stroke="#C9CDD4", rule="#E4E6EA", tile="#FFFFFF", card="#FFFFFF", group="#F7F8FA",
        groupstroke="#B4B9C2", life="#C9CDD4", badge="#14161A", badgetext="#FFFFFF",
        deny="#C8281E", ok="#12805C", warn="#B54708",
        added="#12805C", addedbg="#E7F6EF", removed="#C8281E", removedbg="#FDECEA",
        changed="#B54708", changedbg="#FEF3E2", zebra="#FAFAFB",
    ),
    "dark": dict(
        bg="#15181E", text="#EFEFF1", muted="#A3A7B0", faint="#6C717C", line="#C2C5CB",
        stroke="#4C515C", rule="#2A2E36", tile="#1B1F26", card="#1B1F26", group="#1A1E25",
        groupstroke="#565C68", life="#3A3F49", badge="#EFEFF1", badgetext="#15181E",
        deny="#F97066", ok="#47CD89", warn="#FDB022",
        added="#47CD89", addedbg="#0E2A1F", removed="#F97066", removedbg="#331614",
        changed="#FDB022", changedbg="#33260C", zebra="#181B21",
    ),
}
ACCENTS = {
    # accent = the one highlight colour (focus lane, links); accentbg its tint
    "neutral": {"light": ("#2B59C3", "#EEF3FD"), "dark": ("#7EA6F7", "#18233A")},
    "hashicorp": {"light": ("#7B42BC", "#F5EFFC"), "dark": ("#A067DA", "#211A2E")},
    "mono": {"light": ("#14161A", "#F2F3F5"), "dark": ("#EFEFF1", "#22262D")},
}


def palette(theme, mode):
    p = dict(BASE[mode])
    a, abg = ACCENTS.get(theme, ACCENTS["neutral"])[mode]
    p["accent"], p["accentbg"] = a, abg
    return p


# --------------------------------------------------------------------------- canvas
def n(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


class Canvas:
    """Collects SVG fragments plus geometry for the lint.

    texts:  (id, x0, y0, x1, y1)        bounding boxes of drawn text
    shapes: (id, x0, y0, x1, y1)        opaque shapes text must not sit on
    lines:  (id, [(x, y), ...])          connector polylines
    """

    def __init__(self, p):
        self.p = p
        self.parts = []
        self.texts, self.shapes, self.lines = [], [], []
        self.links = {}  # element id -> url

    def add(self, s):
        self.parts.append(s)

    def group(self, gid, inner, href=None, title=None):
        t = f"<title>{escape(title)}</title>" if title else ""
        g = f'<g id="{escape(gid)}">{t}{inner}</g>'
        if href:
            g = f'<a href="{escape(href)}" target="_blank">{g}</a>'
        self.add(g)

    # ---- primitives (return markup; caller decides grouping)
    def text(self, tid, x, y, lines, size=14, weight=400, color=None, anchor="start",
             mono=False, lh=None, strike=False, record=True, italic=False):
        """y is the vertical centre of the first line."""
        if isinstance(lines, str):
            lines = [lines]
        color = color or self.p["text"]
        lh = lh or round(size * 1.4)
        fam = MONO if mono else FONT
        base = y + size * 0.36
        spans = []
        for i, ln in enumerate(lines):
            spans.append(f'<tspan x="{n(x)}" y="{n(base + i * lh)}">{escape(ln)}</tspan>')
        deco = ' text-decoration="line-through"' if strike else ""
        st = ' font-style="italic"' if italic else ""
        out = (f'<text font-family="{escape(fam)}" font-size="{n(size)}" font-weight="{weight}" '
               f'fill="{color}" text-anchor="{anchor}"{deco}{st}>{"".join(spans)}</text>')
        if record:
            w = max(text_w(l, size, weight, mono) for l in lines)
            x0 = x - (w / 2 if anchor == "middle" else w if anchor == "end" else 0)
            self.texts.append((tid, x0, y - size * 0.6, x0 + w, y + (len(lines) - 1) * lh + size * 0.6))
        return out

    def rect(self, rid, x, y, w, h, fill, stroke=None, sw=1.2, r=4, dash=None, record=True, opacity=None):
        s = f' stroke="{stroke}" stroke-width="{n(sw)}"' if stroke else ""
        d = f' stroke-dasharray="{dash}"' if dash else ""
        o = f' opacity="{opacity}"' if opacity else ""
        if record:
            self.shapes.append((rid, x, y, x + w, y + h))
        return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(r)}" fill="{fill}"{s}{d}{o}/>'

    def icon(self, name, x, y, size, color):
        paths = icon_paths(name)
        if not paths:
            return ""
        s = size / 24
        out = []
        for d, fill, even, op in paths:
            f = color if fill == "currentColor" else fill
            extra = (' fill-rule="evenodd" clip-rule="evenodd"' if even else "") + (f' opacity="{op}"' if op else "")
            out.append(f'<path d="{d}" fill="{f}"{extra}/>')
        return f'<g transform="translate({n(x)} {n(y)}) scale({s:.4f})">{"".join(out)}</g>'

    def badge(self, k, cx, cy, fill=None, color=None, r=10):
        fill = fill or self.p["badge"]
        color = color or self.p["badgetext"]
        k = str(k)
        size = 11.5 if len(k) < 3 else 10
        return (f'<circle cx="{n(cx)}" cy="{n(cy)}" r="{n(r)}" fill="{fill}"/>'
                f'<text x="{n(cx)}" y="{n(cy + size * 0.36)}" font-family="{escape(FONT)}" font-size="{size}" '
                f'font-weight="700" fill="{color}" text-anchor="middle">{escape(k)}</text>')

    def line(self, lid, pts, color=None, sw=1.5, dash=None, start="none", end="arrow", record=True, opacity=None):
        """end: arrow | open | bar | none. start: dot | none."""
        color = color or self.p["line"]
        if record:
            self.lines.append((lid, list(pts)))
        d = "M" + " L".join(f"{n(x)},{n(y)}" for x, y in pts)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        op = f' opacity="{opacity}"' if opacity else ""
        out = [f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{n(sw)}"{da}{op} '
               f'stroke-linejoin="round"/>']
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        ang = math.atan2(y2 - y1, x2 - x1)
        if end in ("arrow", "open"):
            L, W = 9, 4.5
            bx, by = x2 - L * math.cos(ang), y2 - L * math.sin(ang)
            px, py = -math.sin(ang) * W, math.cos(ang) * W
            tri = f"M{n(x2)},{n(y2)} L{n(bx + px)},{n(by + py)} L{n(bx - px)},{n(by - py)} Z"
            if end == "arrow":
                out.append(f'<path d="{tri}" fill="{color}"{op}/>')
            else:
                out.append(f'<path d="M{n(bx + px)},{n(by + py)} L{n(x2)},{n(y2)} L{n(bx - px)},{n(by - py)}" '
                           f'fill="none" stroke="{color}" stroke-width="{n(sw)}"{op}/>')
        elif end == "bar":
            px, py = -math.sin(ang) * 8, math.cos(ang) * 8
            out.append(f'<path d="M{n(x2 + px)},{n(y2 + py)} L{n(x2 - px)},{n(y2 - py)}" stroke="{color}" '
                       f'stroke-width="2.5" stroke-linecap="round"/>')
        if start == "dot":
            (sx, sy) = pts[0]
            out.append(f'<circle cx="{n(sx)}" cy="{n(sy)}" r="3.5" fill="{self.p["bg"]}" stroke="{color}" '
                       f'stroke-width="{n(sw)}"{op}/>')
        return "".join(out)

    def svg(self, w, h, title, desc=""):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{n(w)}" height="{n(h)}" '
                f'viewBox="0 0 {n(w)} {n(h)}" role="img">'
                f'<title>{escape(title)}</title><desc>{escape(desc)}</desc>'
                f'<rect width="100%" height="100%" fill="{self.p["bg"]}"/>'
                + "".join(self.parts) + "</svg>")


# --------------------------------------------------------------------------- shared furniture
def header_block(c, spec, x, y, width):
    """Title and an optional lede (a fact, not the question). Returns the y below it. The question
    stays in the spec to choose and check the figure; it is not printed."""
    p = c.p
    title = spec.get("title", "")
    parts = []
    tl = wrap(title, width, 20, 600)
    parts.append(c.text("title", x, y + 10, tl, 20, 600, lh=28))
    y += 10 + 28 * (len(tl) - 1) + 22
    q = spec.get("lede")
    if q:
        ql = wrap(q, width, 14, 400)
        parts.append(c.text("question", x, y + 8, ql, 14, 400, p["muted"], lh=20))
        y += 8 + 20 * (len(ql) - 1) + 14
    c.add("".join(parts))
    return y + 22


def provenance_text(spec):
    src = spec.get("source") or {}
    bits = []
    if src.get("repo"):
        r = os.path.basename(os.path.normpath(str(src["repo"])))
        bits.append(r + (f" @ {str(src['commit'])[:7]}" if src.get("commit") else ""))
    if src.get("pr"):
        bits.append(f"PR {src['pr']}")
    if src.get("doc"):
        bits.append(str(src["doc"]))
    if src.get("brief") or src.get("kind") == "brief":
        bits.append("from a brief, not verified against code")
    return " · ".join(bits)


def footer_block(c, spec, x, y, width):
    p = c.p
    t = provenance_text(spec)
    if not t:
        return y
    c.add(c.rect("footer-rule", x, y, width, 1, p["rule"], record=False, r=0))
    c.add(c.text("provenance", x, y + 18, t, 12, 400, p["faint"]))
    return y + 34


def legend_block(c, items, x, y, width):
    """items: [(kind, label, color)] kind: line|l-dash|l-dot|l-bar|swatch, or a mark kind"""
    if not items:
        return y
    p = c.p
    cx = x
    out = []
    for i, item in enumerate(items):
        kind, label, color = item[:3]
        mark_text = item[3] if len(item) > 3 else None
        sw = 26
        if kind == "text" and mark_text:
            sw = max(26, text_w(str(mark_text), 12, 600, True) + 12)
        if cx + sw + 8 + text_w(label, 12.5) > x + width:
            cx = x
            y += 22
        my = y + 8
        if kind in ("line", "l-dash", "l-dot", "l-bar"):
            dash = {"l-dash": "5 4", "l-dot": "1.5 3.5"}.get(kind)
            out.append(c.line(f"legend-{i}", [(cx, my), (cx + sw, my)], color, 1.5, dash,
                              end="bar" if kind == "l-bar" else "arrow", record=False))
        elif kind == "swatch":
            out.append(c.rect(f"legend-{i}", cx, my - 7, sw, 14, color, record=False, r=3))
        else:
            out.append(mark_svg(c, kind, cx + sw / 2, my, color, mark_text))
        out.append(c.text(f"legend-t{i}", cx + sw + 8, my, label, 12.5, 400, p["muted"], record=False))
        cx += sw + 8 + text_w(label, 12.5) + 26
    c.add("".join(out))
    return y + 30


def mark_svg(c, kind, cx, cy, color, label=None):
    p = c.p
    if kind == "dot":
        return f'<circle cx="{n(cx)}" cy="{n(cy)}" r="7" fill="{color}"/>'
    if kind == "ring":
        return f'<circle cx="{n(cx)}" cy="{n(cy)}" r="6.5" fill="none" stroke="{color}" stroke-width="2"/>'
    if kind == "half":
        return (f'<circle cx="{n(cx)}" cy="{n(cy)}" r="6.5" fill="none" stroke="{color}" stroke-width="2"/>'
                f'<path d="M{n(cx)},{n(cy - 6.5)} A6.5,6.5 0 0 1 {n(cx)},{n(cy + 6.5)} Z" fill="{color}"/>')
    if kind == "cross":
        d = 5.5
        return (f'<path d="M{n(cx - d)},{n(cy - d)} L{n(cx + d)},{n(cy + d)} M{n(cx + d)},{n(cy - d)} '
                f'L{n(cx - d)},{n(cy + d)}" stroke="{color}" stroke-width="2.4" stroke-linecap="round"/>')
    if kind == "check":
        return (f'<path d="M{n(cx - 6)},{n(cy)} L{n(cx - 1.5)},{n(cy + 4.5)} L{n(cx + 6.5)},{n(cy - 5)}" '
                f'fill="none" stroke="{color}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>')
    if kind == "dash":
        return f'<path d="M{n(cx - 6)},{n(cy)} L{n(cx + 6)},{n(cy)}" stroke="{color}" stroke-width="2" stroke-linecap="round"/>'
    if kind == "text":
        lab = str(label or "")
        w = text_w(lab, 12, 600, True) + 12
        return (f'<rect x="{n(cx - w / 2)}" y="{n(cy - 10)}" width="{n(w)}" height="20" rx="10" fill="none" '
                f'stroke="{color}" stroke-width="1.2"/>'
                + c.text("mark", cx, cy, lab, 12, 600, color, "middle", mono=True, record=False))
    return ""


def tone(p, name):
    return {"accent": p["accent"], "ok": p["ok"], "deny": p["deny"], "warn": p["warn"],
            "muted": p["faint"], "text": p["text"]}.get(name or "text", p["text"])
