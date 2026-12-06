---
name: explain-diagram
description: Draw figures that explain a repository, a pull request, a document section, or a system described in a brief, so a reader understands it from the figure instead of the code. Each figure answers one reader question, ties every element to a file and line, and builds to SVG, interactive HTML, Mermaid and Markdown from one tool-agnostic spec. Use for /explain-diagram, or when asked to diagram, explain or visualize a repo, a PR, a doc section, or how something works.
---

# explain-diagram

Most generated diagrams draw structure: a box per service, an arrow per import. That picture fits a thousand repos and explains none of them. This skill draws **behaviour and decisions**: what happens when X, who can reach what, which control stops which call, and what a change does differently. Every figure answers one question, every element points to the code that makes it true, and nothing appears that the source does not contain.

Everything the skill needs is next to this file:

| Path | Contents |
|---|---|
| `reference/figures.md` | Which figure answers which question, playbooks for repo, PR, doc and brief, content rules, review checklist. **Read before choosing figures.** |
| `reference/format.md` | The spec format (the universal source), every field, refs, outputs. **Read before writing a spec.** |
| `examples/*.yaml` | Seven reviewed specs: map, flow, matrix, journey, PR delta, doc, brief. Read the closest one. |
| `scripts/explain_diagram.py` | The CLI: `scan`, `pr`, `outline`, `build`, `check`, `index`, `icons`. Python 3.9+, PyYAML. |

## Invocation

```
/explain-diagram <target> [question] [--out DIR] [--theme neutral|hashicorp|mono]
```

Pick the mode from the target, without asking:

| Target looks like | Mode |
|---|---|
| A directory, a repo URL, "this repo" | **repo**: three to five figures and an index page |
| A PR number or URL, `base..head`, a branch, "this change" | **pr**: one delta figure (sometimes two) and a comment body |
| A document path, optionally with a section or "Figure N" | **doc**: one figure per numbered list or section |
| Plain text describing a system or process | **brief**: one figure, marked as not verified against code |

An optional question narrows the work: `/explain-diagram . "how does auth work?"` makes the one figure that answers it.

Outputs go to `--out`, default `diagrams/` next to the source (for a repo, `<repo>/docs/diagrams/explained/`). Ask before writing into a repo you were not asked to change; a folder outside it is fine.

## Workflow

1. **Gather evidence, don't guess.**
   - repo: `python3 <skill>/scripts/explain_diagram.py scan <repo>`, then read the entry points and the files the scan points at. The scan lists services, entry points, definitions with line numbers, internal imports, env vars, hosts, git hotspots and co-change; in agent-native repos also the harness (hooks, skills, subagents, rules, instruction files) and what each script says it does. When a figure claims a guard stops or misses something, run the guard on that input if you safely can.
   - pr: `... pr <repo> --pr N` (needs `gh`) or `... pr <repo> --base B --head H`. It lists changed files, added, removed and modified symbols, hunks, and callers of changed symbols. Read the diff of the files that change behaviour.
   - doc: `... outline <doc>` for headings and numbered lists with line numbers; read the section.
   - brief: the user's words. Ask at most one round of questions, only for things that would change the figure.
2. **Choose the questions** with `reference/figures.md`. Write each figure's `question` before anything else. If you cannot state the question, the figure is not worth drawing.
3. **Draft the inventory** in your head or scratch: lanes or nodes with their refs, then the steps or edges as `from -> to : label`. Every element needs a `ref` (`path:line#symbol`) in repo, PR and doc modes. If a step needs a component the source does not name, ask rather than invent.
4. **Write the spec**, one YAML per figure, in `<out>/`. Use block style or quote any value with a comma. Write it in the voice of `reference/figures.md` ("Voice"): the person who built it explaining it to a colleague. Little text, the item's own values, one sentence per point. If a figure needs a paragraph to be understood, it is the wrong figure.
5. **Build and check.**
   ```shell
   python3 <skill>/scripts/explain_diagram.py build <out>/*.yaml --png
   ```
   Fix every `spec error`, `ground:`, `content:`, `voice:` and `layout:` line. The bar is zero warnings. `ground:` means a ref does not point at what the figure claims: fix the ref or the figure, never silence it.
6. **Look at the PNG** (light and dark) and run the checklist at the end of `reference/figures.md`. Two rounds are normal.
7. **Index** (repo mode): `... index <out> --title "<repo>, explained"`. Then rebuild once with `--format html` so every page links back to the index.
8. **Deliver**: the index or figure HTML, the SVGs, and for a PR the `.md` file (Mermaid plus numbered key, ready to paste as a PR comment). In one or two lines, say what each figure answers and anything you decided that the source did not settle.

## Outputs

One spec builds every format, so they cannot drift:

- `<stem>.svg`, `<stem>-dark.svg`: standalone SVG. Opens in any browser, GitHub, Figma, draw.io, Keynote or Google Slides. Elements link to the code when the repo has a GitHub remote, else to `vscode://`.
- `<stem>.html`: the figure with a light/dark toggle and a numbered key (step, who, what, why, code link). Hovering a row highlights the element.
- `<stem>.md`: Markdown with Mermaid (renders natively on GitHub and GitLab) and the numbered key.
- `index.html`: the repo explainer, figures in reading order.
- `<stem>.png` with `--png`: preview through Playwright if installed, else macOS Quick Look.

## Limits

- Four figure kinds: `flow`, `map`, `matrix`, `journey` (the life of one item, one frame per stop: a rail, the real excerpt, one sentence). Layout is automatic within each kind; the author controls order (lanes, columns, rows). The map reorders nodes within a column to reduce crossings (`layout: fixed` turns that off).
- The evidence tools use the Python AST and regex for other languages. They find; you read. They do not replace reading the code.
- Refs are checked against the working tree. For a removed step in a PR, leave `ref` empty and set `status: removed`.
