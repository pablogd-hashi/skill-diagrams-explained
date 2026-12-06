### Which layer stops which call

No single layer stops everything. The gateway stops bad tokens, tools and arguments. Vault stops what a broad gateway rule lets through. The network stops a caller that skips the gateway.

![Which layer stops which call](03-who-stops-what.svg)

| | Docker networks | jwtAuth | mcpGuardrails | mcpAuthorization | Upstream key | Vault policy |
|---|---|---|---|---|---|---|
| **Dev log read** | lets it through | lets it through | lets it through | lets it through | lets it through | lets it through |
| **Prod restart** | lets it through | lets it through | stops the call (denied) |  |  |  |
| **Poisoned log asks for prod restart** | lets it through | lets it through | stops the call (denied) |  |  |  |
| **Prod log read** | lets it through | lets it through | lets it through | lets it through | lets it through | stops the call (403) |
| **Reader calls restart** | lets it through | lets it through | lets it through | stops the call (denied) |  |  |
| **Forged or misaddressed token** | lets it through | stops the call (401) |  |  |  |  |
| **Agent token asks for data** | lets it through |  |  |  |  | stops the call (403) |
| **Agent skips the gateway** | stops the call (no route) |  |  |  |  |  |
| **Backend call without key** |  |  |  |  | stops the call (401) |  |
| **Gateway is down** | stops the call (no route) |  |  |  |  |  |

- **Dev log read** : test 1, allowed by every layer ([`tests/test_1_allowed.py:7#test_dev_read_is_allowed`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/tests/test_1_allowed.py#L7))
- **Prod restart** : test 2 ([`tests/test_2_prod_restart.py:7#test_prod_restart_is_denied_by_the_gateway`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/tests/test_2_prod_restart.py#L7))
- **Poisoned log asks for prod restart** : test 4 ([`tests/test_4_poisoned_log.py:25`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/tests/test_4_poisoned_log.py#L25))
- **Prod log read** : test 3, the gateway rule is too broad ([`tests/test_3_vault_denial.py:7`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/tests/test_3_vault_denial.py#L7))
- **Reader calls restart** : test 7, role=reader ([`tests/test_7_identity.py:78#test_same_call_different_identity`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/tests/test_7_identity.py#L78))
- **Forged or misaddressed token** : test 7 ([`tests/test_7_identity.py:59#test_gateway_refuses_missing_altered_and_misaddressed_tokens`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/tests/test_7_identity.py#L59))
- **Agent token asks for data** : test 7, straight to Vault ([`tests/test_7_identity.py:131#test_an_identity_is_not_access_to_data`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/tests/test_7_identity.py#L131))
- **Agent skips the gateway** : test 5a, from agent-net ([`tests/test_5_bypass.py:53`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/tests/test_5_bypass.py#L53))
- **Backend call without key** : test 5b, from backend-net ([`tests/test_5_bypass.py:63`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/tests/test_5_bypass.py#L63))
- **Gateway is down** : test 6, fails closed ([`tests/test_6_gateway_down.py:37`](https://github.com/pablogd-hashi/mcp-vault-agentgw/blob/4359275/tests/test_6_gateway_down.py#L37))

<sub>mcp-gateway-vault-lab @ 4359275</sub>
