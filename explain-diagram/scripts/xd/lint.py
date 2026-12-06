"""Layout lint over what a Canvas recorded: overlapping text, text on shapes,
connectors through labels or shapes, and anything outside the canvas."""

from __future__ import annotations


def _owner(i):
    for suffix in ("-label", "-line", "-badge", "-note", "-ref", "-was", "-tech", "-tile", "-card", "-tag", "-title"):
        if i.endswith(suffix):
            return i[: -len(suffix)]
    return i


def _hit(a, b, pad=0):
    return a[1] < b[3] - pad and b[1] < a[3] - pad and a[2] < b[4] - pad and b[2] < a[4] - pad


def _seg_hits_box(p, q, box, pad=1.5):
    (x1, y1), (x2, y2) = p, q
    _, bx0, by0, bx1, by1 = box
    bx0, by0, bx1, by1 = bx0 + pad, by0 + pad, bx1 - pad, by1 - pad
    if abs(y1 - y2) < 0.5:
        lo, hi = sorted((x1, x2))
        return by0 < y1 < by1 and lo < bx1 and hi > bx0
    if abs(x1 - x2) < 0.5:
        lo, hi = sorted((y1, y2))
        return bx0 < x1 < bx1 and lo < by1 and hi > by0
    return False


def layout(c, w, h):
    warn = []
    T, S, L = c.texts, c.shapes, c.lines
    for i in range(len(T)):
        for j in range(i + 1, len(T)):
            if _hit(T[i], T[j], 1):
                warn.append(f"layout: text overlap: {T[i][0]} / {T[j][0]}")
    for t in T:
        for s in S:
            if _owner(t[0]) != _owner(s[0]) and _hit(t, s, 1):
                warn.append(f"layout: text on a shape: {t[0]} / {s[0]}")
    for lid, pts in L:
        own = _owner(lid)
        ends = [pts[0], pts[-1]]
        for t in T:
            if _owner(t[0]) == own:
                continue
            if any(_seg_hits_box(pts[k], pts[k + 1], t) for k in range(len(pts) - 1)):
                warn.append(f"layout: connector crosses text: {lid} / {t[0]}")
        for s in S:
            if _owner(s[0]) == own:
                continue
            touches = any(s[1] - 3 <= x <= s[3] + 3 and s[2] - 3 <= y <= s[4] + 3 for x, y in ends)
            if touches:
                continue
            if any(_seg_hits_box(pts[k], pts[k + 1], s) for k in range(len(pts) - 1)):
                warn.append(f"layout: connector crosses a shape: {lid} / {s[0]}")
    for i in range(len(L)):
        for j in range(i + 1, len(L)):
            if _shared_segment(L[i][1], L[j][1]):
                warn.append(f"layout: connectors share a segment: {L[i][0]} / {L[j][0]}")
    for box in T + S:
        if box[1] < 4 or box[2] < 4 or box[3] > w - 4 or box[4] > h - 4:
            warn.append(f"layout: outside canvas: {box[0]}")
    return sorted(set(warn))


def _shared_segment(a, b):
    for p1, p2 in zip(a, a[1:]):
        for q1, q2 in zip(b, b[1:]):
            if abs(p1[1] - p2[1]) < 1 and abs(q1[1] - q2[1]) < 1 and abs(p1[1] - q1[1]) < 4:
                lo = max(min(p1[0], p2[0]), min(q1[0], q2[0]))
                hi = min(max(p1[0], p2[0]), max(q1[0], q2[0]))
                if hi - lo > 2:
                    return True
            if abs(p1[0] - p2[0]) < 1 and abs(q1[0] - q2[0]) < 1 and abs(p1[0] - q1[0]) < 4:
                lo = max(min(p1[1], p2[1]), min(q1[1], q2[1]))
                hi = min(max(p1[1], p2[1]), max(q1[1], q2[1]))
                if hi - lo > 2:
                    return True
    return False
