"""Exports that need no drawing tool: interactive HTML, Mermaid, and a Markdown
body (Mermaid plus the numbered key) ready to paste into a PR or an issue."""

from __future__ import annotations

import re
from html import escape

from .base import provenance_text
from .evidence import parse_ref


# --------------------------------------------------------------------------- key rows
def key_rows(spec):
    """(target svg id, cells...) per element, in reading order."""
    kind = spec["kind"]
    rows = []
    if kind == "flow":
        lanes = {l["id"]: l for l in spec["lanes"]}
        k = 0
        for s in spec["steps"]:
            if s.get("status") != "removed":
                k += 1
                num = str(s.get("n", k))
            else:
                num = "–"
            sid = s.get("id") or f"step-{num}"
            a = lanes[s["from"]].get("label", s["from"])
            b = lanes[s.get("to", s["from"])].get("label", s.get("to", s["from"]))
            who = a if a == b else f"{a} → {b}"
            rows.append(dict(target=sid, n=num, who=who, what=s.get("label", ""), note=s.get("note", ""),
                             ref=s.get("ref"), status=s.get("status"), outcome=s.get("outcome"),
                             was=s.get("was"), phase=s.get("phase")))
    elif kind == "map":
        for nd in spec["nodes"]:
            rows.append(dict(target=f"node-{nd['id']}", n="", who=nd.get("label", nd["id"]), what=nd.get("tech", ""),
                             note=nd.get("note", ""), ref=nd.get("ref"), status=nd.get("status")))
        names = {nd["id"]: nd.get("label", nd["id"]) for nd in spec["nodes"]}
        for e in spec.get("edges", []):
            rows.append(dict(target=e.get("id") or f"edge-{e['from']}-{e['to']}", n=str(e.get("n", "")),
                             who=f"{names[e['from']]} → {names[e['to']]}", what=e.get("label", ""),
                             note=e.get("note", ""), ref=e.get("ref"), status=e.get("status")))
    elif kind == "journey":
        for i, st in enumerate(spec["stops"], 1):
            ref = st.get("ref") or next((pn.get("ref") for pn in st.get("panels") or [] if pn.get("ref")), None)
            rows.append(dict(target=f"frame-{i}", n=str(i), who=st.get("label") or st.get("at", ""), what="",
                             note=st.get("say", ""), ref=ref))
    else:
        for r in spec["rows"]:
            rows.append(dict(target=f"row-{r['id']}", n="", who=r.get("label", r["id"]), what="",
                             note=r.get("note", ""), ref=r.get("ref")))
    return rows


# --------------------------------------------------------------------------- HTML
CSS = """
:root{--bg:#fff;--fg:#14161A;--mu:#5F6672;--ru:#E4E6EA;--hl:#EEF3FD;--ac:#2B59C3}
@media (prefers-color-scheme:dark){:root:not(.light){--bg:#15181E;--fg:#EFEFF1;--mu:#A3A7B0;--ru:#2A2E36;--hl:#18233A;--ac:#7EA6F7}}
:root.dark{--bg:#15181E;--fg:#EFEFF1;--mu:#A3A7B0;--ru:#2A2E36;--hl:#18233A;--ac:#7EA6F7}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 Inter,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}
main{max-width:1500px;margin:0 auto;padding:32px 28px 64px}
.fig{overflow-x:auto;border:1px solid var(--ru);border-radius:10px}
.fig svg{display:block;max-width:100%;height:auto}
.v-dark{display:none}
@media (prefers-color-scheme:dark){:root:not(.light) .v-light{display:none}:root:not(.light) .v-dark{display:block}}
:root.dark .v-light{display:none}:root.dark .v-dark{display:block}
:root.light .v-dark{display:none}:root.light .v-light{display:block}
table{border-collapse:collapse;width:100%;margin-top:22px;font-size:14px}
th{text-align:left;color:var(--mu);font-weight:600;border-bottom:1.5px solid var(--fg);padding:6px 10px}
td{border-bottom:1px solid var(--ru);padding:7px 10px;vertical-align:top}
tr.k:hover td{background:var(--hl);cursor:default}
td.n{width:28px;font-weight:700}
code,.ref{font-family:'JetBrains Mono',Menlo,Consolas,monospace;font-size:12.5px}
a{color:var(--ac);text-decoration:none} a:hover{text-decoration:underline}
.mu{color:var(--mu)} .bar{display:flex;gap:14px;align-items:center;color:var(--mu);font-size:13px;margin:6px 0 18px}
button{font:inherit;font-size:12.5px;color:var(--fg);background:none;border:1px solid var(--ru);border-radius:6px;padding:3px 9px;cursor:pointer}
.added td:first-child{box-shadow:inset 3px 0 #12805C}.removed td:first-child{box-shadow:inset 3px 0 #C8281E}
.changed td:first-child{box-shadow:inset 3px 0 #B54708}.removed td{text-decoration:line-through;opacity:.7}
.deny{color:#C8281E;font-weight:600} tr.ph td{font-size:11.5px;font-weight:700;letter-spacing:.05em;color:var(--mu);padding-top:14px}
svg .hl{filter:drop-shadow(0 0 4px var(--ac))}
nav a{margin-right:14px}
"""

