"""Evidence from code and documents: repo scan, PR delta, document outline,
reference resolution (links), and the grounding check that keeps every element
tied to a file and line."""

from __future__ import annotations

import ast
import collections
import json
import os
import re
import subprocess

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next", ".terraform",
             "target", ".idea", ".vscode", ".pytest_cache", ".mypy_cache", "vendor", ".lab", "coverage"}
CODE_EXT = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".go", ".rs", ".java", ".kt", ".rb", ".cs", ".tf",
            ".sh", ".sql", ".hcl", ".php", ".swift", ".scala", ".c", ".cc", ".cpp", ".h"}
BINARY = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".woff", ".woff2", ".ttf", ".zip", ".gz", ".svg",
          ".lock", ".jar", ".bin", ".exe", ".so", ".dylib", ".mp4", ".webp"}
CONF_NAMES = {"Dockerfile", "docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml",
              "Taskfile.yml", "Makefile", "package.json", "pyproject.toml", "go.mod", "Cargo.toml"}


def git(repo, *args, check=False):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(r.stderr.strip())
    return r.stdout if r.returncode == 0 else ""


def list_files(repo):
    out = git(repo, "ls-files")
    if out:
        files = [f for f in out.splitlines() if not any(p in SKIP_DIRS for p in f.split("/"))]
        return [f for f in files if os.path.isfile(os.path.join(repo, f))]
    files = []
    for root, dirs, names in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for nm in names:
            files.append(os.path.relpath(os.path.join(root, nm), repo))
    return sorted(files)


def read(repo, f):
    try:
        with open(os.path.join(repo, f), encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


# --------------------------------------------------------------------------- definitions
RX = {
    ".ts": [r"^\s*export\s+(?:default\s+)?(?:async\s+)?function\s+(\w+)", r"^\s*(?:export\s+)?(?:async\s+)?function\s+(\w+)",
            r"^\s*(?:export\s+)?const\s+(\w+)\s*(?::[^=]+)?=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>",
            r"^\s*(?:export\s+)?(?:default\s+)?class\s+(\w+)", r"^\s*export\s+(?:interface|type)\s+(\w+)"],
    ".go": [r"^func\s+(?:\([^)]*\)\s*)?(\w+)", r"^type\s+(\w+)"],
    ".rs": [r"^\s*(?:pub\s+)?(?:async\s+)?fn\s+(\w+)", r"^\s*(?:pub\s+)?(?:struct|enum|trait)\s+(\w+)"],
    ".sh": [r"^\s*(?:function\s+)?([\w:-]+)\s*\(\)\s*\{"],
    ".sql": [r"(?i)^\s*create\s+(?:table|view|function|schema)\s+(?:if\s+not\s+exists\s+)?([\w.]+)"],
    ".rb": [r"^\s*def\s+([\w?!.]+)", r"^\s*class\s+(\w+)"],
    ".java": [r"^\s*(?:public|private|protected)?\s*(?:static\s+)?(?:class|interface|enum)\s+(\w+)",
              r"^\s*(?:public|private|protected)\s+[\w<>\[\], ]+\s+(\w+)\s*\("],
}
RX[".tsx"] = RX[".js"] = RX[".jsx"] = RX[".mjs"] = RX[".ts"]
RX[".kt"] = RX[".cs"] = RX[".java"]
TF_RX = [(r'^\s*(resource|data)\s+"([\w-]+)"\s+"([\w-]+)"', lambda m: f"{'data.' if m.group(1) == 'data' else ''}{m.group(2)}.{m.group(3)}"),
         (r'^\s*module\s+"([\w-]+)"', lambda m: f"module.{m.group(1)}"),
         (r'^\s*(variable|output)\s+"([\w-]+)"', lambda m: f"{'var' if m.group(1) == 'variable' else 'output'}.{m.group(2)}")]


def definitions(path, text):
    """[(line, symbol, extra)] for one file."""
    ext = os.path.splitext(path)[1]
    out = []
    if ext in (".md", ".mdx", ".rst"):
        return [(i, "§ " + m.group(2).strip(), "heading") for i, ln in enumerate(text.splitlines(), 1)
                for m in [re.match(r"^(#{1,6})\s+(.*)", ln)] if m]
    if ext in (".yaml", ".yml"):
        return [(i, m.group(1), "key") for i, ln in enumerate(text.splitlines(), 1)
                for m in [re.match(r"^\s{0,4}([A-Za-z_][\w-]*):", ln)] if m]
    if ext == ".py":
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return out
        for nd in tree.body:
            if isinstance(nd, (ast.FunctionDef, ast.AsyncFunctionDef)):
                decs = [ast.unparse(d) if hasattr(ast, "unparse") else "" for d in nd.decorator_list]
                out.append((nd.lineno, nd.name, " ".join("@" + d for d in decs if d)))
            elif isinstance(nd, ast.ClassDef):
                out.append((nd.lineno, nd.name, "class"))
                for sub in nd.body:
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)) and not (
                            sub.name.startswith("__") and sub.name != "__call__"):
                        out.append((sub.lineno, f"{nd.name}.{sub.name}", ""))
        return out
    lines = text.splitlines()
    if ext in (".tf", ".hcl"):
        for i, ln in enumerate(lines, 1):
            for rx, fmt in TF_RX:
                m = re.match(rx, ln)
                if m:
                    out.append((i, fmt(m), ""))
        return out
    for rx in RX.get(ext, []):
        for i, ln in enumerate(lines, 1):
            m = re.match(rx, ln)
            if m and m.group(1) not in ("if", "for", "while", "switch", "return", "catch"):
                out.append((i, m.group(1), ""))
    return sorted(set(out))


