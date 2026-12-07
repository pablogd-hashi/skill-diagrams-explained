const test = require("node:test");
const assert = require("node:assert");
const { run } = require("./harness");
const before = require("./before/client").request;
const after = require("./after/client").request;

test("no failures: both revisions make one request and finish together", async () => {
  for (const r of [before, after]) {
    const out = await run(r, { failures: 0, initialBackoffMs: 200 });
    assert.equal(out.attempts.length, 1);
    assert.equal(out.finishedAt, 120);
    assert.equal(out.outcome, "succeeded");
  }
});

test("before: retries start the moment the previous request fails", async () => {
  const out = await run(before, { failures: 2, initialBackoffMs: 200 });
  assert.deepEqual(out.attempts.map((a) => a.start), [0, 120, 240]);
  assert.equal(out.finishedAt, 360);
});

test("after: waits 200 then 400 ms between attempts", async () => {
  const out = await run(after, { failures: 2, initialBackoffMs: 200 });
  assert.deepEqual(out.waits.map((w) => w.ms), [200, 400]);
  assert.deepEqual(out.attempts.map((a) => a.start), [0, 320, 840]);
  assert.equal(out.finishedAt, 960);
});

test("both give up after four attempts; the PR does not change how many", async () => {
  const b = await run(before, { failures: 4, initialBackoffMs: 200 });
  const a = await run(after, { failures: 4, initialBackoffMs: 200 });
  assert.equal(b.outcome, "gave up"); assert.equal(a.outcome, "gave up");
  assert.equal(b.attempts.length, 4); assert.equal(a.attempts.length, 4);
  assert.equal(b.finishedAt, 480);
  assert.equal(a.finishedAt, 480 + 200 + 400 + 800);
});

test("after: there is no wait after the last attempt", async () => {
  const a = await run(after, { failures: 9, initialBackoffMs: 200 });
  assert.equal(a.waits.length, 3);
});

test("after: a wait is never longer than 2000 ms", async () => {
  const a = await run(after, { failures: 4, initialBackoffMs: 800 });
  assert.deepEqual(a.waits.map((w) => w.ms), [800, 1600, 2000]);
});
