# explain-diagram

A Claude skill that explains a repo, a PR, a document section or a brief with figures, each grounded in `file:line` references. One YAML spec per figure builds SVG (light and dark), an interactive HTML page, Mermaid and Markdown.

Everything below is already built. Nothing needs to be run to look at it.

- **Browse it:** open [gallery.html](gallery.html) in a browser. Every run has its index page, every figure has an HTML page (the journey steps with ← →), and every element links to its line of code.
- **Or scroll this page.** The PNGs are the same figures.

| Folder | What it is |
|---|---|
| [explain-diagram/](explain-diagram/) | The skill: `SKILL.md`, `reference/` (how to choose and write figures, the spec format), `scripts/` (the CLI), `examples/` |
| [runs/sdd-tf-vault/](runs/sdd-tf-vault/) | Repo mode on sdd-tf-vault, written in the new voice (after the PR-Triage deck feedback) |
| [runs/mcp-gateway-vault-lab/](runs/mcp-gateway-vault-lab/) | Repo mode and PR mode on mcp-gateway-vault-lab (first pass, before the voice rules) |
| [runs/vault-onboarding-line/](runs/vault-onboarding-line/) | Doc mode: one README section |
| [runs/brief/](runs/brief/) | Brief mode: no code, marked "not verified" |

## sdd-tf-vault

### The life of a ticket

One frame per stop, like the "life of an event" in the PR-Triage deck. Ticket A is missing a field and stops at frame 2. Ticket B, PE-001, goes all the way and comes back saying PASS.

![frame 1](runs/sdd-tf-vault/01-life-of-a-ticket-01.png)

![frame 2](runs/sdd-tf-vault/01-life-of-a-ticket-02.png)

![frame 3](runs/sdd-tf-vault/01-life-of-a-ticket-03.png)

![frame 4](runs/sdd-tf-vault/01-life-of-a-ticket-04.png)

![frame 5](runs/sdd-tf-vault/01-life-of-a-ticket-05.png)

![frame 6](runs/sdd-tf-vault/01-life-of-a-ticket-06.png)

![frame 7](runs/sdd-tf-vault/01-life-of-a-ticket-07.png)

![frame 8](runs/sdd-tf-vault/01-life-of-a-ticket-08.png)

![frame 9](runs/sdd-tf-vault/01-life-of-a-ticket-09.png)

![frame 10](runs/sdd-tf-vault/01-life-of-a-ticket-10.png)

![frame 11](runs/sdd-tf-vault/01-life-of-a-ticket-11.png)

![frame 12](runs/sdd-tf-vault/01-life-of-a-ticket-12.png)

![frame 13](runs/sdd-tf-vault/01-life-of-a-ticket-13.png)

![frame 14](runs/sdd-tf-vault/01-life-of-a-ticket-14.png)

![frame 15](runs/sdd-tf-vault/01-life-of-a-ticket-15.png)

### When does validation say PASS?

![When does validation say PASS?](runs/sdd-tf-vault/02-when-validation-passes.png)

### What stops the agent

![What stops the agent](runs/sdd-tf-vault/03-what-stops-the-agent.png)

### What these figures found

Each was checked by running the code on 6 Dec 2026, not only by reading it:

- conftest can't load the repo's policies (`vault_module.rego` has no `package` line, and both files use pre-v1 Rego). Wherever conftest really runs, validation fails.
- The module's `terraform test` runs in a `( … )` subshell, so its result never reaches the verdict.
- `ticket-update-on-validation.sh` greps the report for the word PASS, which every report contains, including a failed one.
- `deny-dangerous.sh` allows `gh api -X PUT …/pulls/1/merge` and `terraform -chdir=… apply`.
- The eval for the missing-namespace case only reads the fixture. It never runs the agent.

## mcp-gateway-vault-lab (first pass)

![What runs where](runs/mcp-gateway-vault-lab/01-what-runs-where.png)

![One allowed tool call](runs/mcp-gateway-vault-lab/02-one-tool-call.png)

![Which layer stops which call](runs/mcp-gateway-vault-lab/03-who-stops-what.png)

PR mode, change 4359275:

![PR 4359275](runs/mcp-gateway-vault-lab/pr-4359275-agent-identity.png)

## Doc mode and brief mode

![How a Vault onboarding request becomes a merged change](runs/vault-onboarding-line/how-it-works.png)

![Password reset with a one-time link](runs/brief/password-reset.png)

## Running it yourself (optional)

Python 3.9+ with PyYAML. From a run folder:

```shell
python3 ../../explain-diagram/scripts/explain_diagram.py build *.yaml --png
python3 ../../explain-diagram/scripts/explain_diagram.py check *.yaml
```

In Claude Code, with the skill installed: `/explain-diagram /path/to/repo`.
