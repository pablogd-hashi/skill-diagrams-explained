# The same policy with the slash before the star left out.
path "secret/data/payments/api*" {
  capabilities = ["read"]
}

path "secret/metadata/payments/api*" {
  capabilities = ["list"]
}
