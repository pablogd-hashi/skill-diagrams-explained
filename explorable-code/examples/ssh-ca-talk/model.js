// What the target host decides about one login. A model of three sshd checks, in the order used here:
// is the certificate signed by a CA named in TrustedUserCAKeys, is it inside its validity window, and is the
// login name one of its principals. Each refusal on its own was observed on a real sshd (observed.txt).
// Which message wins when two checks fail at once is an assumption of this model.
const HostModel = (function () {
  const BACKDATE_S = 30;                       // observed: Vault sets "valid from" 30 seconds before signing
  function decide({ trustsVaultCA, ttlMin, minutesAfterSigning, loginUser, principals }) {
    if (!trustsVaultCA) return { ok: false, check: "ca", log: "Failed publickey for " + loginUser };
    if (minutesAfterSigning >= ttlMin) return { ok: false, check: "time", log: "Certificate invalid: expired" };
    if (!principals.includes(loginUser)) return { ok: false, check: "principal", log: "Certificate invalid: name is not a listed principal" };
    return { ok: true, check: null, log: "Accepted publickey for " + loginUser + ": ED25519-CERT ... CA RSA SHA256:HJu1Yvdm..." };
  }
  return { decide, BACKDATE_S };
})();
if (typeof module !== "undefined") module.exports = HostModel;
