"""kind: journey, the life of one item, told one stop at a time.

Each stop is a frame: a small rail on top shows where the item is (stops grouped
under the component that runs them), one or two excerpts show the code's work on
the item's real values, and one plain sentence says what happened to it. An item
that is dropped gets an x on the rail from that stop on."""

from __future__ import annotations

from .base import Canvas, provenance_text, text_w, wrap

W, H = 1200, 600
M = 56
SAY_W = 340
LINE_H = 21
PANEL_GAP = 14


def _clip(s, width, size=12.5):
    s = str(s)
    if text_w(s, size, 600, True) <= width:
        return s, False
    while s and text_w(s + "…", size, 600, True) > width:
        s = s[:-1]
    return s + "…", True


def lines(panel):
    ls = panel.get("lines") or []
    if isinstance(ls, str):
        ls = ls.rstrip("\n").split("\n")
    return ls


def rail_stops(spec):
    return [s for s in spec["stops"] if not s.get("at")]


def frames(spec):
    return len(spec["stops"])


def render(spec, p, linker, frame=0):
    stops = spec["stops"]
    st = stops[frame]
    c = Canvas(p)
    c.clipped = []

    c.add(c.text("title", M, 64, spec.get("title", ""), 26, 600))

    # rail
    rail = rail_stops(spec)
    idx = {s["id"]: i for i, s in enumerate(rail)}
    here = idx[st.get("at") or st["id"]]
    span = W - 2 * M - 40
    step = span / max(1, len(rail) - 1)
    xs = [M + 20 + i * step for i in range(len(rail))]
    y_stage, y_dot, y_lab = 112, 146, 172
    for g in spec.get("stages") or []:
        mine = [i for i, s in enumerate(rail) if s.get("stage") == g["id"]]
        if not mine:
            continue
        x0, x1 = xs[mine[0]] - 16, xs[mine[-1]] + 16
        c.add(c.rect(f"stage-{g['id']}-rule", x0, y_stage + 8, x1 - x0, 1, p["rule"], record=False, r=0))
        c.add(c.text(f"stage-{g['id']}-label", (x0 + x1) / 2, y_stage, g.get("label", g["id"]).upper(), 10, 600,
                     p["faint"], "middle"))
    c.add(c.rect("rail-line", xs[0], y_dot - 0.5, xs[-1] - xs[0], 1, p["rule"], record=False, r=0))
    seen = {s["id"] for s in stops[: frame + 1]}
    dropped = {s.get("at") or s["id"] for s in stops if s.get("drop") and s["id"] in seen}
    for i, (s, x) in enumerate(zip(rail, xs)):
        cur = i == here
        if cur:
            dot = f'<circle cx="{x:.1f}" cy="{y_dot}" r="8" fill="{p["accent"]}"/>'
        else:
            dot = (f'<circle cx="{x:.1f}" cy="{y_dot}" r="5" fill="{p["bg"]}" '
                   f'stroke="{p["deny"] if s.get("call") else p["muted"]}" stroke-width="1.4"/>')
        if s["id"] in dropped:
            d, yy = 4.5, y_dot - 20
            dot += (f'<path d="M{x - d:.1f},{yy - d} L{x + d:.1f},{yy + d} M{x + d:.1f},{yy - d} '
                    f'L{x - d:.1f},{yy + d}" stroke="{p["deny"]}" stroke-width="2" stroke-linecap="round"/>')
        dot += c.text(f"stop-{s['id']}-label", x, y_lab, s.get("label", s["id"]), 11.5, 600 if cur else 400,
                      p["text"] if cur else p["muted"], "middle")
        c.group(f"stop-{s['id']}", dot, linker(s.get("ref")), s.get("ref"))

    # excerpts and the sentence
    say = st.get("say")
    top = 216
    area = W - 2 * M - (SAY_W + 36 if say else 0)
    panels = st.get("panels") or []
    pw = (area - PANEL_GAP * (len(panels) - 1)) / max(1, len(panels))
    for k, pn in enumerate(panels):
        x = M + k * (pw + PANEL_GAP)
        ls = lines(pn)
        ph = 46 + LINE_H * len(ls) + 14
        pid = f"panel-{k}"
        inner = c.rect(f"{pid}-card", x, top, pw, ph, p["zebra"], p["stroke"], 1, 4)
        inner += c.text(f"{pid}-title", x + 14, top + 20, (pn.get("title") or "").upper(), 10.5, 600, p["muted"])
        for j, ln in enumerate(ls):
            hl = ln.startswith("!")
            txt = ln[1:] if hl else ln
            txt, cut = _clip(txt, pw - 28, 14)
            txt = txt.replace(" ", " ")   # keep the excerpt's alignment
            if cut:
                c.clipped.append(f"stop '{st['id']}' panel {k + 1} line {j + 1}")
            ly = top + 50 + LINE_H * j
            if hl:
                inner += c.rect(f"{pid}-hl{j}", x + 1, ly - 10.5, pw - 2, LINE_H, p["accentbg"], record=False, r=0)
            inner += c.text(f"{pid}-l{j}", x + 14, ly, txt, 14, 600 if hl else 500, p["text"], mono=True,
                            record=False)
        if pn.get("caption"):
            inner += c.text(f"{pid}-caption", x, top + ph + 20, pn["caption"], 12, 500, p["faint"], mono=True)
        c.group(pid, inner, linker(pn.get("ref")), pn.get("ref"))
    if say:
        sx = W - M - SAY_W
        sl = wrap(say, SAY_W - 18, 18, 400, max_lines=7)
        c.add(c.rect("say-bar", sx, top, 2, 27 * len(sl) + 2, p["accent"], record=False, r=0))
        c.add(c.text("say", sx + 18, top + 16, sl, 18, 400, p["text"], lh=27))

    foot = " · ".join(x for x in (spec.get("note"), provenance_text(spec)) if x)
    c.add(c.rect("footer-rule", M, H - 46, W - 2 * M, 1, p["rule"], record=False, r=0))
    if foot:
        fl = wrap(foot, W - 2 * M - 90, 11, 500, max_lines=1)
        c.add(c.text("footnote", M, H - 26, fl, 11, 500, p["faint"], mono=True))
    c.add(c.text("frame-n", W - M, H - 26, f"{frame + 1} / {len(stops)}", 11, 500, p["faint"], "end", mono=True))
    return c, W, H