JS = """
document.querySelector('#theme').onclick=()=>{const r=document.documentElement;
const dark=r.classList.contains('dark')||(!r.classList.contains('light')&&matchMedia('(prefers-color-scheme: dark)').matches);
r.classList.toggle('dark',!dark);r.classList.toggle('light',dark)};
document.querySelectorAll('tr.k').forEach(tr=>{const t=tr.dataset.t;
tr.onmouseenter=()=>document.querySelectorAll('[id="L-'+t+'"],[id="D-'+t+'"]').forEach(e=>e.classList.add('hl'));
tr.onmouseleave=()=>document.querySelectorAll('.hl').forEach(e=>e.classList.remove('hl'))});
"""


def _prefix_ids(svg, pre):
    svg = re.sub(r'<\?xml[^>]*>', '', svg)
    return re.sub(r'\bid="', f'id="{pre}-', svg)


def html(spec, svg_light, svg_dark, linker, nav=None):
    title = spec.get("title", "")
    q = spec.get("question", "")
    prov = provenance_text(spec)
    rows = key_rows(spec)
    body = []
    if nav:
        body.append(f"<nav class='mu'>{nav}</nav>")
    body.append(f"<h1 style='font-size:24px;margin:8px 0 2px'>{escape(title)}</h1>")
    body.append(f"<div class='bar'><span>{escape(prov)}</span><button id='theme'>light / dark</button></div>")
    body.append(f"<div class='fig'><div class='v-light'>{_prefix_ids(svg_light, 'L')}</div>"
                f"<div class='v-dark'>{_prefix_ids(svg_dark, 'D')}</div></div>")
    kind = spec["kind"]
    head = {"flow": ("#", "Who", "Action", "What happens", "Code"),
            "map": ("#", "Element", "Kind / call", "Notes", "Code"),
            "journey": ("#", "Stop", "", "What happens", "Code"),
            "matrix": ("", "Row", "", "Notes", "Code")}[kind]
    tr = []
    for r in rows:
        if r.get("phase"):
            tr.append(f"<tr class='ph'><td colspan=5>{escape(str(r['phase']).upper())}</td></tr>")
        url = linker(r.get("ref"))
        ref = escape(str(r.get("ref") or ""))
        refcell = f"<a class='ref' href='{escape(url)}' target='_blank'>{ref}</a>" if url and ref else f"<span class='ref mu'>{ref}</span>"
        what = escape(str(r.get("what") or ""))
        if r.get("outcome") == "deny":
            what = f"<span class='deny'>{what} ⊣</span>"
        note = escape(str(r.get("note") or ""))
        if r.get("was"):
            note += f"<br><span class='mu'>was: <s>{escape(str(r['was']))}</s></span>"
        tr.append(f"<tr class='k {r.get('status') or ''}' data-t='{escape(r['target'])}'><td class='n'>{escape(str(r['n']))}</td>"
                  f"<td>{escape(str(r['who']))}</td><td><code>{what}</code></td><td>{note}</td><td>{refcell}</td></tr>")
    body.append("<table><thead><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>"
                + "".join(tr) + "</tbody></table>")
    if spec.get("takeaway"):
        body.append(f"<p style='margin-top:20px'>{escape(spec['takeaway'])}</p>")
    return (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' "
            f"content='width=device-width,initial-scale=1'><title>{escape(title)}</title><style>{CSS}</style></head>"
            f"<body><main>{''.join(body)}</main><script>{JS}</script></body></html>")


