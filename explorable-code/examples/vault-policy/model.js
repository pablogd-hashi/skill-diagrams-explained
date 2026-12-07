// A small model of how Vault decides, used only to explain an answer that was observed on a real server.
// It covers: one ACL policy, prefix globs ending in *, the capabilities read/list/create/update/delete, KV v2 paths.
// It does not cover: several policies on one token, explicit deny, + segment wildcards, priority between
// overlapping paths, templated policies, namespaces, Sentinel, or root and sudo paths.
const VaultModel = (function () {
  const NEED = { read: ["read"], list: ["list"], write: ["create", "update"], delete: ["delete"] };

  function parsePolicy(hcl) {
    const out = [], re = /path\s+"([^"]+)"\s*\{\s*capabilities\s*=\s*\[([^\]]*)\]/g;
    let m;
    while ((m = re.exec(hcl))) out.push({ path: m[1], capabilities: m[2].split(",").map((s) => s.trim().replace(/"/g, "")).filter(Boolean) });
    return out;
  }

  function request(op, target) {
    const folder = target.slice(0, target.lastIndexOf("/"));
    if (op === "list") return { method: "LIST", path: "secret/metadata/" + folder + "/" };
    return { method: { read: "GET", write: "POST", delete: "DELETE" }[op], path: "secret/data/" + target };
  }

  const matches = (pattern, path) => (pattern.endsWith("*") ? path.startsWith(pattern.slice(0, -1)) : pattern === path);

  function evaluate(hcl, op, target, exists) {
    const req = request(op, target), need = NEED[op];
    const rules = parsePolicy(hcl).map((r) => ({ ...r, matched: matches(r.path, req.path) }));
    const rule = rules.find((r) => r.matched) || null;
    const granted = !!rule && need.some((c) => rule.capabilities.includes(c));
    const status = !granted ? 403 : op === "read" && !exists ? 404 : 200;
    return { request: req, need, rules, rule, granted, status };
  }

  return { parsePolicy, request, evaluate, NEED };
})();
if (typeof module !== "undefined") module.exports = VaultModel;
