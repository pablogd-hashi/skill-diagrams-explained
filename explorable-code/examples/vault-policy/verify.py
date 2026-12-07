#!/usr/bin/env python3
"""Ask a real Vault dev server every question the page can ask, and record the answers.

    vault server -dev -dev-root-token-id=root -dev-listen-address=127.0.0.1:18200 &
    python3 verify.py            # writes observed.json

Uses only a throwaway dev server on localhost. Nothing here should point at a real Vault.
"""
import json, os, subprocess, sys, urllib.request, urllib.error, datetime

ADDR = os.environ.get("VAULT_ADDR", "http://127.0.0.1:18200")
ROOT = os.environ.get("VAULT_TOKEN", "root")
HERE = os.path.dirname(os.path.abspath(__file__))

SECRETS = {  # KV v2 paths under the default dev mount secret/
    "payments/api/db": {"username": "payments", "password": "example-only"},
    "payments/api/config": {"region": "eu-west-1"},
    "payments/api-admin/token": {"value": "example-only"},
    "billing/worker/db": {"username": "billing", "password": "example-only"},
}
TARGETS = list(SECRETS) + ["payments/api/missing"]          # the last one does not exist
IDENTITIES = {  # name -> policy file
    "payments-api": "payments-api.hcl",
    "payments-api-loose": "payments-api-loose.hcl",
    "billing-worker": "billing-worker.hcl",
}
OPS = ["read", "list", "write", "delete"]


def call(method, path, token, body=None):
    req = urllib.request.Request(f"{ADDR}/v1/{path}", method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"X-Vault-Token": token})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {}


def seed():
    for p, v in SECRETS.items():
        s, _ = call("POST", f"secret/data/{p}", ROOT, {"data": v})
        assert s == 200, (p, s)


def attempt(op, target, token):
    folder = target.rsplit("/", 1)[0]
    if op == "read":
        return ("GET", f"secret/data/{target}") + call("GET", f"secret/data/{target}", token)
    if op == "list":
        return ("LIST", f"secret/metadata/{folder}/") + call("LIST", f"secret/metadata/{folder}/", token)
    if op == "write":
        return ("POST", f"secret/data/{target}") + call("POST", f"secret/data/{target}", token, {"data": {"written-by": "verify.py"}})
    if op == "delete":
        return ("DELETE", f"secret/data/{target}") + call("DELETE", f"secret/data/{target}", token)


def main():
    s, health = call("GET", "sys/health", ROOT)
    version = health.get("version", "?")
    s, mounts = call("GET", "sys/mounts", ROOT)
    kv = mounts["data"]["secret/"]
    out = {
        "observed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "vault_version": version,
        "server": "vault server -dev (in-memory, localhost only)",
        "mount": {"path": "secret/", "type": kv["type"], "options": kv.get("options")},
        "token_note": "each token is created with exactly one policy and no_default_policy=true",
        "results": {},
    }
    for name, fname in IDENTITIES.items():
        hcl = open(os.path.join(HERE, "policies", fname)).read()
        s, _ = call("PUT", f"sys/policies/acl/{name}", ROOT, {"policy": hcl}); assert s in (200, 204), s
        s, tok = call("POST", "auth/token/create", ROOT, {"policies": [name], "no_default_policy": True, "ttl": "10m"})
        token = tok["auth"]["client_token"]
        out["results"][name] = {}
        for t in TARGETS:
            out["results"][name][t] = {}
            for op in OPS:
                seed()  # every question starts from the same secrets
                method, path, status, body = attempt(op, t, token)
                rec = {"request": f"{method} /v1/{path}", "status": status}
                if body.get("errors"):
                    rec["errors"] = body["errors"]
                if op == "list" and status == 200:
                    rec["keys"] = body["data"]["keys"]
                if op == "read" and status == 200:
                    rec["returned_fields"] = sorted(body["data"]["data"].keys())
                out["results"][name][t][op] = rec
    # one more observation: a token Vault does not know
    seed()
    s, body = call("GET", "secret/data/payments/api/db", "hvs.not-a-real-token")
    out["invalid_token"] = {"request": "GET /v1/secret/data/payments/api/db", "status": s, "errors": body.get("errors")}
    json.dump(out, open(os.path.join(HERE, "observed.json"), "w"), indent=1)
    print("vault", version, "| kv options", kv.get("options"))
    for name in out["results"]:
        print(name)
        for t in TARGETS:
            print("  %-26s" % t, "  ".join(f"{op}={out['results'][name][t][op]['status']}" for op in OPS))
    print("invalid token:", out["invalid_token"])


if __name__ == "__main__":
    main()
