# Spec format

A figure is one YAML (or JSON) file. The spec is semantic: no coordinates, no colours, no tool-specific fields. It is the source of truth, and every output is generated from it. Any other tool (Figma, draw.io, D2, a slide template) can be a renderer for the same file.

Use block style, or quote values that contain a comma. In `{a: b, c: d}` flow style an unquoted comma splits the value; `check` reports it as an unknown key.

## Common fields

```yaml
kind: flow | map | matrix | journey
id: my-figure            # optional; file stem otherwise
order: 1                 # position in index.html
title: "One allowed tool call: read_logs(env=dev)"
question: What happens, step by step, between the agent asking for logs and Postgres answering?
takeaway: One sentence the reader can repeat.   # HTML and Markdown, not the SVG
theme: neutral           # neutral | hashicorp | mono (accent colour only)
source:
  repo: ../path/to/repo  # relative to this file; enables ref checks and GitHub links
  commit: 4359275        # warns when the repo has moved on
  pr: 123 | base..head   # marks a PR figure
  doc: README.md "How it works"
  brief: "the request in a few words"   # marks the figure as not verified
```

## Refs

`path`, `path:line`, `path:line-line`, `path#symbol`, or `path:line#symbol`, relative to `source.repo`. `check` verifies that the file exists, the line is in range, and the symbol appears within eight lines of it (it reports where the symbol really is if not). `#symbol` alone resolves the line for links.

## flow

```yaml
notes: key                    # default: notes go to the numbered key (HTML, Markdown), not on the figure.
                              # `figure` adds a notes column to the drawing. Use it rarely.
groups:                       # optional boundaries over adjacent lanes
  - {id: backend, label: backend-net}
lanes:                        # left to right
  - {id: agent, label: Agent, tech: smolagents, icon: robot, ref: "agent/core.py#run_agent", focus: true}
  - {id: mcp, label: MCP server, icon: plug, group: backend, status: added}
steps:                        # top to bottom; numbered automatically
  - phase: Identity           # optional section rule before this step
    from: agent
    to: vault                 # omit `to` for a check inside one lane (drawn as a loop)
    label: AppRole login
    note: The agent's only secret is its own AppRole.
    ref: "lab/identity.py:33#vault_login"
    kind: call | return | async          # return = dashed, async = dotted
    outcome: deny | error                # bar end, red or amber
    status: added | changed | removed    # PR delta tint
    was: Bearer AGENT_KEY                # with status: changed
    n: 2                                 # override the number (doc steps)
```

## map

```yaml
columns:                      # ordered; give them meaning (zones, layers, stages)
  - {id: agentnet, label: agent-net and host}
groups:                       # optional, inside one column
  - {id: g1, label: cluster}
nodes:
  - {id: gateway, label: agentgateway, tech: JWT check + rules, icon: network, column: both, ref: "gateway/config.yaml", status: changed, focus: true}
edges:
  - {from: agent, to: gateway, label: tools/call + JWT, n: 2, kind: call | data | async, ref: "agent/core.py:67", status: added}
layout: fixed                 # optional: keep node order exactly as written
```

## matrix

```yaml
legend:                       # cell values are legend keys
  stop: {label: stops the call, mark: dot, tone: deny}
  pass: {label: lets it through, mark: ring, tone: muted}
cols:
  - {id: jwt, label: jwtAuth, icon: key, ref: "gateway/config.yaml:31"}
rows:
  - {id: t2, label: Prod restart, note: test 2, ref: "tests/test_2_prod_restart.py:7"}
cells:
  t2: {jwt: pass, guard: {v: stop, note: denied, ref: "gateway/config.yaml:51"}}
```

Marks: `dot`, `ring`, `half`, `check`, `cross`, `dash`, `text` (shows the value in a pill, for example `RW`). Tones: `text`, `muted`, `accent`, `ok`, `deny`, `warn`. A missing cell means "not reached" and stays empty.

## journey

One frame per stop. `build` writes `<stem>-01.svg` … `<stem>-NN.svg` (and `-dark`), a stepper page `<stem>.html` (arrow keys), and a Markdown walk-through.

```yaml
title: The life of a ticket
note: Ticket A is the eval fixture reject-missing-namespace. Hooks were run on 6 Dec   # footnote
stages:                       # rail groups, left to right
  - {id: agent, label: Agent}
  - {id: validate, label: validate-change.sh}
stops:                        # one frame each, in order
  - id: fields
    label: Fields?            # one word or a question, shown on the rail
    stage: agent
    call: true                # a model or agent call: red ring on the rail
    drop: A                   # item A stops here: an x on the rail from this frame on
    ref: "AGENTS.md:61"       # the code that does this stop (rail link)
    panels:                   # one or two excerpts, side by side
      - title: Agents.md · guards
        ref: "AGENTS.md:61"
        caption: conftest 0.71.1, on a stub plan     # optional, under the excerpt
        lines: |
          If required onboarding fields are missing,
          comment on that ticket listing them, then stop.

          Ticket A:  namespace missing   → comment, stop   × stops here
          Ticket B:  all five present    → go on
    say: The incomplete ticket stops here, with a comment.
  - id: conftest
    at: checks                # a second frame at an existing stop; adds no rail point
    panels: [...]
    say: ...
```

Spaces in `lines` are kept, so columns stay aligned. A line starting with `!` is highlighted. Lines too long for the panel are clipped and `check` names them: shorten them.

## Icons

Bundled Flight icons (MPL-2.0, see `assets/`). `explain_diagram.py icons <word>` searches them. Aliases: `agent`, `db`, `gateway`, `secret`, `policy`, `test`, `queue`, `cache`, `pr`, `ci`, `mcp`, `k8s`, `cli`, `browser` and more.

## Commands

```shell
python3 scripts/explain_diagram.py scan REPO                          # evidence for repo figures
python3 scripts/explain_diagram.py pr REPO --pr 123                   # or --base B --head H
python3 scripts/explain_diagram.py outline DOC.md
python3 scripts/explain_diagram.py build SPEC... [--out DIR] [--png] [--theme hashicorp] [--format svg,html,md] [--links github|vscode|file|none]
python3 scripts/explain_diagram.py check SPEC...                      # validate, ground, lint; exit 1 on warnings
python3 scripts/explain_diagram.py index DIR --title "repo, explained"
```
