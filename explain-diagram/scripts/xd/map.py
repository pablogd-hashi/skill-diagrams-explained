"""kind: map. Components in ordered columns, grouped by boundary, with labelled
orthogonal edges. Answers "what are the parts, where do they run, and who
talks to whom". Layout is column-based on purpose: the author decides the
reading order; the renderer only stacks and routes."""

from __future__ import annotations

from .base import Canvas, footer_block, header_block, legend_block, looks_like_code, text_w, wrap

M = 40
TILE = 32
PORT = 28
CH = 14  # spacing between parallel channels


def _edge_label(e):
    lab = str(e.get("label", ""))
    mono = e.get("mono", looks_like_code(lab))
    return lab, mono, (12 if mono else 12.5)


def render(spec, p, linker):
    cols = spec["columns"]
    cidx = {c["id"]: i for i, c in enumerate(cols)}
    nodes = spec["nodes"]
    nmap = {nd["id"]: nd for nd in nodes}
    groups = {g["id"]: g for g in spec.get("groups", [])}
    edges = spec.get("edges", [])
    c = Canvas(p)

    # ---- order nodes per column, groups kept together
    percol = [[] for _ in cols]
    for nd in nodes:
        percol[cidx[nd["column"]]].append(nd)
    for k, lst in enumerate(percol):
        seen, out = set(), []
        for nd in lst:
            g = nd.get("group")
            if not g:
                out.append(nd)
            elif g not in seen:
                seen.add(g)
                out += [m for m in lst if m.get("group") == g]
        percol[k] = out
    if spec.get("layout") != "fixed":
        percol = _reorder(percol, edges)
    pos = {}
    for k, lst in enumerate(percol):
        for i, nd in enumerate(lst):
            pos[nd["id"]] = (k, i)

    # ---- edge sides
    ports = {}  # (node, side) -> [edge index]
    einfo = []
    for i, e in enumerate(edges):
        s, d = pos[e["from"]][0], pos[e["to"]][0]
        if s < d:
            ss, ds, typ = "R", "L", "fwd"
        elif s > d:
            ss, ds, typ = "L", "R", "back"
        else:
            ss, ds, typ = "R", "R", "same"
        einfo.append(dict(s=s, d=d, ss=ss, ds=ds, typ=typ))
        ports.setdefault((e["from"], ss), []).append(i)
        ports.setdefault((e["to"], ds), []).append(i)

    # ---- card sizes
    card = {}
    for nd in nodes:
        lab = wrap(nd.get("label", nd["id"]), 190, 14, 600, max_lines=2)
        tech = wrap(nd["tech"], 190, 12, 400, max_lines=1) if nd.get("tech") else []
        w = 12 + TILE + 12 + max([text_w(x, 14, 600) for x in lab] + [text_w(x, 12) for x in tech]) + 16
        np_ = max(len(ports.get((nd["id"], "L"), [])), len(ports.get((nd["id"], "R"), [])))
        h = max(56, 19 * len(lab) + (16 if tech else 0) + 22, PORT * np_ + 16)
        card[nd["id"]] = dict(lab=lab, tech=tech, w=w, h=h)
    colw = [max([card[nd["id"]]["w"] for nd in lst] + [160]) for lst in percol]
    for lst, w in zip(percol, colw):
        for nd in lst:
            card[nd["id"]]["w"] = w

    # ---- gaps: label zone + channels
    gap_fwd_lab = [0.0] * len(cols)
    gap_back_lab = [0.0] * len(cols)
    gap_fwd_n = [0] * len(cols)
    gap_back_n = [0] * len(cols)
    for i, (e, inf) in enumerate(zip(edges, einfo)):
        lab, mono, size = _edge_label(e)
        lw = text_w(lab, size, 500, mono) if lab else 0
        if inf["typ"] in ("fwd", "same"):
            gap_fwd_lab[inf["s"]] = max(gap_fwd_lab[inf["s"]], lw if inf["typ"] == "fwd" else lw + 10)
            inf["slot"] = gap_fwd_n[inf["s"]]
            gap_fwd_n[inf["s"]] += 1
        else:
            g = inf["s"] - 1
            gap_back_lab[g] = max(gap_back_lab[g], lw)
            inf["slot"] = gap_back_n[g]
            gap_back_n[g] += 1
    gapw = []
    for k in range(len(cols)):
        w = 0
        if gap_fwd_n[k]:
            w += 16 + gap_fwd_lab[k] + 14 + CH * gap_fwd_n[k]
        if gap_back_n[k]:
            w += 16 + gap_back_lab[k] + 14 + CH * gap_back_n[k]
        gapw.append(max(w + 28, 110))
    colx = [M]
    for k in range(1, len(cols)):
        colx.append(colx[-1] + colw[k - 1] + gapw[k - 1])
    right = colx[-1] + colw[-1] + (gapw[-1] if gap_fwd_n[-1] else 0)
    width = right + M

    # ---- vertical stacking
    y = header_block(c, spec, M, M - 6, width - 2 * M)
    head_y = y
    top = y + 58
    colh = []
    layout = []
    for k, lst in enumerate(percol):
        yy, prev_g, boxes = 0, None, []
        for nd in lst:
            g = nd.get("group")
            if g != prev_g:
                if prev_g:
                    yy += 18
                if g:
                    yy += 34
            boxes.append((nd, yy))
            yy += card[nd["id"]]["h"] + 26
            prev_g = g
        if prev_g:
            yy += 18
        colh.append(yy - 26)
        layout.append(boxes)
    H = max(colh)
    geo = {}
    for k, boxes in enumerate(layout):
        off = top + (H - colh[k]) / 2 if spec.get("align", "center") == "center" else top
        for nd, yy in boxes:
            cd = card[nd["id"]]
            geo[nd["id"]] = (colx[k], off + yy, cd["w"], cd["h"])
    bottom = top + H

    # ---- column headers
    for k, col in enumerate(cols):
        x0, w = colx[k], colw[k]
        c.add(c.rect(f"col-{col['id']}-rule", x0, head_y, w, 2, p["text"], record=False, r=0))
        c.add(c.text(f"col-{col['id']}-label", x0, head_y + 22, col.get("label", col["id"]), 15, 600))

    # ---- groups
    for gid, g in groups.items():
        members = [geo[nd["id"]] for nd in nodes if nd.get("group") == gid]
        if not members:
            continue
        x0 = min(m[0] for m in members) - 14
        x1 = max(m[0] + m[2] for m in members) + 14
        y0 = min(m[1] for m in members) - 30
        y1 = max(m[1] + m[3] for m in members) + 14
        c.add(c.rect(f"group-{gid}", x0, y0, x1 - x0, y1 - y0, p["group"], p["groupstroke"], 1.1, 6, "6 5",
                     record=False))
        c.add(c.text(f"group-{gid}-label", x0 + 12, y0 + 15, g.get("label", gid), 12, 500, p["muted"]))

    # ---- ports: spread along the side, then straighten nearly aligned edges
    PY = {}
    for (node, side), lst in ports.items():
        def other(i, node=node):
            e = edges[i]
            o = e["to"] if e["from"] == node else e["from"]
            return geo[o][1] + geo[o][3] / 2
        lst = sorted(lst, key=other)
        x, y_, w, h = geo[node]
        span = PORT * (len(lst) - 1)
        for k, ei in enumerate(lst):
            PY[(node, side, ei)] = y_ + h / 2 - span / 2 + k * PORT

    def _free(node, side, ei, y):
        x, y_, w, h = geo[node]
        if not (y_ + 12 <= y <= y_ + h - 12):
            return False
        return all(abs(v - y) >= PORT - 4 for (n_, s_, e_), v in PY.items() if n_ == node and s_ == side and e_ != ei)

    for i, inf in enumerate(einfo):
        a, b = edges[i]["from"], edges[i]["to"]
        ka, kb = (a, inf["ss"], i), (b, inf["ds"], i)
        ya, yb = PY[ka], PY[kb]
        if 0 < abs(ya - yb) < 24:
            for target in (yb, ya, (ya + yb) / 2):
                if _free(a, inf["ss"], i, target) and _free(b, inf["ds"], i, target):
                    PY[ka] = PY[kb] = target
                    break

    def port_y(node, side, ei):
        return PY[(node, side, ei)]

    def side_x(node, side):
        x, y_, w, h = geo[node]
        return x + w if side == "R" else x

    # ---- routing: pick channel orders that avoid shared segments, then fewest crossings
    def route(i, slot):
        e, inf = edges[i], einfo[i]
        a, b = e["from"], e["to"]
        y1 = port_y(a, inf["ss"], i)
        y2 = port_y(b, inf["ds"], i)
        x1 = side_x(a, inf["ss"])
        x2 = side_x(b, inf["ds"])
        s = inf["s"]
        pad = 26 if e.get("n") else 14
        if inf["typ"] == "fwd":
            cx = colx[s] + colw[s] + 16 + gap_fwd_lab[s] + 14 + CH * slot
            pts = [(x1, y1), (x2, y2)] if abs(y1 - y2) < 1 else [(x1, y1), (cx, y1), (cx, y2), (x2, y2)]
            return pts, (x1 + pad, y1 - 11, "start")
        if inf["typ"] == "back":
            g = s - 1
            gl = colx[s] - gapw[g]
            fwd_w = (16 + gap_fwd_lab[g] + 14 + CH * gap_fwd_n[g]) if gap_fwd_n[g] else 0
            cx = max(colx[s] - 16 - gap_back_lab[g] - 14 - CH * slot, gl + fwd_w + 8)
            pts = [(x1, y1), (x2, y2)] if abs(y1 - y2) < 1 else [(x1, y1), (cx, y1), (cx, y2), (x2, y2)]
            return pts, (x1 - pad, y1 - 11, "end")
        cx = colx[s] + colw[s] + 22 + CH * slot
        return [(x1, y1), (cx, y1), (cx, y2), (x2, y2)], (cx + 8, (y1 + y2) / 2, "start")

    def segs(pts):
        return list(zip(pts, pts[1:]))

    def cost(routes):
        total = 0
        rs = [segs(r[0]) for r in routes]
        for i in range(len(rs)):
            for j in range(i + 1, len(rs)):
                for (p1, p2) in rs[i]:
                    for (q1, q2) in rs[j]:
                        h1, h2 = abs(p1[1] - p2[1]) < 1, abs(q1[1] - q2[1]) < 1
                        if h1 and h2 and abs(p1[1] - q1[1]) < 6:
                            lo = max(min(p1[0], p2[0]), min(q1[0], q2[0]))
                            hi = min(max(p1[0], p2[0]), max(q1[0], q2[0]))
                            if hi - lo > 2:
                                total += 100
                        elif not h1 and not h2 and abs(p1[0] - q1[0]) < 6:
                            lo = max(min(p1[1], p2[1]), min(q1[1], q2[1]))
                            hi = min(max(p1[1], p2[1]), max(q1[1], q2[1]))
                            if hi - lo > 2:
                                total += 100
                        elif h1 != h2:
                            hs, vs = ((p1, p2), (q1, q2)) if h1 else ((q1, q2), (p1, p2))
                            hx0, hx1 = sorted((hs[0][0], hs[1][0]))
                            vy0, vy1 = sorted((vs[0][1], vs[1][1]))
                            if hx0 + 1 < vs[0][0] < hx1 - 1 and vy0 + 1 < hs[0][1] < vy1 - 1:
                                total += 1
            # a route through a card that is not its own end
            e = edges[i]
        for i, r in enumerate(routes):
            own = {edges[i]["from"], edges[i]["to"]}
            for nid, (gx, gy, gw, gh) in geo.items():
                if nid in own:
                    continue
                for (p1, p2) in segs(r[0]):
                    if abs(p1[1] - p2[1]) < 1:
                        lo, hi = sorted((p1[0], p2[0]))
                        if gy < p1[1] < gy + gh and lo < gx + gw and hi > gx:
                            total += 50
                    else:
                        lo, hi = sorted((p1[1], p2[1]))
                        if gx < p1[0] < gx + gw and lo < gy + gh and hi > gy:
                            total += 50
        return total

    from itertools import permutations
    slot = {i: inf["slot"] for i, inf in enumerate(einfo)}
    buckets = {}
    for i, inf in enumerate(einfo):
        key = (inf["typ"] if inf["typ"] != "same" else "fwd", inf["s"] if inf["typ"] != "back" else inf["s"] - 1)
        buckets.setdefault(key, []).append(i)
    for key, members in buckets.items():
        if len(members) < 2 or len(members) > 7:
            continue
        best = None
        for perm in permutations(range(len(members))):
            trial = dict(slot)
            for m, sl in zip(members, perm):
                trial[m] = sl
            c_ = cost([route(i, trial[i]) for i in range(len(edges))])
            if best is None or c_ < best[0]:
                best = (c_, trial)
        slot = best[1]
    routed = [route(i, slot[i]) for i in range(len(edges))]
    route_cost = cost(routed)

    # ---- edges (before cards so cards cover the ends)
    edge_parts = []
    for i, (e, inf) in enumerate(zip(edges, einfo)):
        a, b = e["from"], e["to"]
        pts, (lx, ly, anc) = routed[i]
        x1, y1 = pts[0]
        lab, mono, size = _edge_label(e)
        kind = e.get("kind", "call")
        dash = {"async": "1.5 3.5", "data": "5 4", "return": "5 4"}.get(kind)
        status = e.get("status")
        color = {"deny": p["deny"], "error": p["warn"]}.get(e.get("outcome"), p["line"])
        if status in ("added", "removed", "changed"):
            color = p[status]
        end = "bar" if e.get("outcome") in ("deny", "error") else "arrow"
        eid = e.get("id") or f"edge-{a}-{b}"
        inner = c.line(f"{eid}-line", pts, color, 1.5, dash, start="dot" if not e.get("n") else "none", end=end,
                       opacity=0.7 if status == "removed" else None)
        if lab:
            inner += c.text(f"{eid}-label", lx, ly, lab, size, 500, color if (status or e.get("outcome")) else
                            p["text"], anc, mono=mono, strike=status == "removed")
        if e.get("n"):
            inner += c.badge(e["n"], x1 + (8 if inf["ss"] == "R" else -8), y1)
        edge_parts.append((eid, inner, e.get("ref")))
    for eid, inner, ref in edge_parts:
        c.group(eid, inner, linker(ref), ref)

    # ---- cards
    for nd in nodes:
        x, y_, w, h = geo[nd["id"]]
        cd = card[nd["id"]]
        st = nd.get("status")
        stroke = p["accent"] if nd.get("focus") else {"added": p["added"], "removed": p["removed"],
                                                       "changed": p["changed"]}.get(st, p["stroke"])
        fill = {"added": p["addedbg"], "removed": p["removedbg"], "changed": p["changedbg"]}.get(st, p["card"])
        inner = c.rect(f"node-{nd['id']}-card", x, y_, w, h, fill, stroke, 2 if (st or nd.get("focus")) else 1.2, 6)
        ty = y_ + h / 2 - (19 * (len(cd["lab"]) - 1) + (16 if cd["tech"] else 0)) / 2
        inner += c.rect(f"node-{nd['id']}-tile", x + 12, y_ + h / 2 - TILE / 2, TILE, TILE, p["tile"],
                        p["stroke"], 1, 5, record=False)
        inner += c.icon(nd.get("icon") or "box", x + 12 + 6, y_ + h / 2 - 10, 20,
                        p["accent"] if nd.get("focus") else p["text"])
        tx = x + 12 + TILE + 12
        inner += c.text(f"node-{nd['id']}-label", tx, ty, cd["lab"], 14, 600, lh=19, record=False)
        if cd["tech"]:
            inner += c.text(f"node-{nd['id']}-tech", tx, ty + 19 * len(cd["lab"]) - 2, cd["tech"], 12, 400,
                            p["muted"], record=False)
        if nd.get("n"):
            inner += c.badge(nd["n"], x + w, y_)
        c.group(f"node-{nd['id']}", inner, linker(nd.get("ref")), nd.get("ref"))

    y = bottom + 30
    kinds = {e.get("kind", "call") for e in edges}
    items = []
    if len(kinds) > 1 or kinds - {"call"}:
        items.append(("line", "call", p["line"]))
        if "data" in kinds:
            items.append(("l-dash", "data / reads and writes", p["line"]))
        if "async" in kinds:
            items.append(("l-dot", "async", p["line"]))
    sts = {x.get("status") for x in nodes + edges}
    for st, lab in (("added", "added by this change"), ("changed", "changed"), ("removed", "removed")):
        if st in sts:
            items.append(("swatch", lab, p[st + "bg"]))
    y = legend_block(c, items, M, y, width - 2 * M)
    y = footer_block(c, spec, M, y + 4, width - 2 * M)
    return c, width, y + M - 14


