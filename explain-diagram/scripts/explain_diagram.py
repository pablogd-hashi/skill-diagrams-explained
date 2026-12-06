#!/usr/bin/env python3
"""explain-diagram: figures that explain repos, PRs and documents.

    explain_diagram.py build   SPEC... [--out DIR] [--theme neutral|hashicorp|mono] [--mode light|dark|both]
                          [--format svg,html,md] [--links auto|github|vscode|file|none] [--png]
    explain_diagram.py check   SPEC...                       validate, ground refs against the repo, lint layout
    explain_diagram.py scan    REPO [--max-defs N]           evidence for figures about a repo
    explain_diagram.py pr      REPO [--base B] [--head H] | [--pr N]   evidence for a PR delta figure
    explain_diagram.py outline DOC                           headings, numbered lists and figures with line numbers
    explain_diagram.py index   DIR [--title T]               explainer page linking every figure built in DIR
    explain_diagram.py icons   WORD...                       search the bundled icons

Exit codes: 0 ok, 1 warnings with --strict, 2 spec errors.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from xd import evidence, export, flow, journey, lint, map as map_, matrix, spec as specmod  # noqa: E402
from xd.base import palette, search_icons  # noqa: E402

RENDER = {"flow": flow.render, "matrix": matrix.render, "map": map_.render, "journey": journey.render}


def render(spec, theme, mode, linker, frame=0):
    if spec["kind"] == "journey":
        c, w, h = journey.render(spec, palette(theme, mode), linker, frame)
        st = spec["stops"][frame]
        desc = f"{frame + 1}. {st.get('label') or st.get('at', '')}: {st.get('say', '')}"
    else:
        c, w, h = RENDER[spec["kind"]](spec, palette(theme, mode), linker)
        desc = spec.get("alt") or spec.get("question") or ""
    return c, w, h, c.svg(w, h, spec.get("title", ""), desc)


def nframes(spec):
    return journey.frames(spec) if spec["kind"] == "journey" else 1


def check_one(spec, linker, theme):
    err, warn = specmod.validate(spec)
    if err:
        return err, warn
    warn += evidence.ground(spec)
    for k in range(nframes(spec)):
        c, w, h, _ = render(spec, theme, "light", linker, k)
        pre = f"frame {k + 1}: " if spec["kind"] == "journey" else ""
        warn += [pre + x for x in lint.layout(c, w, h)]
        warn += [f"content: excerpt line clipped, shorten it: {x}" for x in getattr(c, "clipped", [])]
    return err, warn


def png(svg_path, width):
    """PNG preview: Playwright if present, else macOS Quick Look. Returns the path or None."""
    out = svg_path[:-4] + ".png"
    node = shutil.which("node")
    if node:
        js = os.path.join(os.path.dirname(os.path.abspath(__file__)), "render_png.js")
        r = subprocess.run([node, js, svg_path, out], capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(out):
            return out
    if shutil.which("qlmanage"):
        # Quick Look renders into a square thumbnail, so pad the figure to a square first and crop after.
        import re
        import tempfile
        svg = open(svg_path, encoding="utf-8").read()
        m = re.search(r'width="([\d.]+)" height="([\d.]+)"', svg)
        w, h = float(m.group(1)), float(m.group(2))
        side = max(w, h)
        body = re.sub(r"^<\?xml[^>]*>\s*", "", svg)
        wrapped = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{side}" height="{side}" '
                   f'viewBox="0 0 {side} {side}"><rect width="100%" height="100%" fill="#fff"/>{body}</svg>')
        tmp = tempfile.mkdtemp()
        tsvg = os.path.join(tmp, "fig.svg")
        open(tsvg, "w", encoding="utf-8").write(wrapped)
        px = int(side * 1.5)
        subprocess.run(["qlmanage", "-t", "-s", str(px), "-o", tmp, tsvg], capture_output=True, text=True)
        ql = tsvg + ".png"
        if os.path.exists(ql):
            try:
                from PIL import Image
                im = Image.open(ql)
                k = im.width / side
                im.crop((0, 0, int(w * k), int(h * k))).save(out)
            except ImportError:
                shutil.copy(ql, out)
            shutil.rmtree(tmp, ignore_errors=True)
            return out
    return None


def cmd_build(a):
    code = 0
    fmts = set(a.format.split(","))
    built = []
    for path in a.specs:
        try:
            spec = specmod.load(path)
        except (specmod.SpecError, OSError, ValueError) as e:
            print(f"spec error: {path}: {e}")
            code = 2
            continue
        theme = a.theme or spec.get("theme", "neutral")
        linker = evidence.make_linker(spec, a.links)
        err, warn = check_one(spec, linker, theme)
        for e in err:
            print(f"spec error: {path}: {e}")
        if err:
            code = 2
            continue
        for w in warn:
            print(f"{os.path.basename(path)}: {w}")
        if warn and a.strict:
            code = max(code, 1)
        out = a.out or spec["_dir"]
        os.makedirs(out, exist_ok=True)
        stem = specmod.stem(spec)
        svgs = {}
        modes = ["light", "dark"] if a.mode == "both" or "html" in fmts else [a.mode]
        n = nframes(spec)
        for mode in modes:
            svgs[mode] = []
            for k in range(n):
                _, w, h, svg = render(spec, theme, mode, linker, k)
                svgs[mode].append(svg)
                if "svg" in fmts and (a.mode == "both" or mode == a.mode):
                    name = stem + (f"-{k + 1:02d}" if n > 1 else "") + ("-dark" if mode == "dark" else "")
                    p = os.path.join(out, name + ".svg")
                    with open(p, "w", encoding="utf-8") as f:
                        f.write('<?xml version="1.0" encoding="UTF-8"?>\n' + svg)
                    print(f"wrote {p} ({int(w)}x{int(h)})")
                    if a.png:
                        pp = png(p, w)
                        print(f"wrote {pp}" if pp else "png: no renderer (install Playwright or run on macOS)")
        if "html" in fmts:
            p = os.path.join(out, stem + ".html")
            nav = "<a href='index.html'>← all figures</a>" if os.path.exists(os.path.join(out, "index.html")) else None
            light, dark = svgs["light"], svgs.get("dark", svgs["light"])
            with open(p, "w", encoding="utf-8") as f:
                if spec["kind"] == "journey":
                    f.write(export.journey_html(spec, light, dark, linker, nav))
                else:
                    f.write(export.html(spec, light[0], dark[0], linker, nav))
            print(f"wrote {p}")
        if "md" in fmts:
            p = os.path.join(out, stem + ".md")
            with open(p, "w", encoding="utf-8") as f:
                f.write(export.markdown(spec, stem, linker))
            print(f"wrote {p}")
        built.append(dict(stem=stem, title=spec.get("title", ""), question=spec.get("question", ""),
                          kind=spec["kind"], order=spec.get("order", 99)))
    return code


def cmd_check(a):
    code = 0
    for path in a.specs:
        try:
            spec = specmod.load(path)
        except (specmod.SpecError, OSError, ValueError) as e:
            print(f"spec error: {path}: {e}")
            code = 2
            continue
        err, warn = check_one(spec, evidence.make_linker(spec, "none"), spec.get("theme", "neutral"))
        for e in err:
            print(f"spec error: {path}: {e}")
        for w in warn:
            print(f"{os.path.basename(path)}: {w}")
        if err:
            code = 2
        elif warn:
            code = max(code, 1)
        if not err and not warn:
            print(f"{os.path.basename(path)}: ok")
    return code


def cmd_index(a):
    entries = []
    for path in sorted(glob.glob(os.path.join(a.dir, "*.yaml")) + glob.glob(os.path.join(a.dir, "*.json"))):
        try:
            spec = specmod.load(path)
        except Exception:
            continue
        if spec.get("kind") not in RENDER:
            continue
        stem = specmod.stem(spec)
        if not os.path.exists(os.path.join(a.dir, stem + ".html")):
            continue
        entries.append(dict(order=spec.get("order", 99), title=spec.get("title", stem), question=spec.get("question"),
                            takeaway=spec.get("takeaway"),
                            kind=spec["kind"], html=stem + ".html",
                            svg=stem + ("-01" if spec["kind"] == "journey" else "") + ".svg",
                            svg_dark=stem + ("-01" if spec["kind"] == "journey" else "") + "-dark.svg"))
    entries.sort(key=lambda e: (e["order"], e["title"]))
    p = os.path.join(a.dir, "index.html")
    with open(p, "w", encoding="utf-8") as f:
        f.write(export.index_html(entries, a.title or os.path.basename(os.path.abspath(a.dir))))
    print(f"wrote {p} ({len(entries)} figures)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("specs", nargs="+")
    b.add_argument("--out")
    b.add_argument("--theme", choices=["neutral", "hashicorp", "mono"])
    b.add_argument("--mode", default="both", choices=["light", "dark", "both"])
    b.add_argument("--format", default="svg,html,md")
    b.add_argument("--links", default="auto", choices=["auto", "github", "vscode", "file", "none"])
    b.add_argument("--png", action="store_true")
    b.add_argument("--strict", action="store_true")
    c = sub.add_parser("check")
    c.add_argument("specs", nargs="+")
    s = sub.add_parser("scan")
    s.add_argument("repo")
    s.add_argument("--max-defs", type=int, default=400)
    p = sub.add_parser("pr")
    p.add_argument("repo")
    p.add_argument("--base")
    p.add_argument("--head")
    p.add_argument("--pr")
    o = sub.add_parser("outline")
    o.add_argument("doc")
    i = sub.add_parser("index")
    i.add_argument("dir")
    i.add_argument("--title")
    ic = sub.add_parser("icons")
    ic.add_argument("words", nargs="+")
    a = ap.parse_args()
    if a.cmd == "build":
        return cmd_build(a)
    if a.cmd == "check":
        return cmd_check(a)
    if a.cmd == "scan":
        print(evidence.scan(a.repo, a.max_defs))
    elif a.cmd == "pr":
        print(evidence.pr(a.repo, a.base, a.head, a.pr))
    elif a.cmd == "outline":
        print(evidence.outline(a.doc))
    elif a.cmd == "index":
        return cmd_index(a)
    elif a.cmd == "icons":
        hits, alias = search_icons(a.words)
        print("\n".join(hits[:60]) or "no icon")
        if alias:
            print("aliases: " + ", ".join(alias))
    return 0


if __name__ == "__main__":
    sys.exit(main())
