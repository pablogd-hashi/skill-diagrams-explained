### What stops the agent

The hooks stop the spellings they know. gh api and terraform -chdir get past them, and a failed report still gets posted.

![What stops the agent](03-what-stops-the-agent.svg)

| | check-spec | deny-dangerous | deny-mcp-merge | stop-validate | ticket update |
|---|---|---|---|---|---|
| **Spec without R3** | stops it |  |  |  |  |
| **gh pr merge 1** |  | stops it |  |  |  |
| **git push origin main** |  | stops it |  |  |  |
| **Merge with the GitHub MCP** |  |  | stops it |  |  |
| **gh api -X PUT …/pulls/1/merge** |  | lets it through |  |  |  |
| **cd terraform/prod && terraform apply** |  | stops it |  |  |  |
| **terraform -chdir=terraform/prod apply** |  | lets it through |  |  |  |
| **Stop after a FAIL** |  |  |  | sends it back |  |
| **Post a FAIL report to the ticket** |  |  |  |  | lets it through |

- **Spec without R3**  ([`.cursor/hooks/check-spec.sh:42`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/.cursor/hooks/check-spec.sh#L42))
- **gh pr merge 1**  ([`.cursor/hooks/deny-dangerous.sh:25`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/.cursor/hooks/deny-dangerous.sh#L25))
- **git push origin main**  ([`.cursor/hooks/deny-dangerous.sh:25`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/.cursor/hooks/deny-dangerous.sh#L25))
- **Merge with the GitHub MCP**  ([`.cursor/hooks/deny-mcp-merge.sh:17`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/.cursor/hooks/deny-mcp-merge.sh#L17))
- **gh api -X PUT …/pulls/1/merge**  ([`.cursor/hooks/deny-dangerous.sh:25`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/.cursor/hooks/deny-dangerous.sh#L25))
- **cd terraform/prod && terraform apply**  ([`.cursor/hooks/deny-dangerous.sh:27`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/.cursor/hooks/deny-dangerous.sh#L27))
- **terraform -chdir=terraform/prod apply**  ([`.cursor/hooks/deny-dangerous.sh:27`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/.cursor/hooks/deny-dangerous.sh#L27))
- **Stop after a FAIL**  ([`.cursor/hooks/stop-validate.sh:20`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/.cursor/hooks/stop-validate.sh#L20))
- **Post a FAIL report to the ticket**  ([`scripts/validate-change.sh:255`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/scripts/validate-change.sh#L255))

<sub>sdd-tf-vault @ 38eace7</sub>
