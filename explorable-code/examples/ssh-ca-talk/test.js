const test = require("node:test");
const assert = require("node:assert");
const fs = require("fs"), path = require("path");
const H = require("./model");
const obs = fs.readFileSync(path.join(__dirname, "observed.txt"), "utf8");
const base = { trustsVaultCA: true, ttlMin: 30, minutesAfterSigning: 2, loginUser: "rhel", principals: ["rhel"] };

test("a fresh certificate for a listed principal on a host that trusts the CA is accepted", () => {
  assert.equal(H.decide(base).ok, true);
  assert.match(obs, /ACCEPTED  certificate for principal LOCALUSER, ttl 5m/);
});
test("after the TTL the host refuses, with the message the real sshd logged", () => {
  const d = H.decide({ ...base, ttlMin: 5, minutesAfterSigning: 5 });
  assert.equal(d.ok, false);
  assert.ok(obs.includes("sshd: " + d.log));
  assert.match(obs, /REFUSED  certificate for LOCALUSER with ttl 3s, used 5s later/);
});
test("a login name that is not a principal is refused, with the message the real sshd logged", () => {
  const d = H.decide({ ...base, loginUser: "root" });
  assert.equal(d.ok, false);
  assert.ok(obs.includes("sshd: " + d.log));
});
test("a host that does not trust the Vault CA refuses a valid certificate", () => {
  assert.equal(H.decide({ ...base, trustsVaultCA: false }).ok, false);
  assert.match(obs, /REFUSED  certificate for LOCALUSER signed by a different CA/);
});
test("the facts the page states about Vault were observed", () => {
  assert.match(obs, /token_policies: \['aap-ssh-policy', 'default'\]/);
  assert.match(obs, /Principals: \n\s+rhel/);
  assert.match(obs, /Key ID: "vault-approle-/);
  assert.match(obs, /issue\/aap-role -> Code: 403 permission denied/);
});
