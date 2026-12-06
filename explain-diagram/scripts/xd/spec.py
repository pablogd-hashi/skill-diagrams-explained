"""Load and validate a diagram spec. The spec is the universal format: semantic,
tool-agnostic YAML or JSON with no coordinates. Renderers turn it into SVG,
HTML, Mermaid and Markdown."""

from __future__ import annotations

import json
import os

KINDS = ("flow", "matrix", "map", "journey")
BUDGET = {"stops": 18, "lanes": 8, "steps": 14, "nodes": 14, "edges": 16, "rows": 12, "cols": 8}


KEYS = {
    "top": {"kind", "id", "title", "question", "source", "takeaway", "alt", "theme", "order", "layout", "align",
            "lanes", "steps", "groups", "rows", "cols", "cells", "legend", "columns", "nodes", "edges",
            "stages", "stops", "note", "lede", "notes"},
    "stage": {"id", "label"},
    "stop": {"id", "label", "stage", "call", "panels", "say", "drop", "at", "ref"},
    "lane": {"id", "label", "tech", "icon", "group", "ref", "focus", "status", "note"},
    "step": {"id", "from", "to", "label", "note", "ref", "kind", "outcome", "status", "was", "phase", "n", "mono"},
    "group": {"id", "label"},
    "row": {"id", "label", "note", "ref"},
    "col": {"id", "label", "tech", "icon", "ref", "focus"},
    "column": {"id", "label"},
    "node": {"id", "label", "tech", "icon", "column", "group", "ref", "note", "focus", "status", "n"},
    "edge": {"id", "from", "to", "label", "kind", "n", "ref", "note", "status", "outcome", "mono"},
}
LISTS = {"lanes": "lane", "steps": "step", "groups": "group", "rows": "row", "cols": "col", "columns": "column",
         "nodes": "node", "edges": "edge", "stages": "stage", "stops": "stop"}


def unknown_keys(spec):
    """Unknown keys are almost always a YAML mistake: an unquoted comma inside {...} splits a value."""
    out = []
    for k in spec:
        if not k.startswith("_") and k not in KEYS["top"]:
            out.append(f"unknown top-level key {k!r}")
    for lk, what in LISTS.items():
        for i, item in enumerate(spec.get(lk) or [], 1):
            if not isinstance(item, dict):
                out.append(f"{lk}[{i}] is not a mapping")
                continue
            for k in item:
                if k not in KEYS[what]:
                    hint = " (an unquoted comma in a {...} value? quote the value)" if " " in str(k) or item[k] is None else ""
                    out.append(f"{what} {item.get('id', i)}: unknown key {k!r}{hint}")
    return out


class SpecError(Exception):
    pass