def yaml_keys(text, parent):
    """Top-level children of `parent:` in a YAML file, with line numbers (no PyYAML needed)."""
    out, inside, indent = [], False, None
    for i, ln in enumerate(text.splitlines(), 1):
        if re.match(rf"^{parent}:\s*$", ln):
            inside, indent = True, None
            continue
        if inside:
            if ln.strip() == "" or ln.lstrip().startswith("#"):
                continue
            if not ln.startswith(" "):
                break
            ind = len(ln) - len(ln.lstrip())
            if indent is None:
                indent = ind
            if ind == indent:
                m = re.match(r"^\s*([\w.:-]+):", ln)
                if m:
                    out.append((i, m.group(1)))
    return out


# --------------------------------------------------------------------------- scan
def _front(t, key):
    m = re.search(rf"^{key}:\s*(.+)$", t[:1500], re.M)
    return m.group(1).strip().strip("\"'")[:110] if m else ""


def _harness(files, texts):
    """Agent-native repos: the hooks, skills, subagents, rules and instruction files are the entry
    points, and shell scripts say what they do in their header comment."""
    out = []
    for f in files:
        t = texts.get(f, "")
        base = os.path.basename(f)
        if base == "hooks.json" or (base in ("settings.json", "settings.local.json") and "/.claude/" in "/" + f):
            try:
                hooks = json.loads(t).get("hooks", {})
            except (ValueError, AttributeError):
                continue
            for event, entries in hooks.items():
                cmds = []
                for e in entries if isinstance(entries, list) else []:
                    for h in e.get("hooks", [e]) if isinstance(e, dict) else []:
                        if isinstance(h, dict) and h.get("command"):
                            cmds.append(h["command"] + (f" (loop_limit {h['loop_limit']})" if h.get("loop_limit") else ""))
                ln = next((i for i, x in enumerate(t.splitlines(), 1) if f'"{event}"' in x), 0)
                out.append(f"- hook {event} ({f}:{ln}): " + ", ".join(cmds))
        elif base == "SKILL.md":
            out.append(f"- skill `{_front(t, 'name') or os.path.basename(os.path.dirname(f))}` ({f}): {_front(t, 'description')}")
        elif re.search(r"(^|/)\.(cursor|claude)/agents/[^/]+\.md$", f):
            ro = " [readonly]" if re.search(r"^readonly:\s*true", t[:800], re.M) else ""
            out.append(f"- subagent `{base[:-3]}` ({f}){ro}: {_front(t, 'description')}")
        elif re.search(r"(^|/)\.cursor/rules/.+\.mdc$", f):
            out.append(f"- rule {f}: {_front(t, 'description')}" + (" [always]" if "alwaysApply: true" in t[:800] else ""))
        elif base in ("AGENTS.md", "CLAUDE.md", ".cursorrules", "GEMINI.md"):
            heads = [f"{s}:{ln}" for ln, s, _ in definitions(f, t)][:12]
            out.append(f"- instructions {f}: " + ", ".join(heads))
        elif f.endswith(".sh"):
            lines = t.splitlines()[1:6]
            head = next((x.lstrip("# ").strip() for x in lines if x.startswith("#") and len(x) > 3), "")
            out.append(f"- script {f}" + (f": {head[:110]}" if head else ""))
        elif f.endswith(".rego"):
            pkg = re.search(r"^package\s+([\w.]+)", t, re.M)
            rules = sorted({m for m in re.findall(r"^(deny|warn|violation|allow)\b", t, re.M)})
            out.append(f"- rego {f}: package {pkg.group(1) if pkg else '?'}; rules {', '.join(rules) or '-'}")
    return (["", "## Agent harness, scripts and policies"] + out) if out else []


