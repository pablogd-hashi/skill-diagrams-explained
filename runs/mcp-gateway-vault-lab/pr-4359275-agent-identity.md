### Change 4359275: agents prove who they are with a Vault-signed token

Before, every agent shared one static key, so the gateway could not tell agents apart and any caller could restart. After, each agent trades its own AppRole for a five-minute JWT, the gateway verifies it with Vault's public keys, and restart_service needs role=operator. Vault now sits on agent-net for this.

```mermaid
sequenceDiagram
    autonumber
    participant agent as Agent
    participant vault as Vault
    participant gateway as agentgateway
    participant mcp as MCP server
    Note over agent,mcp: Identity
    agent->>vault: + AppRole login
    vault-->>agent: + JWT, 5 min
    gateway-)vault: + JWKS
    Note over agent,mcp: Tool call
    agent->>gateway: ~ Bearer JWT
    gateway->>gateway: ~ jwtAuth
    gateway->>gateway: ~ mcpAuthorization
    gateway->>mcp: + x-api-key
```

<sub>Full figure: `pr-4359275-agent-identity.svg` / `pr-4359275-agent-identity.html`</sub>


**Identity**

1. 🟢 **Agent → Vault** `AppRole login`: Each agent has its own AppRole, mounted from .lab/agents/&lt;name&gt;. ([`lab/identity.py:33#vault_login`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/lab/identity.py#L33))
2. 🟢 **Vault → Agent** `JWT, 5 min`: Names the agent and its role. Audience is mcp-gateway. ([`terraform/vault/main.tf:149#mcp_gateway`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/terraform/vault/main.tf#L149))
3. 🟢 **agentgateway → Vault** `JWKS`: Public keys, read when the gateway starts. The gateway holds no secret. ([`gateway/config.yaml:35#jwks`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/gateway/config.yaml#L35))

**Tool call**

4. 🟠 **Agent → agentgateway** `Bearer JWT`: The bearer token is now per agent and expires in five minutes. (was `Bearer AGENT_KEY`) ([`agent/core.py:62#agent_jwt`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/agent/core.py#L62))
5. 🟠 **agentgateway** `jwtAuth`: Checks signature, issuer, audience and expiry instead of a static key. (was `apiKey`) ([`gateway/config.yaml:31#jwtAuth`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/gateway/config.yaml#L31))
6. 🟠 **agentgateway** `mcpAuthorization`: restart_service now requires role=operator from the token. (was `any caller may restart`) ([`gateway/config.yaml:47#operator`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/gateway/config.yaml#L47))
7. **agentgateway → MCP server** `+ x-api-key`: Unchanged. The MCP server still trusts only the gateway's upstream key. ([`gateway/config.yaml:63#backendAuth`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/gateway/config.yaml#L63))

<sub>mcp-gateway-vault-lab @ 4359275 · PR ddf4266..4359275</sub>
