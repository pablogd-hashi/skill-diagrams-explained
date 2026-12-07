const test = require("node:test");
const assert = require("node:assert");
const Q = require("./model");

test("quorum and failures tolerated for 3 to 7 voters", () => {
  assert.deepEqual([3, 4, 5, 6, 7].map(Q.quorum), [2, 3, 3, 4, 4]);
  assert.deepEqual([3, 4, 5, 6, 7].map(Q.tolerates), [1, 1, 2, 2, 3]);
});

test("five voters: two can fail, the third failure stops writes, one coming back restores them", () => {
  const s = Q.create(5);
  Q.toggle(s, 4); Q.toggle(s, 3);
  assert.equal(Q.status(s).canWrite, true);
  Q.toggle(s, 2);
  assert.equal(Q.status(s).canWrite, false);
  assert.equal(Q.status(s).acks, 2);
  Q.toggle(s, 3);
  assert.equal(Q.status(s).canWrite, true);
});

test("the leader failing causes an election and a new term when a majority remains", () => {
  const s = Q.create(5);
  Q.toggle(s, 0);
  assert.equal(s.leader, 1);
  assert.equal(s.term, 2);
});

test("a fourth voter does not buy a second failure", () => {
  const s = Q.create(4);
  Q.toggle(s, 3);
  assert.equal(Q.status(s).canWrite, true);
  Q.toggle(s, 2);
  assert.equal(Q.status(s).canWrite, false);
});

test("cut 2|3 with the leader on the small side: the large side elects, the old leader cannot commit", () => {
  const s = Q.create(5);
  Q.cut(s, 2);
  assert.equal(s.leader, 2);
  assert.equal(s.term, 2);
  assert.equal(Q.group(s, 0).length, 2);
});

test("six voters split three and three: neither side can commit", () => {
  const s = Q.create(6);
  Q.cut(s, 3);
  assert.equal(Q.status(s).canWrite, false);
  assert.equal(s.leader, null);
});

test("agrees with the real five-voter Vault cluster in observed.txt", () => {
  const fs = require("fs"), path = require("path");
  const obs = fs.readFileSync(path.join(__dirname, "observed.txt"), "utf8");
  const s = Q.create(5);
  const expect = (running, label) => {
    const line = obs.split("\n").find((l) => l.includes(label));
    assert.ok(line, label);
    assert.equal(/ACCEPTED/.test(line), Q.status(s).canWrite, label);
    assert.equal(s.up.filter(Boolean).length, running);
  };
  expect(5, "5 of 5 running");
  Q.toggle(s, 4); expect(4, "4 of 5 running");
  Q.toggle(s, 0); expect(3, "3 of 5 running,");
  Q.toggle(s, 3); expect(2, "2 of 5 running");
  Q.toggle(s, 3); expect(3, "3 of 5 running again");
});
