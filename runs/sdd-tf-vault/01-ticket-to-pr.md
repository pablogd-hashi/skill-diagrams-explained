### From ticket to draft PR

The agent writes every artifact and opens a draft PR. A person only merges.

![From ticket to draft PR](01-ticket-to-pr.svg)

<details><summary>Mermaid version</summary>

```mermaid
sequenceDiagram
    autonumber
    participant jira as Jira
    participant agent as Cloud agent
    participant hooks as Hooks
    participant validate as validate-change.sh
    participant github as GitHub
    Note over jira,github: Spec
    jira->>agent: In Progress, agents
    agent-xjira: field missing
    agent->>agent: 01-spec/spec.md
    hooks->>hooks: check-spec
    Note over jira,github: Build
    agent->>agent: 02-plan, 03-terraform
    Note over jira,github: Validate
    agent->>validate: validate-change.sh PE-001
    validate->>validate: 8 checks
    validate-->>agent: 04-validation/report.md
    hooks->>hooks: stop-validate
    Note over jira,github: Ship
    agent->>agent: 05-review
    agent->>github: draft PR
    agent-xgithub: gh pr merge
    agent->>jira: Validation: PASS
```

</details>


**Spec**

1. **Jira → Cloud agent** `In Progress, agents`: The status change starts the run. The agent reads the live ticket. ([`AGENTS.md:56`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/AGENTS.md#L56))
2. **Cloud agent → Jira** `field missing`: A ticket without all five fields gets a comment and the run stops. ([`AGENTS.md:61`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/AGENTS.md#L61))
3. **Cloud agent** `01-spec/spec.md`: Each ticket field becomes a requirement, R1 to R5. ([`.cursor/skills/create-spec/SKILL.md:33`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/.cursor/skills/create-spec/SKILL.md#L33))
4. **Hooks** `check-spec`: After every edit. Refuses a spec without R1 to R5 or the ticket provider. ([`.cursor/hooks/check-spec.sh:42`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/.cursor/hooks/check-spec.sh#L42))

**Build**

5. **Cloud agent** `02-plan, 03-terraform`: The agent ticks the engineer's sign-off on the plan itself. ([`.cursor/skills/implement-change/SKILL.md:23`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/.cursor/skills/implement-change/SKILL.md#L23))

**Validate**

6. **Cloud agent → validate-change.sh** `validate-change.sh PE-001` ([`.cursor/skills/validate-change/SKILL.md`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/.cursor/skills/validate-change/SKILL.md))
7. **validate-change.sh** `8 checks`: Only fmt and validate must pass. A skipped check counts as passed. ([`scripts/validate-change.sh:211`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/scripts/validate-change.sh#L211))
8. **validate-change.sh → Cloud agent** `04-validation/report.md`: PE-001 came back "PASS (plan skipped)" with five of eight checks skipped. ([`requests/PE-001-payments-api/04-validation/report.md:10`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/requests/PE-001-payments-api/04-validation/report.md#L10))
9. **Hooks** `stop-validate`: When the agent stops, sends it back unless the report says PASS. ([`.cursor/hooks/stop-validate.sh:20`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/.cursor/hooks/stop-validate.sh#L20))

**Ship**

10. **Cloud agent** `05-review`: A read-only reviewer, then Bugbot. A Critical finding means no PR. ([`.cursor/skills/bugbot-review/SKILL.md:39`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/.cursor/skills/bugbot-review/SKILL.md#L39))
11. **Cloud agent → GitHub** `draft PR` ([`requests/PE-001-payments-api/06-pr/metadata.json:4`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/requests/PE-001-payments-api/06-pr/metadata.json#L4))
12. **Cloud agent → GitHub** `gh pr merge`: Refused by deny-dangerous. gh api …/merge is not. ([`.cursor/hooks/deny-dangerous.sh:25`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/.cursor/hooks/deny-dangerous.sh#L25))
13. **Cloud agent → Jira** `Validation: PASS`: Posted after any report, because the check only greps for the word PASS. ([`scripts/ticket-update-on-validation.sh:20`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/scripts/ticket-update-on-validation.sh#L20))

<sub>sdd-tf-vault @ 38eace7</sub>
