# payments-api may read its own secrets and list its own folder. Nothing else.
path "secret/data/payments/api/*" {
  capabilities = ["read"]
}

path "secret/metadata/payments/api/*" {
  capabilities = ["list"]
}