def index_html(entries, title):
    cards = []
    for e in entries:
        cards.append(f"<section style='margin:34px 0 10px'><h2 style='font-size:19px;margin:0'>"
                     f"<a href='{escape(e['html'])}'>{escape(e['title'])}</a></h2>"
                     + (f"<p style='margin:4px 0 12px'>{escape(e['takeaway'])}</p>" if e.get('takeaway') else "")
                     + f"<div class='fig'><a href='{escape(e['html'])}'><img class='v-light' src='{escape(e['svg'])}' "
                     f"style='max-width:100%'><img class='v-dark' src='{escape(e['svg_dark'])}' style='max-width:100%'>"
                     f"</a></div></section>")
    return (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>{escape(title)}</title>"
            f"<style>{CSS}</style></head><body><main><h1 style='font-size:26px'>{escape(title)}</h1>"
            f"<div class='bar'><span></span><button id='theme'>light / dark</button></div>"
            f"{''.join(cards)}</main><script>{JS}</script></body></html>")


# --------------------------------------------------------------------------- Mermaid
def _m(s):
    return str(s).replace('"', "'").replace(";", ",").replace("#", "").replace("\n", " ")


def mermaid(spec):
    kind = spec["kind"]
    out = []
    if kind == "flow":
        out.append("sequenceDiagram")
        out.append("    autonumber")
        groups = {g["id"]: g.get("label", g["id"]) for g in spec.get("groups", [])}
        cur = None
        for l in spec["lanes"]:
            g = l.get("group")
            if g != cur:
                if cur:
                    out.append("    end")
                if g:
                    out.append(f"    box {_m(groups.get(g, g))}")
                cur = g
            out.append(f"    participant {l['id']} as {_m(l.get('label', l['id']))}")
        if cur:
            out.append("    end")
        first, last = spec["lanes"][0]["id"], spec["lanes"][-1]["id"]
        for s in spec["steps"]:
            if s.get("phase"):
                out.append(f"    Note over {first},{last}: {_m(s['phase'])}")
            a, b = s["from"], s.get("to", s["from"])
            kind_ = s.get("kind", "call")
            arrow = {"return": "-->>", "async": "-)"}.get(kind_, "->>")
            if s.get("outcome") in ("deny", "error"):
                arrow = "-x"
            mark = {"added": "+ ", "removed": "− ", "changed": "~ "}.get(s.get("status"), "")
            out.append(f"    {a}{arrow}{b}: {mark}{_m(s.get('label', ''))}")
    elif kind == "map":
        out.append("flowchart LR")
        groups = {g["id"]: g.get("label", g["id"]) for g in spec.get("groups", [])}
        for col in spec["columns"]:
            out.append(f"    subgraph {col['id']}[\"{_m(col.get('label', col['id']))}\"]")
            out.append("    direction TB")
            members = [nd for nd in spec["nodes"] if nd["column"] == col["id"]]
            done = set()
            for nd in members:
                g = nd.get("group")
                if g and g not in done:
                    done.add(g)
                    out.append(f"        subgraph {g}[\"{_m(groups.get(g, g))}\"]")
                    for m in [x for x in members if x.get("group") == g]:
                        out.append(f"            {_node(m)}")
                    out.append("        end")
                elif not g:
                    out.append(f"        {_node(nd)}")
            out.append("    end")
        for e in spec.get("edges", []):
            lab = _m(e.get("label", ""))
            arrow = {"data": "-.->", "async": "-.->", "return": "-.->"}.get(e.get("kind"), "-->")
            out.append(f"    {e['from']} {arrow}{'|' + lab + '|' if lab else ''} {e['to']}")
        for st, color in (("added", "#E7F6EF,stroke:#12805C"), ("changed", "#FEF3E2,stroke:#B54708"),
                          ("removed", "#FDECEA,stroke:#C8281E")):
            ids = [nd["id"] for nd in spec["nodes"] if nd.get("status") == st]
            if ids:
                out.append(f"    classDef {st} fill:{color}")
                out.append(f"    class {','.join(ids)} {st}")
    elif kind == "journey":
        out.append("flowchart TB")
        rail = [x for x in spec["stops"] if not x.get("at")]
        for x in rail:
            out.append(f"    {x['id']}[\"{_m(x.get('label', x['id']))}\"]")
        for a_, b_ in zip(rail, rail[1:]):
            out.append(f"    {a_['id']} --> {b_['id']}")
        for x in spec["stops"]:
            if x.get("drop"):
                at = x.get("at") or x["id"]
                out.append(f"    {at} -.-> {at}_drop([\"{_m(str(x['drop']))} stops here\"])")
        return "\n".join(out)
    else:
        legend = spec.get("legend") or {}
        cols = spec["cols"]
        out.append("| | " + " | ".join(c.get("label", c["id"]) for c in cols) + " |")
        out.append("|---|" + "---|" * len(cols))
        for r in spec["rows"]:
            cells = (spec.get("cells") or {}).get(r["id"], {})
            vals = []
            for c in cols:
                v = cells.get(c["id"])
                vv = v.get("v") if isinstance(v, dict) else v
                lab = legend.get(str(vv), {}).get("label", vv) if vv is not None else ""
                note = v.get("note") if isinstance(v, dict) else None
                vals.append(f"{lab}" + (f" ({note})" if note else ""))
            out.append(f"| **{r.get('label', r['id'])}** | " + " | ".join(vals) + " |")
        return "\n".join(out)
    return "\n".join(out)


