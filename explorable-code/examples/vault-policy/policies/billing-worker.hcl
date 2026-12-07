# billing-worker may read its own secrets and list its own folder. Nothing else.
path "secret/data/billing/worker/*" {
  capabilities = ["read"]
}

path "secret/metadata/billing/worker/*" {
  capabilities = ["list"]
}
