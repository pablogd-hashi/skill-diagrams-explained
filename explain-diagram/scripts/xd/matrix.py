"""kind: matrix. Rows x columns with a mark in each cell. Answers questions such
as "which layer stops which call", "who reads and writes which store", or
"which tests cover which path"."""

from __future__ import annotations

from .base import (Canvas, footer_block, header_block, legend_block, mark_svg, text_w, tone,
                   wrap)

M = 40
ROW_LABEL_MAX = 300
COL_MAX = 150

DEFAULT_LEGEND = {
    "yes": {"label": "yes", "mark": "dot", "tone": "text"},
    "no": {"label": "no", "mark": "dash", "tone": "muted"},
    "partial": {"label": "partly", "mark": "half", "tone": "text"},
}


def _cell(v):
    if isinstance(v, dict):
        return v.get("v"), v.get("note"), v.get("ref")
    return v, None, None


def render(spec, p, linker):
    rows, cols = spec["rows"], spec["cols"]
    legend = spec.get("legend") or DEFAULT_LEGEND
    cells = spec.get("cells", {})
    c = Canvas(p)

    # widths
    rl = []
    for r in rows:
        lab = wrap(r.get("label", r["id"]), ROW_LABEL_MAX, 14, 600, max_lines=2)
        note = wrap(r["note"], ROW_LABEL_MAX, 12.5, 400, max_lines=2) if r.get("note") else []
        rl.append((lab, note))
    row_w = max(max(text_w(x, 14, 600) for x in lab) for lab, _ in rl)
    row_w = max(row_w, max((text_w(x, 12.5) for _, nt in rl for x in nt), default=0), 160)
    row_w = min(row_w, ROW_LABEL_MAX) + 24

    cl = []
    for col in cols:
        lab = wrap(col.get("label", col["id"]), COL_MAX - 16, 13.5, 600, max_lines=2)
        tech = wrap(col["tech"], COL_MAX - 16, 12, 400, max_lines=1) if col.get("tech") else []
        cw = max([96] + [text_w(x, 13.5, 600) + 24 for x in lab] + [text_w(x, 12) + 24 for x in tech])
        # cell notes widen the column
        for r in rows:
            _, nt, _ = _cell(cells.get(r["id"], {}).get(col["id"]))
            if nt:
                cw = max(cw, min(text_w(str(nt), 11.5, 500, True) + 20, COL_MAX + 40))
        cl.append((lab, tech, cw))

    width = M + row_w + sum(x[2] for x in cl) + M
    y = header_block(c, spec, M, M - 6, width - 2 * M)

    # column headers
    any_tech = any(t for _, t, _ in cl)
    max_lab = max(len(l) for l, _, _ in cl)
    hdr_h = 40 + 8 + 18 * max_lab + (16 if any_tech else 0)
    x = M + row_w
    col_x = []
    for col, (lab, tech, cw) in zip(cols, cl):
        cx = x + cw / 2
        col_x.append(cx)
        inner = ""
        top = y
        if col.get("icon"):
            stroke = p["accent"] if col.get("focus") else p["stroke"]
            inner += c.rect(f"col-{col['id']}-tile", cx - 18, top, 36, 36, p["tile"], stroke, 1.2, 5)
            inner += c.icon(col["icon"], cx - 10, top + 8, 20, p["accent"] if col.get("focus") else p["text"])
            ly = top + 50
        else:
            ly = top + hdr_h - 18 * len(lab) - (16 if any_tech else 0) - 6
        inner += c.text(f"col-{col['id']}-label", cx, ly, lab, 13.5, 600, anchor="middle", lh=18)
        if tech:
            inner += c.text(f"col-{col['id']}-tech", cx, ly + 18 * len(lab), tech, 12, 400, p["muted"], "middle")
        c.group(f"col-{col['id']}", inner, linker(col.get("ref")), col.get("ref"))
        x += cw
    y += hdr_h + 8
    c.add(c.rect("hdr-rule", M, y - 1, width - 2 * M, 1.5, p["text"], record=False, r=0))

    # rows
    for i, (r, (lab, note)) in enumerate(zip(rows, rl)):
        h = max(48, 14 + 19 * len(lab) + 17 * len(note) + 10)
        has_cell_note = any(_cell(cells.get(r["id"], {}).get(col["id"]))[1] for col in cols)
        if has_cell_note:
            h = max(h, 56)
        if i % 2 == 1:
            c.add(c.rect(f"zebra-{i}", M, y, width - 2 * M, h, p["zebra"], record=False, r=0))
        ly = y + 18 if (note or has_cell_note or len(lab) > 1) else y + h / 2
        inner = c.text(f"row-{r['id']}-label", M + 8, ly, lab, 14, 600, lh=19)
        if note:
            inner += c.text(f"row-{r['id']}-note", M + 8, y + 18 + 19 * len(lab), note, 12.5, 400, p["muted"], lh=17)
        c.group(f"row-{r['id']}", inner, linker(r.get("ref")), r.get("ref"))
        cy = y + (h / 2 if not has_cell_note else 22)
        for col, cx in zip(cols, col_x):
            v, nt, ref = _cell(cells.get(r["id"], {}).get(col["id"]))
            if v is None:
                continue
            lg = legend.get(str(v), {"label": str(v), "mark": "text"})
            color = tone(p, lg.get("tone"))
            inner = mark_svg(c, lg.get("mark", "text"), cx, cy, color, lg.get("text", v))
            if nt:
                inner += c.text(f"cell-{r['id']}-{col['id']}-note", cx, cy + 20, str(nt), 11.5, 500, p["muted"],
                                "middle", mono=True)
            c.group(f"cell-{r['id']}-{col['id']}", inner, linker(ref), ref)
        y += h
        c.add(c.rect(f"row-rule-{i}", M, y - 0.5, width - 2 * M, 1, p["rule"], record=False, r=0))

    y += 20
    items = [(lg.get("mark", "text"), lg.get("label", k), tone(p, lg.get("tone")), str(lg.get("text", k)))
             for k, lg in legend.items()]
    y = legend_block(c, items, M, y, width - 2 * M)
    y = footer_block(c, spec, M, y + 4, width - 2 * M)
    return c, width, y + M - 14