def scan(repo, max_defs=400):
    repo = os.path.abspath(repo)
    files = list_files(repo)
    sha = git(repo, "rev-parse", "--short", "HEAD").strip()
    remote = git(repo, "remote", "get-url", "origin").strip()
    out = [f"# Repo scan: {os.path.basename(repo)}" + (f" @ {sha}" if sha else ""), ""]
    if remote:
        out.append(f"remote: {remote}")
    # languages
    by_ext = collections.Counter()
    lines_ext = collections.Counter()
    texts = {}
    for f in files:
        ext = os.path.splitext(f)[1] or os.path.basename(f)
        by_ext[ext] += 1
        if os.path.getsize(os.path.join(repo, f)) < 400_000 and ext not in BINARY:
            t = read(repo, f)
            texts[f] = t
            lines_ext[ext] += t.count("\n")
    out.append(f"files: {len(files)}, lines: {sum(lines_ext.values())}")
    out.append("languages: " + ", ".join(f"{e} {by_ext[e]} files/{lines_ext[e]} lines"
                                         for e, _ in lines_ext.most_common(10)))
    out += ["", "## Layout"]
    dirs = collections.defaultdict(list)
    for f in files:
        dirs[f.split("/")[0] if "/" in f else "."].append(f)
    for d in sorted(dirs):
        fs = dirs[d]
        sample = ", ".join(os.path.basename(x) for x in fs[:6]) + (" …" if len(fs) > 6 else "")
        doc = ""
        for x in fs:
            if x.endswith(".py") and texts.get(x, "").lstrip().startswith(('"""', "'''")):
                doc = texts[x].lstrip()[3:].split("\n")[0].strip()
                break
        out.append(f"- {d}/ ({len(fs)}): {sample}" + (f" -- {doc}" if doc else ""))

    # entry points and runtime topology
    out += ["", "## Entry points and runtime"]
    for f in files:
        t = texts.get(f, "")
        base = os.path.basename(f)
        if base in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
            svcs = yaml_keys(t, "services")
            for k, (ln, svc) in enumerate(svcs):
                end = svcs[k + 1][0] - 1 if k + 1 < len(svcs) else ln + 40
                block = t.splitlines()[ln:end]
                img = next((b.split("image:")[1].strip() for b in block if "image:" in b), "")
                bld = next((b.split("build:")[1].strip() for b in block if "build:" in b), "")
                out.append(f"- compose service `{svc}` ({f}:{ln}) {('image ' + img) if img else ('build ' + bld) if bld else ''}")
            for ln, net in yaml_keys(t, "networks"):
                out.append(f"- compose network `{net}` ({f}:{ln})")
        elif base == "Taskfile.yml":
            ks = yaml_keys(t, "tasks")
            out.append(f"- Taskfile tasks ({f}): " + ", ".join(f"{k}:{ln}" for ln, k in ks[:30]))
        elif base == "Makefile":
            ts = re.findall(r"^([\w-]+):", t, re.M)
            out.append(f"- Makefile targets ({f}): " + ", ".join(ts[:30]))
        elif base == "package.json":
            m = re.search(r'"scripts"\s*:\s*\{([^}]*)\}', t, re.S)
            if m:
                out.append(f"- npm scripts ({f}): " + ", ".join(re.findall(r'"([\w:-]+)"\s*:', m.group(1))))
        elif base == "Dockerfile" or base.endswith(".Dockerfile"):
            cmd = [l for l in t.splitlines() if l.startswith(("CMD", "ENTRYPOINT"))]
            out.append(f"- Dockerfile {f}: {cmd[-1] if cmd else ''}")
        elif f.startswith(".github/workflows/"):
            out.append(f"- CI workflow {f}")
    pats = [
        (r'if __name__ == ["\']__main__["\']', "python main"),
        (r"@(?:\w+\.)?tool\(", "MCP tool"),
        (r"@(?:app|router|\w+)\.(get|post|put|patch|delete|route)\(([^)]*)\)", "HTTP route"),
        (r"\b(?:app|router)\.(get|post|put|patch|delete)\(\s*['\"]([^'\"]+)", "HTTP route"),
        (r"http\.HandleFunc\(\s*\"([^\"]+)", "HTTP route"),
        (r"^func main\(", "go main"),
        (r"argparse\.ArgumentParser|@click\.command|typer\.Typer", "CLI"),
        (r"^\s*def test_\w+|^\s*async def test_\w+", "test"),
    ]
    found = collections.defaultdict(list)
    for f, t in texts.items():
        if os.path.splitext(f)[1] not in CODE_EXT:
            continue
        for i, ln in enumerate(t.splitlines(), 1):
            for rx, what in pats:
                if re.search(rx, ln):
                    nxt = ""
                    if what == "MCP tool":
                        m = re.search(r"def (\w+)", "\n".join(t.splitlines()[i:i + 3]))
                        nxt = m.group(1) if m else ""
                    elif what == "test":
                        nxt = re.search(r"def (\w+)", ln).group(1)
                    found[what].append(f"{f}:{i}" + (f" {nxt}" if nxt else f" {ln.strip()[:70]}" if what == "HTTP route" else ""))
    for what in ("python main", "go main", "CLI", "HTTP route", "MCP tool"):
        if found[what]:
            out.append(f"- {what}: " + "; ".join(found[what][:20]))
    if found["test"]:
        out.append(f"- tests ({len(found['test'])}): " + "; ".join(found["test"][:40]))

    out += _harness(files, texts)

    # definitions
    out += ["", "## Definitions (file:line symbol)"]
    count = 0
    for f in files:
        if os.path.splitext(f)[1] not in CODE_EXT or "/test" in "/" + f and count > max_defs / 2:
            continue
        defs = definitions(f, texts.get(f, ""))
        if not defs:
            continue
        shown = defs[:25]
        out.append(f"- {f}: " + ", ".join(f"{s}:{ln}" + (f" {x}" if x and x != 'class' else "") for ln, s, x in shown)
                   + (f" … +{len(defs) - 25}" if len(defs) > 25 else ""))
        count += len(shown)
        if count > max_defs:
            out.append("- (definitions truncated)")
            break

    # internal imports
    out += ["", "## Internal imports (who uses whom)"]
    mods = {}
    for f in files:
        if f.endswith(".py"):
            mods[f[:-3].replace("/", ".").removesuffix(".__init__")] = f
    edges = collections.defaultdict(set)
    for f, t in texts.items():
        if f.endswith(".py"):
            for m in re.findall(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))", t, re.M):
                name = m[0] or m[1]
                for mod, mf in mods.items():
                    if (name == mod or name.startswith(mod + ".")) and mf != f:
                        edges[f].add(mf)
        elif os.path.splitext(f)[1] in (".ts", ".tsx", ".js", ".jsx", ".mjs"):
            for m in re.findall(r"""from\s+['"](\.[^'"]+)['"]""", t):
                edges[f].add(os.path.normpath(os.path.join(os.path.dirname(f), m)))
    for f in sorted(edges):
        out.append(f"- {f} -> {', '.join(sorted(edges[f]))}")

    # configuration surface
    envs = collections.defaultdict(set)
    hosts = collections.defaultdict(set)
    for f, t in texts.items():
        if os.path.splitext(f)[1] not in CODE_EXT and os.path.basename(f) not in CONF_NAMES and not f.endswith((".yaml", ".yml")):
            continue
        for v in re.findall(r"""(?:os\.environ(?:\.get)?[\[(]\s*['"]|getenv\(\s*['"]|process\.env\.)(\w+)""", t):
            envs[v].add(f)
        for h in re.findall(r"https?://([\w.-]+(?::\d+)?)", t):
            if not re.search(r"(github\.com|example\.com|schema|w3\.org|taskfile|docs\.)", h):
                hosts[h].add(f)
    if envs:
        out += ["", "## Environment variables read"]
        out.append(", ".join(f"{k} ({', '.join(sorted(v))[:60]})" for k, v in sorted(envs.items())[:60]))
    if hosts:
        out += ["", "## Hosts and endpoints in code and config"]
        out.append(", ".join(f"{k} ({len(v)} files)" for k, v in sorted(hosts.items())[:40]))

    # git history
    log = git(repo, "log", "--name-only", "--pretty=format:@@%h %s", "-n", "400")
    if log:
        commits, cur = [], None
        for ln in log.splitlines():
            if ln.startswith("@@"):
                cur = [ln[2:], []]
                commits.append(cur)
            elif ln.strip() and cur:
                cur[1].append(ln.strip())
        out += ["", f"## Git history ({len(commits)} commits scanned)"]
        out += [f"- {c[0]}" for c in commits[:10]]
        churn = collections.Counter(f for c in commits for f in c[1])
        out.append("hotspots: " + ", ".join(f"{f} ({k})" for f, k in churn.most_common(12)))
        pairs = collections.Counter()
        for _, fs in commits:
            fs = sorted(set(x for x in fs if os.path.splitext(x)[1] in CODE_EXT))
            if 1 < len(fs) <= 12:
                for i in range(len(fs)):
                    for j in range(i + 1, len(fs)):
                        pairs[(fs[i], fs[j])] += 1
        co = [(a, b, k) for (a, b), k in pairs.most_common(15) if k >= 2]
        if co:
            out.append("change together: " + "; ".join(f"{a} + {b} ({k})" for a, b, k in co))

    docs = [f for f in files if f.endswith((".md", ".mdx", ".rst"))]
    if docs:
        out += ["", "## Documents"]
        for f in docs[:30]:
            t = texts.get(f, "")
            h = re.findall(r"^#{1,2} (.+)$", t, re.M)
            nl = len(re.findall(r"^\s*\d+\.\s", t, re.M))
            out.append(f"- {f}: {len(h)} headings" + (f", {nl} numbered items" if nl else "") +
                       (f" -- {h[0]}" if h else ""))
    return "\n".join(out)


