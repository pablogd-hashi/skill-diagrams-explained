# What goes on a page

## The test

1. The page answers one question an engineer would ask, and the title names the subject.
2. Without touching anything, the reader already sees the answer for the default case.
3. Each control changes something the reader could change in real life: an input, a failure, a revision, a setting.
4. Remove the control and the reader learns less. If not, remove the control.
5. Every number, status and log line is recorded, or the page says it is modelled.

## Text budget

The figure carries names, values and short labels. Sentences live in the numbered key, one per step. `check` enforces most of this.

- Title: the subject, then the angle. `retry-client PR: when the retries happen`.
- Labels: one to three words, the source's own names.
- Connector labels: a verb or an identifier (`save`, `role_id + secret_id`).
- Key: one sentence per badge, saying what happened. No second sentence explaining the first.
- One note line at the bottom: what was recorded, with which version, what is modelled, and what is left out.
- No introduction, no summary, no "what you will learn", no captions that restate a label.
- About 170 words on the page before any fold. The five examples use 18 to 30.

## Shapes (assets/kit.css, assets/kit.js)

| Shape | How | Use |
|---|---|---|
| Icon tile | `X.tile(icon, label, {tag, cls, badge, attrs})` | A component, a person, a file. `cls: "on"` is solid black for the active one, `"off"` is dashed red for a stopped one. A tile can be a button. |
| Badge | `X.badge(n)` | A step number. The same number appears in the key. |
| Key | `<ol class="key">` with `li.now`, `li.later`, `li.fail` | The numbered list under the figure. Items are buttons that jump to that step. |
| Connector | `X.conn(label, "r" or "l", cls)` | What crosses between two parts. `idle` is grey for "did not happen in this run", `fail` is red, `dot` is dotted for human or asynchronous steps. |
| Column header | `<div class="head">` | A system or a stage. |
| Container | `<div class="box"><span class="lab">` | A file, a mount, a cluster. `box dash` is a boundary. |
| Outcome | `<span class="out">`, `out no`, `out idle` | The result. Solid black when it happened, red outline when it was refused. |
| Listing | `ol.src`, or grid rows as in `examples/event-router` | Source lines with the current one marked. |
| Button | `button.btn`, groups in `.seg` | Choices. Pressed is solid black. |
| Note | `p.note`, `details.note` | The evidence line, and anything worth keeping behind a fold. |

Icons are the bundled Flight icons. Declare the ones a page needs in `<script id="icons" data-need="vault,server">` and `build` fills them in. Search with `explorable.py icons <word>`.

Colour: black, white, grey. Red means refused or failed, and it never appears alone: a dashed border, a cross or the word goes with it. Dark mode comes from the kit.

## Choosing the figure

| The reader asks | Figure | Example |
|---|---|---|
| What happens to one thing as it moves through the code? | The source lines as the spine, the parts they call beside them, the run stepped line by line | `examples/event-router` |
| What does this change do differently? | Both revisions on one axis, the same input applied to each | `examples/retry-client` |
| Who may do what, and why? | A grid of real answers, one selected and explained in three steps | `examples/vault-policy` |
| How many can fail? What does a partition do? | The peers themselves, clickable | `examples/raft-quorum` |
| Who sends what to whom, and what does the receiver check? | Columns per system, numbered messages, the artefact that travels shown as it really looks | `examples/ssh-ca-talk` |

These are five answers to five questions, not five templates. A new subject may need a shape none of them has.

## Evidence

Say which of these each claim is, in the note line:

- **Recorded**: a script ran the real code or product and the page shows what came back. State the version and the date.
- **Modelled**: the page computes the answer with a small rule set. Name what the model leaves out, and test it against anything recorded.
- **Declared**: the documentation or a speaker says so, and it was not run.
- **Proposed**: it does not exist yet.

A rule telling an agent not to do something is declared. A hook that blocks it is implemented. Only a run that tried and was refused is recorded.

Keep the recording script next to the page so anyone can run it again.

## Every page

- One file. `build` inlines the kit, the icons and the data. No network requests.
- Starts in a state that already shows the answer. Controls go from there.
- `←` `→` step, `R` restarts, `F` goes full screen, through `X.keys`. Every control is a real button or input with a label.
- Works at 380 px wide. A wide figure scrolls sideways inside its own box.
- `aria-live` on the part that changes.

## Review, in a browser

1. Cover the key. Does the figure still say what happened?
2. Read every sentence aloud. Would you say it to a colleague at a whiteboard?
3. Use each control once. Did something you care about change?
4. Is anything on the page there because pages usually have one?
5. Tab through it. Narrow the window to phone width.
6. Does the note line say what was recorded and what was modelled?
