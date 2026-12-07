// The model must predict every status the real Vault returned. If it does not, the explanation is wrong.
const test = require("node:test");
const assert = require("node:assert");
const fs = require("fs"), path = require("path");
const M = require("./model");
const obs = JSON.parse(fs.readFileSync(path.join(__dirname, "observed.json"), "utf8"));
const FILE = { "payments-api": "payments-api.hcl", "payments-api-loose": "payments-api-loose.hcl", "billing-worker": "billing-worker.hcl" };
const MISSING = "payments/api/missing";

test("model agrees with Vault " + obs.vault_version + " on every recorded request", () => {
  let n = 0;
  for (const [id, targets] of Object.entries(obs.results)) {
    const hcl = fs.readFileSync(path.join(__dirname, "policies", FILE[id]), "utf8");
    for (const [target, ops] of Object.entries(targets)) for (const [op, rec] of Object.entries(ops)) {
      const e = M.evaluate(hcl, op, target, target !== MISSING);
      assert.equal(e.status, rec.status, `${id} ${op} ${target}`);
      assert.equal(`${e.request.method} /v1/${e.request.path}`, rec.request);
      n++;
    }
  }
  assert.equal(n, 60);
});

test("the strict policy does not reach api-admin, the loose one does", () => {
  const strict = fs.readFileSync(path.join(__dirname, "policies/payments-api.hcl"), "utf8");
  const loose = fs.readFileSync(path.join(__dirname, "policies/payments-api-loose.hcl"), "utf8");
  assert.equal(M.evaluate(strict, "read", "payments/api-admin/token", true).status, 403);
  assert.equal(M.evaluate(loose, "read", "payments/api-admin/token", true).status, 200);
  assert.equal(obs.results["payments-api"]["payments/api-admin/token"].read.status, 403);
  assert.equal(obs.results["payments-api-loose"]["payments/api-admin/token"].read.status, 200);
});