def _node(nd):
    lab = _m(nd.get("label", nd["id"]))
    if nd.get("tech"):
        lab += f"<br/><small>{_m(nd['tech'])}</small>"
    return f"{nd['id']}[\"{lab}\"]"


def _md(s):
    return str(s).replace("<", "&lt;").replace(">", "&gt;")


def markdown(spec, stem, linker):
    """For a PR (source.pr) the Mermaid block leads, because GitHub renders it and a relative SVG will not load."""
    is_pr = bool((spec.get("source") or {}).get("pr"))
    out = [f"### {_md(spec.get('title', ''))}", ""]
    if spec.get("takeaway"):
        out += [_md(spec["takeaway"]), ""]
    if spec["kind"] == "journey":
        for i, st in enumerate(spec["stops"], 1):
            out += [f"![{i}. {_md(st.get('label') or st.get('at', ''))}]({stem}-{i:02d}.svg)", "", _md(st.get("say", "")), ""]
        prov = provenance_text(spec)
        return "\n".join(out + ([f"<sub>{_md(prov)}</sub>"] if prov else [])) + "\n"
    mm = mermaid(spec)
    if spec["kind"] == "matrix":
        out += [f"![{_md(spec.get('title', ''))}]({stem}.svg)", "", mm, ""]
    elif is_pr:
        out += ["```mermaid", mm, "```", "", f"<sub>Full figure: `{stem}.svg` / `{stem}.html`</sub>", ""]
    else:
        out += [f"![{_md(spec.get('title', ''))}]({stem}.svg)", "", "<details><summary>Mermaid version</summary>", "",
                "```mermaid", mm, "```", "", "</details>", ""]
    for r in key_rows(spec):
        if r.get("phase"):
            out.append(f"\n**{_md(r['phase'])}**\n")
        url = linker(r.get("ref"))
        ref = f" ([`{r['ref']}`]({url}))" if url and r.get("ref") else (f" (`{r['ref']}`)" if r.get("ref") else "")
        mark = {"added": "🟢 ", "removed": "🔴 ", "changed": "🟠 "}.get(r.get("status"), "")
        what = f"`{r['what']}`" if r.get("what") else ""
        num = f"{r['n']}. " if r["n"] and r["n"] != "–" else "- "
        line = f"{num}{mark}**{_md(r['who'])}** {what}"
        if r.get("note"):
            line += f": {_md(r['note'])}"
        if r.get("was"):
            line += f" (was `{r['was']}`)"
        out.append(line + ref)
    prov = provenance_text(spec)
    if prov:
        out += ["", f"<sub>{_md(prov)}</sub>"]
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- journey: one frame at a time
JOURNEY_CSS = """
.stage{position:relative}.frame{display:none}.frame.on{display:block}
.ctl{display:flex;gap:10px;align-items:center;margin:12px 0}.ctl button{font:inherit;padding:4px 12px;border:1px solid var(--ru);
background:var(--bg);color:var(--fg);border-radius:6px;cursor:pointer}.ctl .mu{margin-left:auto}
ol.say{padding-left:22px}ol.say li{margin:4px 0;cursor:pointer}ol.say li.on{color:var(--ac)}
"""
JOURNEY_JS = """
const fr=[...document.querySelectorAll('.frame')],li=[...document.querySelectorAll('ol.say li')];let i=0;
function go(k){i=Math.max(0,Math.min(fr.length-1,k));fr.forEach((f,j)=>f.classList.toggle('on',j==i));
li.forEach((l,j)=>l.classList.toggle('on',j==i));document.getElementById('pos').textContent=(i+1)+' / '+fr.length}
document.getElementById('prev').onclick=()=>go(i-1);document.getElementById('next').onclick=()=>go(i+1);
li.forEach((l,j)=>l.onclick=()=>go(j));
document.addEventListener('keydown',e=>{if(e.key=='ArrowRight'||e.key==' '){e.preventDefault();go(i+1)}if(e.key=='ArrowLeft')go(i-1)});
go(0);
"""


