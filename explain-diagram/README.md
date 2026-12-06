# explain-diagram (PoC)

A Claude skill that explains repositories, pull requests, documents and briefs with figures that answer one reader question each, grounded in file:line references.

- Source of truth: a semantic YAML spec (`reference/format.md`), not tied to any drawing tool.
- Outputs: SVG (light and dark), interactive HTML with a linked key, Mermaid and Markdown, and an index page per repo.
- Figure kinds: `flow` (traced scenario and PR delta), `map` (what runs where), `matrix` (who stops, reads or covers what), `journey` (the life of one item through a pipeline, with its real shape at each stage, the exits and the holes).
- Evidence: `scan` (repo, including agent harnesses: hooks, skills, subagents, rules), `pr` (diff with symbols and callers), `outline` (docs). `check` validates refs against the code and lints the layout.

Install: copy this folder to `~/.claude/skills/explain-diagram/` (or a project's `.claude/skills/`). Needs Python 3.9+ with PyYAML. PNG previews use Playwright if installed, else macOS Quick Look.

Try it:

```shell
python3 scripts/explain_diagram.py scan /path/to/repo
/explain-diagram /path/to/repo
```