# --------------------------------------------------------------------------- PR delta
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@ ?(.*)$")


def parse_diff(text):
    files, cur = [], None
    for ln in text.splitlines():
        if ln.startswith("diff --git"):
            m = re.match(r"diff --git a/(.+?) b/(.+)$", ln)
            cur = dict(old=m.group(1), new=m.group(2), status="M", hunks=[], add=0, rem=0)
            files.append(cur)
        elif cur is None:
            continue
        elif ln.startswith("new file"):
            cur["status"] = "A"
        elif ln.startswith("deleted file"):
            cur["status"] = "D"
        elif ln.startswith("rename from"):
            cur["status"] = "R"
        elif ln.startswith("@@"):
            m = HUNK.match(ln)
            if m:
                cur["hunks"].append(dict(old=int(m.group(1)), oldn=int(m.group(2) or 1), new=int(m.group(3)),
                                         newn=int(m.group(4) or 1), ctx=m.group(5).strip(), lines=[]))
        elif cur["hunks"] and ln[:1] in "+- " and not ln.startswith(("+++", "---")):
            cur["hunks"][-1]["lines"].append(ln)
            if ln.startswith("+"):
                cur["add"] += 1
            elif ln.startswith("-"):
                cur["rem"] += 1
    return files


def enclosing(defs, line):
    best = None
    for ln, sym, _ in defs:
        if ln <= line:
            best = sym
    return best


