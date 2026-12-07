#!/usr/bin/env node
// Run both revisions for every setting the page offers and write observed.json (explorable.py build puts it in the page).
const fs = require("fs"), path = require("path");
const { run, REQUEST_MS } = require("./harness");
const revs = { before: require("./before/client").request, after: require("./after/client").request };
const FAILURES = [0, 1, 2, 3, 4], BACKOFF = [50, 100, 200, 400, 800];

(async () => {
  const out = { recorded_at: new Date().toISOString().slice(0, 19) + "Z", node: process.version, request_ms: REQUEST_MS,
    failures: FAILURES, backoff: BACKOFF, runs: {}, diff: fs.readFileSync(path.join(__dirname, "pr.diff"), "utf8") };
  for (const f of FAILURES) for (const b of BACKOFF) {
    out.runs[f + "/" + b] = { before: await run(revs.before, { failures: f, initialBackoffMs: b }), after: await run(revs.after, { failures: f, initialBackoffMs: b }) };
  }
  fs.writeFileSync(path.join(__dirname, "observed.json"), JSON.stringify(out, null, 1));
  console.log(Object.keys(out.runs).length, "settings recorded");
})();