def _reorder(percol, edges):
    """Reorder blocks (a node, or a whole group) in each column to reduce edge crossings."""
    from itertools import permutations

    def blocks(lst):
        out, seen = [], set()
        for nd in lst:
            g = nd.get("group")
            if not g:
                out.append([nd])
            elif g not in seen:
                seen.add(g)
                out.append([m for m in lst if m.get("group") == g])
        return out

    def positions(cols):
        pos = {}
        for k, lst in enumerate(cols):
            for i, nd in enumerate(lst):
                pos[nd["id"]] = (k, i)
        return pos

    def crossings(cols):
        pos = positions(cols)
        segs = []
        for e in edges:
            (ka, ya), (kb, yb) = pos[e["from"]], pos[e["to"]]
            if ka == kb:
                continue
            if ka > kb:
                ka, ya, kb, yb = kb, yb, ka, ya
            segs.append((ka, ya, kb, yb))
        c = 0
        for i in range(len(segs)):
            for j in range(i + 1, len(segs)):
                a, b = segs[i], segs[j]
                if a[0] == b[0] and a[2] == b[2] and (a[1] - b[1]) * (a[3] - b[3]) < 0:
                    c += 1
        # prefer straight edges: small penalty for vertical distance
        return c * 10 + sum(abs(pos[e["from"]][1] - pos[e["to"]][1]) for e in edges)

    cols = [list(l) for l in percol]
    for _ in range(2):
        for k in range(len(cols)):
            bl = blocks(cols[k])
            if len(bl) < 2 or len(bl) > 6:
                continue
            best = None
            for perm in permutations(range(len(bl))):
                trial = list(cols)
                trial[k] = [nd for p in perm for nd in bl[p]]
                c = crossings(trial)
                if best is None or c < best[0]:
                    best = (c, trial[k])
            cols[k] = best[1]
    return cols
