# Where the approach comes from

Research done on 2026-12-07. "Read" means the text was fetched and read that day. "Used" means the interactive was operated in a browser. Anything else is marked. Findings are what the source says. Implications are our reading.

## Explanations you can operate

| Source | Inspected | What it says |
|---|---|---|
| Bret Victor, *Explorable Explanations* | Read in full, one example used | The reader should be able to change the author's assumptions and see the consequence. "The interactivity itself is not really the point." The piece must still work when read. A sandbox alone is not an explanation. |
| Bret Victor, *Learnable Programming* | Read in full. The demos are videos and were not played | Show the data, not only the code. Make flow visible and steppable. Show state, and leave none hidden. Start concrete, then generalise. |
| Bret Victor, *Media for Thinking the Unthinkable* | Written summaries read, talk video not watched | See the whole behaviour at once. Link representations so a value points to where it came from. |
| Mike Bostock, *Visualizing Algorithms* | Read in full, one animation watched | Design each visual for one question. One run can hide a fault that many runs show. Static key frames often do the job of an animation. |
| Nicky Case, *The Evolution of Trust*, *LOOPY* | Script read, first two screens used | One new variable per step. Ask for a prediction, then show. Free play comes last. |
| Python Tutor | Used on one example | A fixed, small grammar for state. Step forwards and backwards. |
| Seeing Theory | Two chapters read, one control used | Do it once, then many times. Show observed beside expected. |
| The Pudding | Two stories read, one control used | One control per figure. A reader who never touches it still gets the story. |
| Edward Tufte's site | Four notebook pages read. The books were not | Words and small graphics belong together. An unlabelled arrow claims a cause it has not shown. |
| Information is Beautiful | Landing page only | Nothing used. |

Adopted: the page works unread and untouched, behaviour over structure, no hidden state, time the reader controls, one question per figure, a comparison always in view, labels on the thing, guided before free.

Avoided: sandboxes with no question, controls with no labels, animation that only decorates, structure diagrams offered as explanations, single runs offered as proof.

## Tools that already exist

Read from their repositories, docs and live demos. None was installed or run.

| Tool | What it does well | Where it stops |
|---|---|---|
| PR Lens (coldteadotai/pr-lens) | Behavioural, visual PR walkthroughs with a stepped data-flow view and before/after panels. The closest prior work. | Line references are in its schema but were not visible on the demo canvas. The reader replays, and does not change inputs. |
| Warp `pr-walkthrough` skill | A self-contained HTML tour of a PR with diff anchors and a validator | Output not seen, only the skill text |
| DeepWiki | Prose with file and line citations pinned to a commit | Static text and Mermaid |
| CodeTour (microsoft/codetour) | Steps anchored to file and line, can pin to a commit | No visuals |
| CodeBoarding | Architecture maps grounded in static analysis | Structural, and dense on its own example |
| GitDiagram | One diagram of a repository from its file tree | One Mermaid chart, file-level links |
| codeflow, Understand-Anything, Swark, codebase-visualizer | Dependency and knowledge graphs | Interaction is navigation and filtering |

What this skill adds, as far as that survey shows: the reader changes an input or breaks a part and sees a recorded outcome, before and after sit on one axis, and one page can teach the concept behind the code. "An interactive PR walkthrough" is not new. PR Lens does that.

## Learning research

Mostly student studies in short sessions. No study was found that tested these ideas on experienced engineers, so every line here is an extrapolation.

| Finding | Source, and how much was read | What we do |
|---|---|---|
| Guidance that helps novices can get in the way of people who already know the material | Kalyuga 2007 (read) | Skip what the reader knows from their own field. Explain the new system's rules fully. |
| Watching a demonstration taught little. Predicting first did better. | Crouch et al. 2004 (read): 24% correct after watching, 22% with no demo, 30% after predicting | "Ask first" on the Raft page. Use it where intuition is likely wrong. |
| Unguided discovery does worse than instruction. Guided discovery does better. | Alfieri et al. 2011 (read); PhET design papers (read) | Every page has a default state and a question. Few controls. |
| Animation has no clear advantage over good static pictures | Tversky, Morrison and Betrancourt 2002 (read) | Steps the reader takes. No motion for its own sake. |
| Words next to the thing they describe, nothing off-topic, one change marked at a time | Mayer and Moreno 2003 (read) | Labels on tiles and connectors. The current step is marked. |
| A manual a third of the size got people working faster | Carroll et al. 1987 (read): 19 office workers | Little text. |
| Many readers never touch an interactive | Aisch 2017 (read). The widely quoted "85%" was one button on one page | The default view carries the answer. |

Poorly supported, and not used: learning styles (Pashler et al. 2008, abstract), and the claim that interactivity improves understanding by itself (Hohman et al. 2020 say evaluation is thin).

## What this adds up to

A figure in a document shows what a system is. These pages show what it does when something changes, and they show it with something that was run. That is the whole idea. The rest is keeping the page small.
