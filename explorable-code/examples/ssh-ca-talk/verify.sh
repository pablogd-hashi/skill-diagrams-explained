#!/usr/bin/env bash
# Reproduce the talk's "sign an existing key" flow against a throwaway Vault dev server, then ask a
# real sshd (localhost only, unprivileged, temporary) which certificates it accepts.
#
#   vault server -dev -dev-root-token-id=root -dev-listen-address=127.0.0.1:18200 &
#   ./verify.sh            # writes observed.txt next to this file
#
# Private keys stay in a temp directory that is deleted at the end. Nothing here touches a real Vault or host.
set -u
export VAULT_ADDR=${VAULT_ADDR:-http://127.0.0.1:18200} VAULT_TOKEN=${VAULT_TOKEN:-root}
HERE=$(cd "$(dirname "$0")" && pwd); W=$(mktemp -d); OUT="$HERE/observed.txt"; ME=$(id -un); PORT=22222
say(){ printf '%s\n' "$*" >> "$OUT"; }
mask(){ sed -e "s/$ME/LOCALUSER/g" -e "s#$W#TMP#g"; }
: > "$OUT"
say "observed $(date -u +%Y-%m-%dT%H:%M:%SZ) | $(vault version | cut -d' ' -f1-2) dev server | $(ssh -V 2>&1)"

# --- Vault side, as in the talk's repo (aap-vaultssh-tfactions README, "Vault Setup").
# The README's role command has no key_type; Vault 1.18.3 answers "400 missing key type", so key_type=ca is added here.
vault secrets disable ssh-client-signer >/dev/null 2>&1; vault secrets disable other-ca >/dev/null 2>&1
vault secrets enable -path=ssh-client-signer ssh >/dev/null
vault write -field=public_key ssh-client-signer/config/ca generate_signing_key=true > "$W/ca.pub"
vault write ssh-client-signer/roles/aap-role key_type=ca algorithm_signer=rsa-sha2-256 allow_user_certificates=true \
  allowed_users="*" default_user="rhel" ttl=30m max_ttl=1h >/dev/null
vault policy write aap-ssh-policy - >/dev/null <<'P'
path "ssh-client-signer/sign/aap-role" { capabilities = ["create", "update"] }
P
vault auth disable approle >/dev/null 2>&1; vault auth enable approle >/dev/null
vault write auth/approle/role/aap-role token_policies=aap-ssh-policy token_ttl=1h >/dev/null
ROLE_ID=$(vault read -field=role_id auth/approle/role/aap-role/role-id)
SECRET_ID=$(vault write -f -field=secret_id auth/approle/role/aap-role/secret-id)

# --- AAP side: one existing key pair, AppRole login, ask for a signature ---
ssh-keygen -q -t ed25519 -N "" -C aap-machine-credential -f "$W/aap"
say; say "## 1. AppRole login (role_id + secret_id in, token out)"
LOGIN=$(vault write -format=json auth/approle/login role_id="$ROLE_ID" secret_id="$SECRET_ID")
AAP_TOKEN=$(printf '%s' "$LOGIN" | python3 -c 'import json,sys;print(json.load(sys.stdin)["auth"]["client_token"])')
printf '%s' "$LOGIN" | python3 -c 'import json,sys;a=json.load(sys.stdin)["auth"];print("token_policies:",a["token_policies"],"| lease_duration:",a["lease_duration"],"s | client_token: hvs.(redacted)")' >> "$OUT"

sign(){ # sign <token> <mount> <outfile> key=value...
  local tok=$1 mount=$2 out=$3; shift 3
  VAULT_TOKEN=$tok vault write -field=signed_key "$mount/sign/aap-role" public_key=@"$W/aap.pub" "$@" > "$out" 2> "$W/err"; }

say; say "## 2. POST ssh-client-signer/sign/aap-role with the AAP token: only the public key is sent"
sign "$AAP_TOKEN" ssh-client-signer "$W/aap-cert.pub" && say "200, signed_key returned. ssh-keygen -L:"
ssh-keygen -L -f "$W/aap-cert.pub" | mask >> "$OUT"

say; say "## 3. The same token asks for something its policy does not name"
VAULT_TOKEN=$AAP_TOKEN vault write ssh-client-signer/issue/aap-role key_type=ed25519 >/dev/null 2> "$W/err"; say "issue/aap-role -> $(grep -o 'Code: [0-9]*' "$W/err") $(grep -o 'permission denied' "$W/err" | head -1)"
sign "$AAP_TOKEN" ssh-client-signer "$W/x.pub" ttl=4h; say "sign with ttl=4h (role max_ttl=1h) -> $( [ -s "$W/x.pub" ] && ssh-keygen -L -f "$W/x.pub" | grep Valid | sed 's/^ *//' || cat "$W/err" | tr '\n' ' ')"

# --- Host side: a real sshd that trusts only the Vault CA ---
ssh-keygen -q -t ed25519 -N "" -f "$W/hostkey"
cat > "$W/sshd_config" <<C
Port $PORT
ListenAddress 127.0.0.1
HostKey $W/hostkey
PidFile $W/sshd.pid
TrustedUserCAKeys $W/ca.pub
AuthorizedKeysFile none
PasswordAuthentication no
KbdInteractiveAuthentication no
UsePAM no
StrictModes no
LogLevel VERBOSE
PerSourcePenalties no
C
/usr/sbin/sshd -D -e -f "$W/sshd_config" 2> "$W/sshd.log" & SSHD=$!; sleep 1
try(){ # try <label> <certfile-or-none>
  local label=$1 cert=$2 opt=(); [ "$cert" != none ] && opt=(-o CertificateFile="$cert")
  : > "$W/sshd.mark"; local before; before=$(wc -l < "$W/sshd.log")
  if ssh -p $PORT -i "$W/aap" "${opt[@]}" -o IdentitiesOnly=yes -o IdentityAgent=none -o StrictHostKeyChecking=no \
       -o UserKnownHostsFile=/dev/null -o BatchMode=yes -o PreferredAuthentications=publickey -o LogLevel=ERROR \
       "$ME@127.0.0.1" true 2>/dev/null; then r=ACCEPTED; else r=REFUSED; fi
  sleep 0.3
  local why; why=$(tail -n +$((before+1)) "$W/sshd.log" | grep -iE "Accepted|cert|principal|expired|Failed|refused" | head -3 | mask | sed 's/^/      sshd: /')
  say "  $r  $label"; [ -n "$why" ] && say "$why"; }

say; say "## 4. sshd on 127.0.0.1:$PORT with TrustedUserCAKeys = the Vault CA public key, logging in as LOCALUSER"
sign "$AAP_TOKEN" ssh-client-signer "$W/ok.pub" valid_principals="$ME" ttl=5m;       try "certificate for principal LOCALUSER, ttl 5m" "$W/ok.pub"
try "certificate for principal rhel (the role default), logging in as LOCALUSER" "$W/aap-cert.pub"
sign "$AAP_TOKEN" ssh-client-signer "$W/short.pub" valid_principals="$ME" ttl=3s;    sleep 5; try "certificate for LOCALUSER with ttl 3s, used 5s later" "$W/short.pub"
vault secrets enable -path=other-ca ssh >/dev/null; vault write other-ca/config/ca generate_signing_key=true >/dev/null
vault write other-ca/roles/aap-role key_type=ca allow_user_certificates=true allowed_users="*" default_user="$ME" ttl=5m >/dev/null
sign root other-ca "$W/other.pub";                                                   try "certificate for LOCALUSER signed by a different CA" "$W/other.pub"
try "the same private key with no certificate at all" none
say "  (expired case) ssh-keygen -L: $(ssh-keygen -L -f "$W/short.pub" | grep Valid | sed 's/^ *//')"

kill $SSHD 2>/dev/null; wait $SSHD 2>/dev/null
vault secrets disable other-ca >/dev/null; rm -rf "$W"
cat "$OUT"
