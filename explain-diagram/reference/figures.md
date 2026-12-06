# Choosing and writing figures

## The test every figure must pass

1. **It answers one question a newcomer or reviewer would ask.** The `question` field is required in practice, and it appears under the title.
2. **It fails the swap test.** If the figure still made sense after relabelling it for another repo, it says nothing about this one. "Frontend → API → DB" fails. "The gateway adds `x-api-key`, the agent never holds it" passes.
3. **Every element is evidence.** It has a `ref` to the file and line that makes it true, and `check` resolves it.
4. **It leaves things out.** Logging, config loading, retries and helpers that every repo has stay out unless this repo does something surprising with them.

## Which figure answers which question

| Reader question | Kind | Shape |
|---|---|---|
| What happens, step by step, when X? | `flow` | Lanes are the actors that take part; steps are numbered calls, checks and replies. Notes say why each step matters. |
| What runs where, and who can reach whom? | `map` | Columns carry meaning: network zones, trust levels, layers, or stages. Edges are labelled with what crosses them. |
| Which control stops which call? Who reads and writes which store? Which tests cover which path? | `matrix` | Rows are scenarios or components, columns are controls, stores or paths, cells are marks with an optional short note (`403`, `R/W`). |
| What does one item look like at each stage, and where can it be stopped or slip through? | `journey` | Follow one real item (a ticket, a record, an order, a request) down a numbered spine of stations. At each station show its **actual shape** there (an excerpt of the real file or payload, with the field that matters highlighted), the exits where it can be stopped or sent back, and the **holes** where it gets through when it should not. |
| What does this change do differently? | `flow` or `map` with `status` | Same figure as before the change, with steps or nodes marked `added`, `changed` (with `was:`) or `removed`. |

## Playbooks

### Repo (three to five figures, in reading order)

1. **A map** of what runs where. Choose columns that explain something: network zones, trust boundaries, or request stages. Never "frontend, backend, data" unless that split is the point.
2. **One or two flows** for the scenarios that matter most: the main request path, and the path that shows the design's key decision (an auth check, a retry, an async hand-off). Find them from entry points, routes, MCP tools, CLI commands, and the tests: a test name often states the scenario exactly.
3. **A matrix** if the repo has a set of controls, stores or scenarios that cross: tests × layers, components × stores (R/W), roles × permissions.
   - For a pipeline (a factory, an ETL, a workflow of agents and gates), lead with a **journey** instead of the map: the life of one item through it. It is the figure people remember.
4. Optional: a second map for deployment or data, if it differs from the runtime picture.

Set `order:` so the index reads top-down. The takeaway of each figure should be one sentence a reader can repeat.

### The life of one item (journey)

The strongest figure for any pipeline: data platforms, delivery workflows, agent factories, request handling. It is told one stop at a time, like a slide: a rail on top shows where the item is, one or two excerpts show the code working on the item's real values, and one sentence says what happened to it.

1. Pick **real items** with artifacts in the repo: a committed example, a golden test case, a fixture. Two items are better than one when one of them is dropped early (A is a bot, B is a person; A is missing a field, B is complete). Never invent one when a real one exists.
2. The rail: 8 to 14 stops, grouped under the component that runs them (`stages`). A stop label is one word or a question: `Bot?`, `Dedupe`, `Fields?`, `Verdict`. Mark model or agent calls with `call: true`.
3. Each excerpt shows the work done on the item, not the file. Quote the rule, then apply it to the item's values:
   `Event A: "dependabot[bot]"  → deleted()   × stops here`. Keep columns aligned. Cut to the lines that matter.
4. `say`: one or two short sentences about the item. "B hasn't been seen before, so it isn't a repeat." Not a description of the component.
5. To make a second point at the same stop (a hole you found, a second run), add a frame with `at: <stop>` instead of putting more text on the first.
6. End with a frame titled `What went wrong` (Expected / Got) when the item comes out wrong, at the last stop.
7. Holes are frames too. Find them by reading what each guard really checks, and **run it** when you safely can (feed the hook the command, run the checker on a failing input). Say in the footnote what was run and when.

### PR (one figure, sometimes two)

1. Run `pr`. Separate behaviour changes from mechanical ones (renames, docs, formatting). Mechanical changes are not drawn; mention them in one line when you deliver.
2. Find the scenario whose behaviour changed. Draw that flow (or map) **as it is after the change**, and mark each step `added`, `changed` with `was:`, or `removed`. Unchanged steps stay plain, so the reader sees what the change sits inside.
3. Set `source.pr`. The question is usually "what does X do differently after this change, and what can no longer happen?".
4. If callers of a changed symbol have no test references (the `pr` output says so), say it in the takeaway or the delivery note.
5. Deliver `<stem>.md` as the PR comment body.

### Doc

1. Run `outline`. A numbered list is a flow: one step per item, `n:` equal to the item number, `ref: README.md:<line>`. Two arrows may share a number when the item describes both (a check and its rejection).
2. Use the document's own names for components. Point lane refs at code if the repo has it.
3. One figure per numbered list. More than about 12 steps means two figures.

### Brief

1. Set `source.brief` to the request in a few words. The footer then says "from a brief, not verified against code".
2. Refs are optional. Do not invent product names, versions or numbers the brief does not give; say what you assumed when you deliver.

## Voice

Write the way the person who built it would explain it to a colleague at a whiteboard. Not ELI5, and not a report. The figure is read, so every word costs.

- Say what happened, with the item's own values: "A was opened by a bot, so Connect drops it here." Not "The filtering stage ensures that automated contributions are excluded."
- One sentence per thing. Two short sentences beat one long one with a semicolon.
- Arrows (`→`) belong inside excerpts, where they mean "becomes". In prose, use words.
- No labels on everything. A box needs a name; it rarely needs a subtitle, a note and a status as well. If the excerpt shows it, don't also say it.
- A title is a short noun phrase or a plain question: "GitHub rate limit", "Why this way?", "The life of a ticket". The `question` stays in the spec to keep the figure honest; it is not printed. Print a `lede` only when it is a fact the reader needs first.
- `check` runs a voice lint on prose fields: arrows, semicolons, em dashes and filler words ("ensure", "leverage", "robust", "seamless", "crucial"…). Fix every hit.

## Content rules

- Labels of lanes, nodes and columns: one to three words, the source's own names.
- Step and edge labels: a verb, a call or an identifier (`POST /reset`, `creds/logs-reader-dev`, `approve`). Identifiers render in mono automatically.
- Notes: only where the figure would be wrong without one. One sentence, under 18 words, saying why the step matters. "Leases a five-minute Postgres user for exactly one role" beats "Calls Vault".
- `outcome: deny` for a call that is refused, and `outcome: error` for a failure that loops back. Keep these to the steps that show a decision.
- `focus: true` on the one lane or node the question is about. Only one.
- Budgets: 8 lanes, 14 steps, 14 nodes, 16 edges, 12 rows, 8 columns. Past that, split the figure.
- Use `phase:` to group steps into two or three stages when a flow has more than about 8 steps.

## Review checklist (run on the PNG)

1. The question under the title is answered by the figure alone, without the notes. The notes add the why.
2. No label is a sentence. No note restates its label.
3. Every element has a ref that `check` resolves, unless the figure is a brief.
4. Zero `layout:` warnings. No label sits on a line, and no connector runs through a box.
5. The dark variant is readable.
6. Swap test: relabelled for another repo, the figure would be wrong.
7. The takeaway is one sentence someone could repeat in a review.