def pr(repo, base=None, head=None, number=None):
    repo = os.path.abspath(repo)
    meta = {}
    if number:
        import json
        r = subprocess.run(["gh", "pr", "view", str(number), "--json",
                            "title,body,baseRefName,headRefName,url,headRefOid,baseRefOid,number"],
                           capture_output=True, text=True, cwd=repo)
        if r.returncode:
            raise RuntimeError(r.stderr.strip())
        meta = json.loads(r.stdout)
        d = subprocess.run(["gh", "pr", "diff", str(number)], capture_output=True, text=True, cwd=repo).stdout
        base, head = meta.get("baseRefOid"), meta.get("headRefOid")
    else:
        base = base or ("main" if git(repo, "rev-parse", "--verify", "main") else "master")
        head = head or "HEAD"
        mb = git(repo, "merge-base", base, head).strip() or base
        d = git(repo, "diff", "-U3", "--find-renames", f"{mb}..{head}")
        meta = dict(title=git(repo, "log", "-1", "--pretty=%s", head).strip(), base=base, head=head)
        base = mb
    files = parse_diff(d)
    have_base = bool(git(repo, "cat-file", "-t", base or "")) if base else False
    have_head = bool(git(repo, "cat-file", "-t", head or "")) if head else False
    out = [f"# PR delta: {meta.get('title', '')}"]
    if meta.get("url"):
        out.append(meta["url"])
    out.append(f"base {str(base)[:10]} -> head {str(head)[:10]}; {len(files)} files, "
               f"+{sum(f['add'] for f in files)} -{sum(f['rem'] for f in files)}")
    if meta.get("body"):
        out += ["", "## Description", meta["body"].strip()[:3000]]
    out += ["", "## Files"]
    changed_syms = collections.OrderedDict()
    for f in files:
        path = f["new"] if f["status"] != "D" else f["old"]
        out.append(f"- [{f['status']}] {path} +{f['add']} -{f['rem']}")
        old_t = git(repo, "show", f"{base}:{f['old']}") if have_base and f["status"] != "A" else ""
        new_t = git(repo, "show", f"{head}:{f['new']}") if have_head and f["status"] != "D" else (
            read(repo, f["new"]) if f["status"] != "D" else "")
        od, nd = definitions(f["old"], old_t), definitions(f["new"], new_t)
        os_, ns_ = {s for _, s, _ in od}, {s for _, s, _ in nd}
        added = sorted(ns_ - os_)
        removed = sorted(os_ - ns_)
        if added:
            out.append("  added: " + ", ".join(f"{s}:{next(l for l, x, _ in nd if x == s)}" for s in added[:20]))
        if removed:
            out.append("  removed: " + ", ".join(removed[:20]))
        touched = []
        for h in f["hunks"]:
            sym = None
            # first changed new-side line in the hunk
            ln_new = h["new"]
            for l in h["lines"]:
                if l.startswith("+"):
                    break
                if l.startswith(" "):
                    ln_new += 1
            sym = enclosing(nd, ln_new) or enclosing(od, h["old"]) or (h["ctx"][:60] or None)
            touched.append((sym, ln_new, h))
        mod = []
        for sym, ln, h in touched:
            if sym and sym not in added and sym not in mod:
                mod.append(sym)
            changed_syms.setdefault((path, sym or f"line {ln}"), []).append(ln)
        if mod:
            out.append("  modified: " + ", ".join(f"{s}" for s in mod[:20]))
        for sym, ln, h in touched[:12]:
            body = [l for l in h["lines"] if l[:1] in "+-"][:10]
            out.append(f"  @@ {path}:{ln} in {sym or '?'}")
            out += ["    " + l[:140] for l in body]
    # blast radius
    out += ["", "## Callers of changed symbols (head working tree)"]
    files_all = list_files(repo)
    texts = {f: read(repo, f) for f in files_all if os.path.splitext(f)[1] in CODE_EXT}
    code_syms = [(path, sym) for (path, sym) in changed_syms
                 if sym and not sym.startswith(("line ", "§")) and os.path.splitext(path)[1] in CODE_EXT
                 and os.path.splitext(path)[1] not in (".sh",) and re.match(r"^[\w.]+$", sym)]
    for path, sym in code_syms[:25]:
        name = sym.split(".")[-1]
        if len(name) < 4:
            continue
        hits = []
        for f, t in texts.items():
            for i, l in enumerate(t.splitlines(), 1):
                if re.search(rf"\b{re.escape(name)}\b", l) and not re.match(rf"^\s*(def|function|func|class)\s+{re.escape(name)}\b", l.strip()) and not (f == path and re.search(rf"(def|function|class)\s+{re.escape(name)}", l)):
                    hits.append(f"{f}:{i}")
        tests = [h for h in hits if "test" in h.lower()]
        out.append(f"- {path} {sym}: {len(hits)} references" + (f", {len(tests)} in tests" if tests else ", no test references") +
                   (": " + ", ".join(hits[:8]) if hits else ""))
    return "\n".join(out)


