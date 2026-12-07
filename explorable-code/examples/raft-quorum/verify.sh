#!/usr/bin/env bash
# Start a real five-voter Vault cluster on localhost (integrated storage, which is Raft), stop voters one at a
# time and try a write after each stop. Writes observed.txt. Everything lives in a temp directory and is removed.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); W=$(mktemp -d); OUT="$HERE/observed.txt"; N=5; BASE=18300
say(){ printf '%s\n' "$*" | tee -a "$OUT"; }
: > "$OUT"
addr(){ echo "http://127.0.0.1:$((BASE + $1 * 10))"; }
for i in $(seq 1 $N); do
  mkdir -p "$W/n$i"
  cat > "$W/n$i.hcl" <<C
storage "raft" { path = "$W/n$i" node_id = "n$i" }
listener "tcp" { address = "127.0.0.1:$((BASE + i * 10))" cluster_address = "127.0.0.1:$((BASE + i * 10 + 1))" tls_disable = true }
api_addr = "$(addr $i)"
cluster_addr = "http://127.0.0.1:$((BASE + i * 10 + 1))"
disable_mlock = true
C
  vault server -config="$W/n$i.hcl" > "$W/n$i.log" 2>&1 & echo $! > "$W/n$i.pid"
done
sleep 3
export VAULT_ADDR=$(addr 1)
INIT=$(vault operator init -key-shares=1 -key-threshold=1 -format=json)
KEY=$(printf '%s' "$INIT" | python3 -c 'import json,sys;print(json.load(sys.stdin)["unseal_keys_b64"][0])')
export VAULT_TOKEN=$(printf '%s' "$INIT" | python3 -c 'import json,sys;print(json.load(sys.stdin)["root_token"])')
vault operator unseal "$KEY" >/dev/null; sleep 4
for i in $(seq 2 $N); do
  VAULT_ADDR=$(addr $i) vault operator raft join "$(addr 1)" >/dev/null 2>&1
  VAULT_ADDR=$(addr $i) vault operator unseal "$KEY" >/dev/null 2>&1
done
sleep 25   # new peers join as non-voters; autopilot promotes them after about ten stable seconds
vault secrets enable -path=kv kv >/dev/null 2>&1
say "observed $(date -u +%Y-%m-%dT%H:%M:%SZ) | $(vault version | cut -d' ' -f1-2) | integrated storage (Raft), $N voters on localhost"
say "$(vault operator raft list-peers -format=json | python3 -c 'import json,sys;s=json.load(sys.stdin)["data"]["config"]["servers"];print("peers:", ", ".join("%s %s%s" % (x["node_id"], "voter" if x["voter"] else "non-voter", " (leader)" if x["leader"] else "") for x in s))')"

try_write(){ # try a write through any voter that is still running
  local label=$1 ok=no who=""
  for i in $(seq 1 $N); do
    [ -f "$W/n$i.pid" ] || continue
    if VAULT_ADDR=$(addr $i) VAULT_CLIENT_TIMEOUT=6s VAULT_MAX_RETRIES=0 vault write kv/probe value="$label" >/dev/null 2>"$W/err"; then ok=yes; who=n$i; break; fi
  done
  local lead; lead=$(for i in $(seq 1 $N); do [ -f "$W/n$i.pid" ] && VAULT_ADDR=$(addr $i) VAULT_CLIENT_TIMEOUT=4s vault status -format=json 2>/dev/null | python3 -c 'import json,sys;d=json.load(sys.stdin);print(d.get("leader_address") or "none", "term", d.get("raft_committed_index","?"))' 2>/dev/null && break; done)
  if [ $ok = yes ]; then say "  write ACCEPTED (via $who)   $label"; else say "  write FAILED               $label   | $(tr '\n' ' ' < "$W/err" | sed 's/  */ /g' | grep -o 'Code: [0-9]*.*' | cut -c1-110)"; fi
}
stop(){ kill "$(cat "$W/n$1.pid")" 2>/dev/null; rm -f "$W/n$1.pid"; sleep ${2:-12}; }
start(){ vault server -config="$W/n$1.hcl" >> "$W/n$1.log" 2>&1 & echo $! > "$W/n$1.pid"; sleep 3; VAULT_ADDR=$(addr $1) vault operator unseal "$KEY" >/dev/null 2>&1; sleep 10; }

say; say "## stop voters one at a time (quorum for 5 voters is 3)"
try_write "5 of 5 running"
stop 5; try_write "4 of 5 running"
stop 1; try_write "3 of 5 running, the first leader (n1) is among the stopped"
stop 4; try_write "2 of 5 running"
say; say "## start one voter again"
start 4; try_write "3 of 5 running again"

for i in $(seq 1 $N); do [ -f "$W/n$i.pid" ] && kill "$(cat "$W/n$i.pid")" 2>/dev/null; done
sleep 1; rm -rf "$W"