def journey_html(spec, light, dark, linker, nav=None):
    """light, dark: one SVG per stop. Arrow keys or the list step through them."""
    title = spec.get("title", "")
    body = []
    if nav:
        body.append(f"<nav class='mu'>{nav}</nav>")
    body.append(f"<h1 style='font-size:24px;margin:8px 0 2px'>{escape(title)}</h1>")
    body.append(f"<div class='bar'><span>{escape(provenance_text(spec))}</span><button id='theme'>light / dark</button></div>")
    frames = []
    for k, (l, d) in enumerate(zip(light, dark)):
        frames.append(f"<div class='frame fig'><div class='v-light'>{_prefix_ids(l, f'L{k}')}</div>"
                      f"<div class='v-dark'>{_prefix_ids(d, f'D{k}')}</div></div>")
    body.append("<div class='stage'>" + "".join(frames) + "</div>")
    body.append("<div class='ctl'><button id='prev'>←</button><button id='next'>→</button>"
                "<span id='pos' class='mu'></span></div>")
    items = []
    for r in key_rows(spec):
        url = linker(r.get("ref"))
        ref = escape(str(r.get("ref") or ""))
        link = f" <a class='ref' href='{escape(url)}' target='_blank'>{ref}</a>" if url and ref else ""
        items.append(f"<li><b>{escape(r['who'])}</b>. {escape(r['note'])}{link}</li>")
    body.append("<ol class='say'>" + "".join(items) + "</ol>")
    if spec.get("takeaway"):
        body.append(f"<p style='margin-top:20px'>{escape(spec['takeaway'])}</p>")
    return (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' "
            f"content='width=device-width,initial-scale=1'><title>{escape(title)}</title>"
            f"<style>{CSS}{JOURNEY_CSS}</style></head><body><main>{''.join(body)}</main>"
            f"<script>{JS}{JOURNEY_JS}</script></body></html>")
