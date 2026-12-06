### How a Vault onboarding request becomes a merged change

Five agents hand the request along, but two scripts hold the line: the gate (no skips, run from main) and apply, which only a person at a terminal can run.

![How a Vault onboarding request becomes a merged change](how-it-works.svg)

<details><summary>Mermaid version</summary>

```mermaid
sequenceDiagram
    autonumber
    participant you as You
    participant intake as Intake
    participant spec as Spec-writer
    participant builder as Builder
    participant gate as Gate
    participant reviewer as Reviewer
    participant approver as Approver
    participant merge as Merge
    you->>intake: issue + onboard
    intake->>intake: read issue
    intake-xyou: reject + reason
    intake->>spec: accepted issue
    spec->>builder: spec.md
    builder->>gate: draft PR
    gate-xbuilder: report
    gate->>reviewer: passing PR
    reviewer->>approver: review
    approver->>merge: approve
    you->>you: bin/apply <issue>
```

</details>

1. **You → Intake** `issue + onboard`: Filed with the onboarding form, which adds the label. ([`README.md:13`](https://github.com/pablogd-hashi/vault-onboarding-line/blob/f6f149d837f4eecf3661a1cfcb422ffc4a074347/README.md#L13))
2. **Intake** `read issue`: A missing value gets a question on the issue, and the job waits. ([`README.md:14`](https://github.com/pablogd-hashi/vault-onboarding-line/blob/f6f149d837f4eecf3661a1cfcb422ffc4a074347/README.md#L14))
2. **Intake → You** `reject + reason`: Asks for something it shouldn't, such as another team's paths. ([`README.md:14`](https://github.com/pablogd-hashi/vault-onboarding-line/blob/f6f149d837f4eecf3661a1cfcb422ffc4a074347/README.md#L14))
3. **Intake → Spec-writer** `accepted issue`: The spec-writer turns it into requirements R1 to R5. ([`README.md:15`](https://github.com/pablogd-hashi/vault-onboarding-line/blob/f6f149d837f4eecf3661a1cfcb422ffc4a074347/README.md#L15))
4. **Spec-writer → Builder** `spec.md`: Plan and Terraform from the spec, then a draft PR. Never reads the issue. ([`README.md:16`](https://github.com/pablogd-hashi/vault-onboarding-line/blob/f6f149d837f4eecf3661a1cfcb422ffc4a074347/README.md#L16))
5. **Builder → Gate** `draft PR`: A script, not an agent. A check that cannot run fails. ([`README.md:17`](https://github.com/pablogd-hashi/vault-onboarding-line/blob/f6f149d837f4eecf3661a1cfcb422ffc4a074347/README.md#L17))
5. **Gate → Builder** `report`: On failure the builder retries. Three rounds, then a person. ([`README.md:23`](https://github.com/pablogd-hashi/vault-onboarding-line/blob/f6f149d837f4eecf3661a1cfcb422ffc4a074347/README.md#L23))
6. **Gate → Reviewer** `passing PR`: Checks the PR against issue and spec, on a different model. ([`README.md:18`](https://github.com/pablogd-hashi/vault-onboarding-line/blob/f6f149d837f4eecf3661a1cfcb422ffc4a074347/README.md#L18))
7. **Reviewer → Approver** `review`: Merge, or hand the pull request to a person. ([`README.md:19`](https://github.com/pablogd-hashi/vault-onboarding-line/blob/f6f149d837f4eecf3661a1cfcb422ffc4a074347/README.md#L19))
8. **Approver → Merge** `approve`: Runs the gate once more from main, then merges. ([`README.md:20`](https://github.com/pablogd-hashi/vault-onboarding-line/blob/f6f149d837f4eecf3661a1cfcb422ffc4a074347/README.md#L20))
9. **You** `bin/apply <issue>`: Shows the plan and waits for yes. Agents cannot run it. ([`README.md:21`](https://github.com/pablogd-hashi/vault-onboarding-line/blob/f6f149d837f4eecf3661a1cfcb422ffc4a074347/README.md#L21))

<sub>vault-onboarding-line · README.md "How it works", steps 1-9</sub>
