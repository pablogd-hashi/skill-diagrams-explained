### The life of a ticket

The ticket comes back saying PASS. For PE-001 that means fmt and validate ran, and nothing else.

![1. Ticket](01-life-of-a-ticket-01.svg)

Two onboarding tickets move to "In Progress, agents". A has no namespace. B, PE-001, has all five fields.

![2. Fields?](01-life-of-a-ticket-02.svg)

A stops here, with a comment on its ticket. The eval for this case only reads the fixture. It never runs the agent.

![3. Spec](01-life-of-a-ticket-03.svg)

Each field becomes a requirement, R1 to R5. A hook rereads the spec after every edit and refuses one that is missing any of them.

![4. Plan](01-life-of-a-ticket-04.svg)

The plan copies the five values into module inputs. Then the agent ticks the engineer's sign-off itself.

![5. Terraform](01-life-of-a-ticket-05.svg)

One call to the shared module, with the same five values.

![6. Must pass](01-life-of-a-ticket-06.svg)

Two checks must pass, fmt and validate. B passes both.

![7. Checks](01-life-of-a-ticket-07.svg)

Six more checks. Five were skipped, because Vault was down or the tool wasn't installed. A skip never blocks.

![8. checks](01-life-of-a-ticket-08.svg)

When conftest is installed and Vault is up, it can't load the policies. So the policy check fails every time it runs.

![9. checks](01-life-of-a-ticket-09.svg)

The module's own tests run in a subshell. What they set is gone when it closes, so a failing test still reads SKIP.

![10. Verdict](01-life-of-a-ticket-10.svg)

Nothing that ran failed, so B gets PASS. The plan was skipped, and the verdict says so in brackets.

![11. Stop?](01-life-of-a-ticket-11.svg)

When the agent tries to stop, a hook reads the Status row. It starts with PASS, so the agent is free to go on.

![12. Review](01-life-of-a-ticket-12.svg)

A read-only reviewer and Bugbot look at the change. They find nothing, so a PR may be opened.

![13. Draft PR](01-life-of-a-ticket-13.svg)

The agent opens a draft PR and leaves the merge to a person. The hook blocks the usual ways to merge, but not gh api.

![14. Comment](01-life-of-a-ticket-14.svg)

The comment is meant to wait for a PASS. It greps for the word, and every report has it, so a failed run gets posted too.

![15. comment](01-life-of-a-ticket-15.svg)

The ticket says PASS. For PE-001, that means the Terraform is formatted and valid. Nothing checked the policies.

<sub>sdd-tf-vault @ 38eace7</sub>
