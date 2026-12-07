# explain-diagram

A Claude skill that draws static figures of a repository, a pull request, a document or a described system. Each figure answers one question. Each element points to the file and line that makes it true.

It reads the code. It does not run it. For pages you can operate, built from recorded runs, use [explorable-code](../explorable-code/).

## Prerequisites

| Need | For | Check | Install on macOS |
|---|---|---|---|
| Claude Code | Running the skill | `claude --version` | [claude.com/claude-code](https://claude.com/claude-code) |
| Python 3.9 or later | `explain_diagram.py` | `python3 --version` | Ships with Xcode tools, or `brew install python` |
| PyYAML | Reading the figure specs | `python3 -c "import yaml"` | `python3 -m pip install pyyaml` |
| git | Line references, hotspots, PR ranges | `git --version` | `xcode-select --install` |
| gh, signed in | Pull requests by number only | `gh auth status` | `brew install gh` then `gh auth login` |
| Playwright | PNG previews, optional | | macOS Quick Look is used if it is missing |

## Quickstart

1. Get the repository.

   ```bash
   git clone <this repository> ~/Developer/diagram-skills
   ```

2. Link the skill into Claude Code.

   ```bash
   mkdir -p ~/.claude/skills && ln -s ~/Developer/diagram-skills/explain-diagram ~/.claude/skills/explain-diagram
   ```

3. Check the script runs. This builds one bundled example into a scratch folder and prints the four files it wrote.

   ```bash
   python3 ~/.claude/skills/explain-diagram/scripts/explain_diagram.py build ~/.claude/skills/explain-diagram/examples/brief-password-reset.yaml --out /tmp/xd-test
   ```

4. Start Claude Code in any repository and ask for figures.

   ```bash
   cd path/to/some-repo && claude
   ```

   ```
   /explain-diagram .
   ```

5. Open the index it wrote.

   ```bash
   open docs/diagrams/explained/index.html
   ```

## What to ask

A whole repository. You get three to five figures and an index page:

```
/explain-diagram .
```

One question. You get the one figure that answers it:

```
/explain-diagram . "how does auth work?"
```

A pull request. You get a before and after figure and a Markdown file to paste as a PR comment:

```
/explain-diagram https://github.com/owner/repo/pull/123
```

A section of a document:

```
/explain-diagram docs/onboarding.md "How it works"
```

A system you describe in words. The figure is marked as not checked against code:

```
/explain-diagram "password reset with a one-time link that expires after 15 minutes"
```

## What it produces

For each figure, from one YAML spec:

```
<name>.yaml        the spec: lanes or nodes, steps, a file:line for each
<name>.svg         light
<name>-dark.svg    dark
<name>.html        the figure with a numbered list; hover a row to find its element
<name>.md          Mermaid and the numbered list, for GitHub or a PR comment
index.html         repository mode only: the figures in reading order
```

There are four kinds of figure. These examples are in [runs/](../runs/) with their specs.

**Map.** What runs where, and which paths reach the data.

[![Map of the components in a lab repository](../runs/mcp-gateway-vault-lab/01-what-runs-where.png)](../runs/mcp-gateway-vault-lab/01-what-runs-where.yaml)

**Flow.** One scenario, step by step. Here, a single allowed tool call from the agent to Postgres.

[![Flow of one tool call](../runs/mcp-gateway-vault-lab/02-one-tool-call.png)](../runs/mcp-gateway-vault-lab/02-one-tool-call.yaml)

**Matrix.** Which control stops which attempt, and which attempts get through.

[![Matrix of controls against attempts](../runs/mcp-gateway-vault-lab/03-who-stops-what.png)](../runs/mcp-gateway-vault-lab/03-who-stops-what.yaml)

**Pull request.** A flow with the added and removed steps marked.

[![Flow showing what one change does differently](../runs/mcp-gateway-vault-lab/pr-4359275-agent-identity.png)](../runs/mcp-gateway-vault-lab/pr-4359275-agent-identity.yaml)

The fourth kind, **journey**, follows one item through a pipeline and shows its real shape at each stop. There is no bundled example of it yet; the fields are in `reference/format.md`.

## Check a figure yourself

`check` confirms every `file:line` still points at what the figure claims, and lints the layout. Run it from the repository the figure describes.

```bash
python3 ~/.claude/skills/explain-diagram/scripts/explain_diagram.py check docs/diagrams/explained/*.yaml
```

To see the evidence Claude starts from, without Claude:

```bash
python3 ~/.claude/skills/explain-diagram/scripts/explain_diagram.py scan .
```

## Limits

- It finds code with the Python AST and with regular expressions for other languages. Claude still has to read the code.
- References are checked against the working tree, so a figure goes stale when the code moves. Run `check` again.
- Layout is automatic within each kind. You control the order of lanes, columns and rows, not positions.

## Layout

| Path | Contents |
|---|---|
| `SKILL.md` | The workflow Claude follows |
| `reference/figures.md` | Which figure answers which question, content rules, review list |
| `reference/format.md` | The spec format |
| `examples/` | Reviewed specs for each kind |
| `scripts/explain_diagram.py` | `scan`, `pr`, `outline`, `build`, `check`, `index`, `icons` |