def load(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if path.endswith(".json"):
        spec = json.loads(text)
    else:
        try:
            import yaml
        except ImportError:
            raise SpecError("PyYAML is not installed: pip install pyyaml, or write the spec as JSON")
        spec = yaml.safe_load(text)
    if not isinstance(spec, dict):
        raise SpecError(f"{path}: the spec must be a mapping")
    spec["_path"] = os.path.abspath(path)
    spec["_dir"] = os.path.dirname(os.path.abspath(path))
    return spec


def stem(spec):
    if spec.get("id"):
        return str(spec["id"])
    return os.path.splitext(os.path.basename(spec["_path"]))[0]


def words(s):
    return len(str(s).split())


def validate(spec):
    """Returns (errors, warnings). Errors stop the build."""
    err, warn = [], []
    kind = spec.get("kind")
    if kind not in KINDS:
        return [f"kind must be one of {', '.join(KINDS)}, got {kind!r}"], warn
    if not spec.get("title"):
        err.append("title is required")
    err += unknown_keys(spec)
    if not spec.get("question"):
        warn.append("content: no `question`. Every figure should answer one reader question.")

    def uniq(items, what):
        ids = [x.get("id") for x in items]
        for i in ids:
            if not i:
                err.append(f"every {what} needs an id")
        dup = {i for i in ids if ids.count(i) > 1}
        if dup:
            err.append(f"duplicate {what} ids: {', '.join(sorted(map(str, dup)))}")
        return set(ids)

    def label_rule(item, what, maxw=3):
        lab = item.get("label", item.get("id"))
        if words(lab) > maxw:
            warn.append(f"content: {what} '{item.get('id')}' label has {words(lab)} words ({lab!r}); keep it to {maxw}")

    def budget(key, items):
        if len(items) > BUDGET[key]:
            warn.append(f"content: {len(items)} {key} (budget {BUDGET[key]}). Split into two figures.")

    if kind == "flow":
        lanes, steps = spec.get("lanes") or [], spec.get("steps") or []
        if not lanes or not steps:
            return err + ["flow needs lanes and steps"], warn
        ids = uniq(lanes, "lane")
        budget("lanes", lanes)
        budget("steps", steps)
        for l in lanes:
            label_rule(l, "lane")
            if l.get("group") and l["group"] not in {g.get("id") for g in spec.get("groups", [])}:
                warn.append(f"lane '{l['id']}' uses group '{l['group']}' that is not declared; its id is the label")
        # groups must be contiguous
        seen = []
        for l in lanes:
            g = l.get("group")
            if g and seen and seen[-1] != g and g in seen:
                err.append(f"lanes of group '{g}' must be next to each other")
            if g:
                seen.append(g)
        used = set()
        for i, s in enumerate(steps, 1):
            for k in ("from", "to"):
                if k in s and s[k] not in ids:
                    err.append(f"step {i}: {k} '{s[k]}' is not a lane")
            if "from" not in s:
                err.append(f"step {i}: needs `from`")
            used.update([s.get("from"), s.get("to", s.get("from"))])
            if words(s.get("label", "")) > 5:
                warn.append(f"content: step {i} label is long ({s.get('label')!r}); verbs or identifiers only")
            if words(s.get("note", "")) > 18:
                warn.append(f"content: step {i} note has {words(s['note'])} words; keep it under 18")
        for l in lanes:
            if l["id"] not in used:
                warn.append(f"content: lane '{l['id']}' takes part in no step; drop it")
    elif kind == "matrix":
        rows, cols = spec.get("rows") or [], spec.get("cols") or []
        if not rows or not cols:
            return err + ["matrix needs rows and cols"], warn
        rids, cids = uniq(rows, "row"), uniq(cols, "col")
        budget("rows", rows)
        budget("cols", cols)
        for c in cols:
            label_rule(c, "col")
        legend = spec.get("legend") or {}
        for r, cells in (spec.get("cells") or {}).items():
            if r not in rids:
                err.append(f"cells: '{r}' is not a row")
                continue
            for c, v in (cells or {}).items():
                if c not in cids:
                    err.append(f"cells.{r}: '{c}' is not a col")
                vv = v.get("v") if isinstance(v, dict) else v
                if legend and str(vv) not in legend:
                    warn.append(f"cells.{r}.{c}: value {vv!r} is not in the legend")
    elif kind == "journey":
        stops, stages = spec.get("stops") or [], spec.get("stages") or []
        if not stops:
            return err + ["journey needs stops"], warn
        sids = uniq(stops, "stop")
        gids = uniq(stages, "stage") if stages else set()
        budget("stops", stops)
        for s in stops:
            if s.get("at"):
                if s["at"] not in sids:
                    err.append(f"stop '{s['id']}': at '{s['at']}' is not a stop")
            else:
                label_rule(s, "stop", 2)
                if stages and s.get("stage") not in gids:
                    err.append(f"stop '{s['id']}': stage '{s.get('stage')}' is not declared")
            ps = s.get("panels") or []
            if not isinstance(ps, list) or len(ps) > 2:
                err.append(f"stop '{s['id']}': panels is a list of one or two excerpts")
                continue
            for pn in ps:
                if not isinstance(pn, dict) or set(pn) - {"title", "lines", "ref", "caption"}:
                    err.append(f"stop '{s['id']}': a panel takes title, lines, ref, caption")
                    continue
                n = len(pn.get("lines").rstrip("\n").split("\n") if isinstance(pn.get("lines"), str) else pn.get("lines") or [])
                if n > 14:
                    warn.append(f"content: stop '{s['id']}' excerpt has {n} lines; cut it to the lines that matter (14 at most)")
            if not s.get("say"):
                warn.append(f"content: stop '{s['id']}' has no `say`: one sentence on what happened to the item")
            elif words(s["say"]) > 30:
                warn.append(f"content: stop '{s['id']}' say has {words(s['say'])} words; one or two short sentences, under 30")
    elif kind == "map":
        cols, nodes, edges = spec.get("columns") or [], spec.get("nodes") or [], spec.get("edges") or []
        if not cols or not nodes:
            return err + ["map needs columns and nodes"], warn
        cids = uniq(cols, "column")
        nids = uniq(nodes, "node")
        budget("nodes", nodes)
        budget("edges", edges)
        gcol = {}
        for nd in nodes:
            label_rule(nd, "node")
            if nd.get("column") not in cids:
                err.append(f"node '{nd['id']}': column '{nd.get('column')}' is not declared")
            g = nd.get("group")
            if g:
                if g in gcol and gcol[g] != nd.get("column"):
                    err.append(f"group '{g}' spans two columns; a group lives in one column")
                gcol[g] = nd.get("column")
        linked = set()
        for i, e in enumerate(edges, 1):
            for k in ("from", "to"):
                if e.get(k) not in nids:
                    err.append(f"edge {i}: {k} '{e.get(k)}' is not a node")
            linked.update([e.get("from"), e.get("to")])
            if words(e.get("label", "")) > 4:
                warn.append(f"content: edge {i} label is long ({e.get('label')!r})")
        for nd in nodes:
            if edges and nd["id"] not in linked:
                warn.append(f"content: node '{nd['id']}' has no edges; is it needed?")
    warn += voice(spec)
    return err, warn


def elements_with_refs(spec):
    """(label, ref) for everything that can carry a code or doc reference."""
    out = []
    kind = spec.get("kind")
    if kind == "flow":
        out += [(f"lane {l['id']}", l.get("ref")) for l in spec["lanes"]]
        out += [(f"step {i}", s.get("ref") if s.get("ref") or s.get("status") != "removed" else "-")
                for i, s in enumerate(spec["steps"], 1)]
    elif kind == "journey":
        for s in spec["stops"]:
            if s.get("ref"):
                out.append((f"stop {s['id']}", s["ref"]))
            for k, pn in enumerate(s.get("panels") or [], 1):
                out.append((f"stop {s['id']} panel {k}", pn.get("ref")))
    elif kind == "map":
        out += [(f"node {x['id']}", x.get("ref")) for x in spec["nodes"]]
        out += [(f"edge {i}", e.get("ref") if e.get("ref") or e.get("status") != "removed" else "-")
                for i, e in enumerate(spec.get("edges", []), 1)]
    elif kind == "matrix":
        out += [(f"row {r['id']}", r.get("ref")) for r in spec["rows"]]
        out += [(f"col {c['id']}", c.get("ref")) for c in spec["cols"]]
        for r, cells in (spec.get("cells") or {}).items():
            for c, v in (cells or {}).items():
                if isinstance(v, dict) and v.get("ref"):
                    out.append((f"cell {r}.{c}", v["ref"]))
    return out


# --------------------------------------------------------------------------- voice
# Figures should read like a person wrote them. Prose fields only: excerpts are quoted code and keep
# whatever arrows and punctuation the code has.
FILLER = ("ensure", "leverag", "robust", "seamless", "crucial", "essentially", "verbatim", "comprehensive",
          "utiliz", "facilitat", "in order to", "note that", "worth noting", "it is important", "plays a role",
          "under the hood", "a variety of", "streamlin", "holistic", "delve")


def _prose(spec):
    for k in ("title", "lede", "takeaway"):
        if spec.get(k):
            yield k, spec[k]
    for lk in ("lanes", "steps", "nodes", "edges", "rows", "cols", "stops", "columns", "stages"):
        for it in spec.get(lk) or []:
            if isinstance(it, dict):
                for k in ("note", "say", "tech"):
                    if it.get(k):
                        yield f"{lk[:-1]} {it.get('id', '?')} {k}", it[k]


def voice(spec):
    out = []
    for where, text in _prose(spec):
        t = str(text)
        low = t.lower()
        if "→" in t or "->" in t:
            out.append(f"voice: {where}: an arrow in prose; say it in words (arrows belong in excerpts)")
        if ";" in t:
            out.append(f"voice: {where}: a semicolon; split it into two sentences")
        if "—" in t:
            out.append(f"voice: {where}: an em dash; use a full stop or a comma")
        for w in FILLER:
            if w in low:
                out.append(f"voice: {where}: '{w}…' reads machine-written; say the plain thing")
    return out
