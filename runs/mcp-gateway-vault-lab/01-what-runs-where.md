### What runs where, and which paths reach the data

Columns are Docker networks. The agent's network has no route to the MCP server or Postgres, so every tool call must cross the gateway, and only the MCP server's AppRole can lease a database user.

![What runs where, and which paths reach the data](01-what-runs-where.svg)

<details><summary>Mermaid version</summary>

```mermaid
flowchart LR
    subgraph agentnet["agent-net and host"]
    direction TB
        agent["Agent<br/><small>smolagents + Ollama</small>"]
        tests["Tests<br/><small>pytest via 127.0.0.1</small>"]
    end
    subgraph both["agent-net + backend-net"]
    direction TB
        gateway["agentgateway<br/><small>JWT check + rules</small>"]
        vault["Vault<br/><small>identity + DB secrets</small>"]
    end
    subgraph backend["backend-net only"]
    direction TB
        mcp["MCP server<br/><small>FastMCP, 2 tools</small>"]
        postgres["Postgres<br/><small>dev and prod schemas</small>"]
    end
    agent -->|AppRole → JWT| vault
    agent -->|tools/call + JWT| gateway
    tests -->|:13000| gateway
    gateway -->|+ x-api-key| mcp
    mcp -->|database/creds| vault
    mcp -.->|leased user| postgres
    vault -.->|creates users| postgres
```

</details>

- **Agent** `smolagents + Ollama` ([`agent/core.py#run_agent`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/agent/core.py#L53))
- **Tests** `pytest via 127.0.0.1` ([`lab/client.py#session`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/lab/client.py#L31))
- **agentgateway** `JWT check + rules` ([`gateway/config.yaml:26#mcp`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/gateway/config.yaml#L26))
- **Vault** `identity + DB secrets` ([`terraform/vault/main.tf`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/terraform/vault/main.tf))
- **MCP server** `FastMCP, 2 tools` ([`mcp-server/server.py#mcp`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/mcp-server/server.py#L49))
- **Postgres** `dev and prod schemas` ([`seed/init/01-schema.sql`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/seed/init/01-schema.sql))
1. **Agent → Vault** `AppRole → JWT` ([`lab/identity.py#agent_jwt`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/lab/identity.py#L48))
2. **Agent → agentgateway** `tools/call + JWT` ([`agent/core.py:67#MCPClient`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/agent/core.py#L67))
- **Tests → agentgateway** `:13000` ([`lab/client.py#GATEWAY_URL`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/lab/client.py#L20))
3. **agentgateway → MCP server** `+ x-api-key` ([`gateway/config.yaml#backendAuth`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/gateway/config.yaml#L63))
4. **MCP server → Vault** `database/creds` ([`mcp-server/server.py#_lease`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/mcp-server/server.py#L71))
5. **MCP server → Postgres** `leased user` ([`mcp-server/server.py:112#psycopg`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/mcp-server/server.py#L112))
- **Vault → Postgres** `creates users` ([`terraform/vault/main.tf#vault_database_secret_backend_connection`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/terraform/vault/main.tf#L45))

<sub>mcp-gateway-vault-lab @ 4359275</sub>
