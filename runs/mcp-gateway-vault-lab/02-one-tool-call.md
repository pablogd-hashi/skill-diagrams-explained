### One allowed tool call: read_logs(env=dev)

Three checks run at the gateway before the MCP server sees anything, and the MCP server holds no database password: every call leases its own five-minute Postgres user from Vault.

![One allowed tool call: read_logs(env=dev)](02-one-tool-call.svg)

<details><summary>Mermaid version</summary>

```mermaid
sequenceDiagram
    autonumber
    participant agent as Agent
    participant vault as Vault
    participant gateway as agentgateway
    box backend-net
    participant mcp as MCP server
    participant postgres as Postgres
    end
    Note over agent,postgres: Identity
    agent->>vault: AppRole login
    vault-->>agent: JWT, 5 min
    Note over agent,postgres: Gateway decides
    agent->>gateway: tools/call read_logs
    gateway->>gateway: jwtAuth
    gateway->>gateway: mcpGuardrails
    gateway->>gateway: mcpAuthorization
    gateway->>mcp: + x-api-key
    Note over agent,postgres: Tool runs
    mcp->>mcp: check key
    mcp->>vault: creds/logs-reader-dev
    mcp->>postgres: SELECT … dev.logs
    mcp-->>gateway: 20 log lines
    gateway-->>agent: result
```

</details>


**Identity**

1. **Agent → Vault** `AppRole login`: The agent's only secret is its own AppRole. ([`lab/identity.py:33#vault_login`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/lab/identity.py#L33))
2. **Vault → Agent** `JWT, 5 min`: Signed identity token naming the agent and its role, audience mcp-gateway. ([`terraform/vault/main.tf:149#mcp_gateway`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/terraform/vault/main.tf#L149))

**Gateway decides**

3. **Agent → agentgateway** `tools/call read_logs`: JWT as bearer token, plus the trace context. ([`agent/core.py:64#headers`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/agent/core.py#L64))
4. **agentgateway** `jwtAuth`: Signature against Vault's public keys, issuer, audience, expiry. ([`gateway/config.yaml:31#jwtAuth`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/gateway/config.yaml#L31))
5. **agentgateway** `mcpGuardrails`: Rejects restart_service with env=prod. read_logs passes. ([`gateway/config.yaml:51#mcpGuardrails`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/gateway/config.yaml#L51))
6. **agentgateway** `mcpAuthorization`: read_logs is allowed for every verified agent. ([`gateway/config.yaml:44#mcpAuthorization`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/gateway/config.yaml#L44))
7. **agentgateway → MCP server** `+ x-api-key`: The gateway adds the upstream key. The agent never holds it. ([`gateway/config.yaml:63#backendAuth`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/gateway/config.yaml#L63))

**Tool runs**

8. **MCP server** `check key`: Without the upstream key the server answers 401 before MCP runs. ([`mcp-server/server.py:157#RequireUpstreamKey`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/mcp-server/server.py#L157))
9. **MCP server → Vault** `creds/logs-reader-dev`: Leases a five-minute Postgres user for exactly one role. ([`mcp-server/server.py:71#_lease`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/mcp-server/server.py#L71))
10. **MCP server → Postgres** `SELECT … dev.logs`: Connects as the leased user. Its grants cover one table. ([`mcp-server/server.py:129#SELECT`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/mcp-server/server.py#L129))
11. **MCP server → agentgateway** `20 log lines`: The gateway logs caller, tool, arguments and trace ID. ([`gateway/config.yaml:19#accessLog`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/gateway/config.yaml#L19))
12. **agentgateway → Agent** `result`: One agent run is one trace across all services. ([`agent/core.py:77#agent.run`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/agent/core.py#L77))

<sub>mcp-gateway-vault-lab @ 4359275 · architecture.md "Request flow for one tool call"</sub>
