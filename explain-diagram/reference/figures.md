# Choosing and writing figures

## The test every figure must pass

1. **It answers one question a newcomer or reviewer would ask.** The `question` field is required in practice, and it appears under the title.
2. **It fails the swap test.** If the figure still made sense after relabelling it for another repo, it says nothing about this one. "Frontend → API → DB" fails. "The gateway adds `x-api-key`, the agent never holds it" passes.
3. **Every element is evidence.** It has a `ref` to the file and line that makes it true, and `check` resolves it.
4. **It leaves things out.** Logging, config loading, retries and helpers that every repo has stay out unless this repo does something surprising with them.

## Which figure answers which question

| Reader question | Kind | Shape |
|---|---|---|
| What happens, step by step, when X? | `flow` | Lanes are the actors that take part; steps are numbered calls, checks and replies with short labels. The numbered key says why each step matters. |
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

For pipelines: anything where one thing (a request, a record, a ticket, a job) passes through stages that change it, stop it or let it through. The idea is to follow a real item, not to describe the stages.

1. Follow something real that the repo already has: a committed example, a golden test, a fixture, a recorded run. If two items behave differently at some stage, showing both often says more than either alone.
2. Decide the stops from what happens to the item, not from the component list. A stop belongs in the figure when the item changes there, or could be stopped there.
3. At each stop, show the evidence rather than describing it: the rule as it is written and what it does to this item's values. Cut excerpts to the lines that make the point.
4. One point per view. When a stop has a second thing to say (something you found, a second run), give it its own view instead of adding text to the first.
5. When you claim a guard stops or misses something, run it on that input if you safely can, and say what was run and when.
6. Choose the form for this repo. A flow with a phase per stage is usually enough. Frames (`kind: journey`) suit a long path where each stop needs its own excerpt. Do not reuse the shape of an earlier figure, or of a reference someone showed you, because it worked there.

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

The reader should feel a person who knows the system made this. Not simplified for a beginner, and not a report.

- Say what happened, to what, in plain words. Prefer the system's own values and names over abstractions.
- Let the evidence carry the point. If an excerpt or a mark already shows it, don't also say it.
- Less is more. A box needs a name; it rarely also needs a subtitle, a note and a status. Text that explains belongs in the numbered key, not on the drawing.
- One topic per figure, and clear sections inside it (phases, columns). If a figure answers two questions, make two figures.
- One sentence per thing. Two short sentences beat one long one.
- Arrows belong inside excerpts. In prose, use words.
- Titles name the subject. The `question` stays in the spec to keep the figure honest and is not printed. Print a `lede` only when it is a fact the reader needs first.
- References someone shows you are for taste. Work out why they work and apply that. Never copy their layout, phrasing or examples into a figure or into this skill.
- `check` runs a voice lint on prose fields: arrows, semicolons, em dashes and filler words. Fix every hit, then read the figure once as a stranger would.

## Content rules

- Labels of lanes, nodes and columns: one to three words, the source's own names.
- Step and edge labels: a verb, a call or an identifier (`POST /reset`, `creds/logs-reader-dev`, `approve`). Identifiers render in mono automatically.
- The figure carries names, numbers and short labels. Notes go to the numbered key under it (`notes: key`, the default), like the numbered list beside a figure in a document. Write a note only where the key would be wrong without it.
- Notes: one sentence, under 18 words, saying why the step matters. "Leases a five-minute Postgres user for exactly one role" beats "Calls Vault".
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
