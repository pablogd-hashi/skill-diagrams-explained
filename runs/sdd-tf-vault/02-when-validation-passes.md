### When does validation say PASS?

The one setup where every check runs is the one that fails, because the Rego policies don't load.

![When does validation say PASS?](02-when-validation-passes.svg)

| | Vault up | Vault down | PE-001 | Vault down |
|---|---|---|---|---|
| **terraform fmt** | passed | passed | passed | passed |
| **terraform validate** | passed | passed | passed | passed |
| **terraform test** | result lost | result lost | result lost | result lost |
| **Terratest** | passed | skipped | skipped | skipped |
| **conftest** | failed (can't load policies) | skipped | skipped | skipped |
| **trivy** | passed | passed | passed | skipped |
| **tflint** | passed | passed | skipped | skipped |
| **terraform plan** | passed | skipped | skipped | skipped |
| **Verdict** | FAIL | PASS (plan skipped) | PASS (plan skipped) | PASS (plan skipped) |

- **terraform fmt**  ([`scripts/validate-change.sh:46`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/scripts/validate-change.sh#L46))
- **terraform validate**  ([`scripts/validate-change.sh:63`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/scripts/validate-change.sh#L63))
- **terraform test** : runs in a subshell ([`scripts/validate-change.sh:84`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/scripts/validate-change.sh#L84))
- **Terratest**  ([`scripts/validate-change.sh:103`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/scripts/validate-change.sh#L103))
- **conftest**  ([`scripts/validate-change.sh:136`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/scripts/validate-change.sh#L136))
- **trivy**  ([`scripts/validate-change.sh:155`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/scripts/validate-change.sh#L155))
- **tflint**  ([`scripts/validate-change.sh:167`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/scripts/validate-change.sh#L167))
- **terraform plan**  ([`scripts/validate-change.sh:181`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/scripts/validate-change.sh#L181))
- **Verdict**  ([`scripts/validate-change.sh:211#passes_core`](https://github.com/pablogd-hashi/sdd-tf-vault/blob/38eace7/scripts/validate-change.sh#L211))

<sub>sdd-tf-vault @ 38eace7</sub>
