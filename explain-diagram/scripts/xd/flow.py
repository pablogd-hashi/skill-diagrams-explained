"""kind: flow, a traced scenario. Lanes across the top, numbered steps down the
page, and a notes column on the right that says what each step means and where
it lives in the code. With `status` on steps it becomes a PR delta."""

from __future__ import annotations

from .base import (Canvas, footer_block, header_block, legend_block, looks_like_code, n,
                   text_w, wrap)

M = 40
TILE = 44
LANE_MAXW = 150
NOTE_W = 380
ROW_MIN = 50


def _lane_metrics(lane):
    label = wrap(lane.get("label", lane["id"]), LANE_MAXW, 14, 600, max_lines=2)
    tech = lane.get("tech")
    tech_l = wrap(tech, LANE_MAXW + 20, 12, 400, max_lines=1) if tech else []
    w = max([TILE] + [text_w(l, 14, 600) for l in label] + [text_w(l, 12) for l in tech_l])
    return label, tech_l, w


def _step_label(s):
    lab = str(s.get("label", ""))
    mono = s.get("mono", looks_like_code(lab))
    return lab, mono, (12.5 if mono else 13)


def render(spec, p, linker):
    lanes = spec["lanes"]
    steps = spec["steps"]
    idx = {l["id"]: i for i, l in enumerate(lanes)}
    groups = {g["id"]: g for g in spec.get("groups", [])}
    c = Canvas(p)

    # ---- lane widths and gaps
    lm = [_lane_metrics(l) for l in lanes]
    hw = [m[2] for m in lm]
    gaps = []
    for k in range(len(lanes) - 1):
        g = max(hw[k] / 2 + hw[k + 1] / 2 + 30, 120)
        if lanes[k].get("group") != lanes[k + 1].get("group"):
            g += 24
        gaps.append(g)
    right_ext = 0
    spans = []
    for s in steps:
        a = idx[s["from"]]
        b = idx[s.get("to", s["from"])]
        lab, mono, size = _step_label(s)
        lw = text_w(lab, size, 500, mono)
        if a == b:
            need = 42 + lw + 16
            if a < len(gaps):
                gaps[a] = max(gaps[a], need)
            else:
                right_ext = max(right_ext, need)
        else:
            spans.append((min(a, b), max(a, b), lw + 64))
    for lo, hi, need in sorted(spans, key=lambda t: t[1] - t[0]):
        have = sum(gaps[lo:hi])
        if have < need:
            extra = (need - have) / (hi - lo)
            for k in range(lo, hi):
                gaps[k] += extra

    left = M + max(hw[0] / 2, 0) + (16 if lanes[0].get("group") else 0)
    xs = [left]
    for g in gaps:
        xs.append(xs[-1] + g)
    last_half = max(hw[-1] / 2 + (16 if lanes[-1].get("group") else 0), right_ext)
    # Notes live in the numbered key (HTML, Markdown) unless the spec asks for them on the figure:
    # the drawing keeps names, numbers and short labels only.
    on_fig = spec.get("notes", "key") == "figure"
    notes_x = xs[-1] + last_half + 44
    width = (notes_x + NOTE_W + 30 + M) if on_fig else (xs[-1] + last_half + M + 20)

    # ---- header
    y = header_block(c, spec, M, M - 6, width - 2 * M)
    top = y + 14  # top of lane tiles

    # ---- pre-compute rows
    rows = []
    cy = top + TILE + 14 + 20 * 2 + 18 + 26
    max_label_lines = max(len(m[0]) for m in lm)
    any_tech = any(m[1] for m in lm)
    header_bottom = top + TILE + 12 + 19 * max_label_lines + (17 if any_tech else 0)
    cy = header_bottom + 30
    num = 0
    for s in steps:
        if s.get("phase"):
            rows.append(("phase", s["phase"], cy))
            cy += 36
        note = s.get("note", "")
        nl = wrap(note, NOTE_W - 28, 13, 400, max_lines=3) if (note and on_fig) else []
        extra = 1 if on_fig and (s.get("ref") or s.get("was")) else 0
        h = max(ROW_MIN, 18 * len(nl) + 17 * extra + 18)
        if s.get("status") != "removed":
            num += 1
            k = s.get("n", num)
        else:
            k = "–"
        rows.append(("step", s, cy, h, nl, k))
        cy += h
    body_bottom = cy

    # ---- groups (behind everything)
    seen = []
    for i, l in enumerate(lanes):
        gid = l.get("group")
        if gid and gid not in seen:
            seen.append(gid)
            members = [j for j, m in enumerate(lanes) if m.get("group") == gid]
            lo, hi = min(members), max(members)
            x0 = xs[lo] - hw[lo] / 2 - 16
            x1 = xs[hi] + hw[hi] / 2 + 16
            g = groups.get(gid, {"label": gid})
            y0 = top - 22
            c.add(c.rect(f"group-{gid}", x0, y0, x1 - x0, body_bottom + 8 - y0, p["group"], p["groupstroke"],
                         1.1, 6, "6 5", record=False))
            lab = g.get("label", gid)
            tw = text_w(lab, 12, 500)
            c.add(c.rect(f"group-{gid}-labelbg", x0 + 12, y0 - 9, tw + 12, 18, p["bg"], record=False, r=2))
            c.add(c.text(f"group-{gid}-label", x0 + 18, y0, lab, 12, 500, p["muted"]))

    # ---- row tints for PR deltas
    for r in rows:
        if r[0] == "step" and r[1].get("status") in ("added", "removed", "changed"):
            s, ry, h = r[1], r[2], r[3]
            c.add(c.rect(f"tint-{id(s)}", M - 12, ry, width - 2 * M + 24, h - 4, p[s["status"] + "bg"],
                         record=False, r=4))

    # ---- lifelines
    for i, l in enumerate(lanes):
        c.add(c.line(f"life-{l['id']}", [(xs[i], header_bottom + 6), (xs[i], body_bottom + 4)], p["life"], 1.2,
                     "4 5", end="none", record=False))

    # ---- lane headers
    for i, l in enumerate(lanes):
        label, tech, _ = lm[i]
        cx = xs[i]
        st = l.get("status")
        stroke = p["accent"] if l.get("focus") else {"added": p["added"], "removed": p["removed"],
                                                      "changed": p["changed"]}.get(st, p["stroke"])
        sw = 2 if (l.get("focus") or st) else 1.2
        ic = p["accent"] if l.get("focus") else p["text"]
        inner = c.rect(f"lane-{l['id']}-tile", cx - TILE / 2, top, TILE, TILE, p["tile"], stroke, sw, 6)
        inner += c.icon(l.get("icon") or "box", cx - 12, top + 10, 24, ic)
        inner += c.text(f"lane-{l['id']}-label", cx, top + TILE + 14, label, 14, 600, anchor="middle", lh=19)
        if tech:
            inner += c.text(f"lane-{l['id']}-tech", cx, top + TILE + 14 + 19 * len(label), tech, 12, 400,
                            p["muted"], "middle")
        if st in ("added", "removed"):
            tag = "new" if st == "added" else "gone"
            inner += c.text(f"lane-{l['id']}-tag", cx + TILE / 2 + 4, top + 4, tag, 11, 700, p[st])
        c.group(f"lane-{l['id']}", inner, linker(l.get("ref")), l.get("ref"))

    # ---- steps
    for r in rows:
        if r[0] == "phase":
            _, label, ry = r
            c.add(c.rect(f"phase-rule-{ry}", M - 12, ry + 18, width - 2 * M + 24, 1, p["rule"], record=False, r=0))
            tw = text_w(label.upper(), 11.5, 700)
            c.add(c.rect(f"phase-bg-{ry}", M - 12, ry + 9, tw + 16, 18, p["bg"], record=False, r=2))
            c.add(c.text(f"phase-{ry}", M - 4, ry + 18, label.upper(), 11.5, 700, p["muted"]))
            continue
        _, s, ry, h, nl, k = r
        sid = s.get("id") or f"step-{k}"
        a, b = idx[s["from"]], idx[s.get("to", s["from"])]
        ay = ry + 26
        status = s.get("status")
        outcome = s.get("outcome")
        kind = s.get("kind", "self" if a == b else "call")
        color = {"deny": p["deny"], "error": p["warn"]}.get(outcome, p["line"])
        if status in ("added", "removed", "changed") and not outcome:
            color = p[status]
        dash = {"return": "5 4", "async": "1.5 3.5"}.get(kind)
        if status == "removed":
            dash = "5 4"
        end = "bar" if outcome in ("deny", "error") else ("open" if kind == "return" else "arrow")
        lab, mono, size = _step_label(s)
        lab_color = color if (outcome or status) else p["text"]
        op = 0.75 if status == "removed" else None
        inner = ""
        if a == b:
            x0 = xs[a]
            pts = [(x0 + 10, ay), (x0 + 32, ay), (x0 + 32, ay + 16), (x0 + 4, ay + 16)]
            inner += c.line(f"{sid}-line", pts, color, 1.5, dash, end=end, opacity=op)
            inner += c.text(f"{sid}-label", x0 + 42, ay + 8, lab, size, 500, lab_color, mono=mono,
                            strike=status == "removed")
        else:
            x0, x1 = xs[a], xs[b]
            d = 1 if x1 > x0 else -1
            inner += c.line(f"{sid}-line", [(x0 + d * 11, ay), (x1 - d * 2, ay)], color, 1.5, dash, end=end,
                            opacity=op)
            inner += c.text(f"{sid}-label", (x0 + x1) / 2, ay - 12, lab, size, 500, lab_color, "middle", mono=mono,
                            strike=status == "removed")
        bfill = color if (outcome or status) else None
        inner += c.badge(k, xs[a], ay, fill=bfill, color=p["bg"] if bfill else None)
        c.shapes.append((f"{sid}-badge", xs[a] - 10, ay - 10, xs[a] + 10, ay + 10))

        if not on_fig:
            c.group(sid, inner, linker(s.get("ref")), s.get("ref"))
            continue
        # note column
        nx = notes_x
        inner += c.badge(k, nx + 10, ry + 17, fill=bfill, color=p["bg"] if bfill else None)
        ty = ry + 17
        if nl:
            inner += c.text(f"{sid}-note", nx + 28, ty, nl, 13, 400, p["text"], lh=18,
                            strike=status == "removed")
            ty += 18 * len(nl)
        if s.get("was"):
            inner += c.text(f"{sid}-was", nx + 28, ty, f"was: {s['was']}", 12, 400, p["muted"], strike=True,
                            mono=looks_like_code(s["was"]))
            ty += 17
        elif s.get("ref"):
            inner += c.text(f"{sid}-ref", nx + 28, ty, short_ref(s["ref"]), 11.5, 500, p["faint"], mono=True)
        c.group(sid, inner, linker(s.get("ref")), s.get("ref"))

    y = body_bottom + 22
    y = legend_block(c, flow_legend(spec, p), M, y, width - 2 * M)
    y = footer_block(c, spec, M, y + 4, width - 2 * M)
    height = y + M - 14
    return c, width, height


def short_ref(ref):
    s = str(ref)
    return s if len(s) <= 52 else "…" + s[-51:]


def flow_legend(spec, p):
    steps = spec["steps"]
    kinds = {s.get("kind") for s in steps}
    outs = {s.get("outcome") for s in steps}
    sts = {s.get("status") for s in steps}
    items = []
    if "return" in kinds:
        items.append(("l-dash", "reply", p["line"]))
    if "async" in kinds:
        items.append(("l-dot", "async / background", p["line"]))
    if "deny" in outs:
        items.append(("l-bar", "denied, flow stops", p["deny"]))
    if "error" in outs:
        items.append(("l-bar", "fails", p["warn"]))
    for st, lab in (("added", "added by this change"), ("changed", "changed by this change"),
                    ("removed", "removed by this change")):
        if st in sts:
            items.append(("swatch", lab, p[st + "bg"]))
    if items:
        items.insert(0, ("line", "call", p["line"]))
    return items