# --------------------------------------------------------------------------- document outline
def outline(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    out = [f"# Outline: {path}", ""]
    in_code = False
    sec = None
    for i, ln in enumerate(lines, 1):
        if ln.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = re.match(r"^(#{1,6})\s+(.*)", ln)
        if m:
            sec = m.group(2)
            out.append(f"{'  ' * (len(m.group(1)) - 1)}- L{i} {sec}")
            continue
        m = re.match(r"^(\s*)(\d+)[.)]\s+(.*)", ln)
        if m:
            out.append(f"{'  ' * 4}{m.group(2)}. L{i} {m.group(3)[:110]}")
            continue
        m = re.search(r"!\[([^\]]*)\]\(([^)]+)\)", ln)
        if m:
            out.append(f"{'  ' * 4}image L{i}: {m.group(2)} ({m.group(1)[:60]})")
        m = re.match(r"^\s*(Figure \d+[:.].*)", ln)
        if m:
            out.append(f"{'  ' * 4}caption L{i}: {m.group(1)[:100]}")
    return "\n".join(out)


# --------------------------------------------------------------------------- references
REF = re.compile(r"^(?P<path>[^:#\s]+)(?::(?P<l1>\d+)(?:-(?P<l2>\d+))?)?(?:#(?P<sym>[\w.$:\[\]\"'-]+))?$")


def parse_ref(ref):
    if not ref:
        return None
    m = REF.match(str(ref).strip())
    if not m:
        return None
    d = m.groupdict()
    return dict(path=d["path"], l1=int(d["l1"]) if d["l1"] else None, l2=int(d["l2"]) if d["l2"] else None,
                sym=d["sym"])


def repo_root(spec):
    src = spec.get("source") or {}
    r = src.get("repo")
    if not r:
        return None
    return os.path.normpath(os.path.join(spec["_dir"], os.path.expanduser(str(r))))


def find_symbol(text, sym):
    """Line of the definition of sym (or of its first mention)."""
    parts = sym.split(".")
    last = parts[-1]
    lines = text.splitlines()
    pats = [rf"^\s*(async\s+)?(def|function|func|class|fn|type|const|let|var)\s+{re.escape(last)}\b",
            rf'^\s*(resource|data|module|variable|output)\s+"[\w-]*"?\s*"?{re.escape(last)}"',
            rf"^\s*{re.escape(last)}\s*[:=(]", rf"\b{re.escape(last)}\b"]
    for p in pats:
        for i, ln in enumerate(lines, 1):
            if re.search(p, ln):
                return i
    return None


def make_linker(spec, mode="auto"):
    root = repo_root(spec)
    src = spec.get("source") or {}
    if mode == "none":
        return lambda ref: None
    gh = None
    if root and os.path.isdir(root) and mode in ("auto", "github"):
        url = git(root, "remote", "get-url", "origin").strip()
        m = re.match(r"(?:git@github\.com:|https://github\.com/)([^/]+/[^/]+?)(?:\.git)?$", url)
        if m:
            sha = str(src.get("commit") or git(root, "rev-parse", "HEAD").strip())
            gh = f"https://github.com/{m.group(1)}/blob/{sha}/"
    cache = {}

    def link(ref):
        r = parse_ref(ref)
        if not r:
            return None
        base = root or spec["_dir"]
        line = r["l1"]
        if not line and r["sym"]:
            key = (r["path"], r["sym"])
            if key not in cache:
                cache[key] = find_symbol(read(base, r["path"]), r["sym"])
            line = cache[key]
        if gh:
            return gh + r["path"] + (f"#L{line}" if line else "")
        full = os.path.join(base, r["path"])
        if mode == "file":
            return "file://" + full
        return f"vscode://file{full}" + (f":{line}" if line else "")
    return link


def ground(spec):
    """Check every reference against the repo. Returns a list of warnings."""
    from .spec import elements_with_refs
    warn = []
    root = repo_root(spec)
    src = spec.get("source") or {}
    is_brief = bool(src.get("brief")) or src.get("kind") == "brief"
    base = root or spec["_dir"]
    if src.get("repo") and not (root and os.path.isdir(root)):
        return [f"ground: source.repo '{src.get('repo')}' not found (resolved to {root})"]
    if root and src.get("commit"):
        head = git(root, "rev-parse", "HEAD").strip()
        if head and not head.startswith(str(src["commit"])):
            warn.append(f"ground: spec was written against {src['commit']}, repo is now at {head[:7]}; re-check refs")
    for what, ref in elements_with_refs(spec):
        if ref == "-":  # removed by the change: it lives in the base commit, not in the tree
            continue
        if not ref:
            if root and not is_brief:
                warn.append(f"ground: {what} has no ref; tie it to a file:line or mark the spec as a brief")
            continue
        r = parse_ref(ref)
        if not r:
            warn.append(f"ground: {what} ref {ref!r} is not path[:line][#symbol]")
            continue
        full = os.path.join(base, r["path"])
        if not os.path.isfile(full):
            warn.append(f"ground: {what} ref {ref!r}: file not found")
            continue
        text = read(base, r["path"])
        n = text.count("\n") + 1
        if r["l1"] and r["l1"] > n:
            warn.append(f"ground: {what} ref {ref!r}: file has {n} lines")
            continue
        if r["sym"]:
            last = r["sym"].split(".")[-1]
            if not re.search(rf"\b{re.escape(last)}\b", text):
                warn.append(f"ground: {what} ref {ref!r}: '{r['sym']}' does not appear in {r['path']}")
            elif r["l1"]:
                lines = text.splitlines()
                lo, hi = max(0, r["l1"] - 9), min(len(lines), (r["l2"] or r["l1"]) + 8)
                if not any(re.search(rf"\b{re.escape(last)}\b", l) for l in lines[lo:hi]):
                    at = find_symbol(text, r["sym"])
                    warn.append(f"ground: {what} ref {ref!r}: '{r['sym']}' is not near line {r['l1']}"
                                + (f" (found at {at})" if at else ""))
    return warn
