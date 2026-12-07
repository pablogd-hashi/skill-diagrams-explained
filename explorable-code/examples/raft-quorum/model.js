// The majority rule, as a model. It is not Raft: no logs, no timeouts, no messages.
// It answers one question: given which voters can reach each other, can anyone commit a write?
// Assumptions: every configured voter counts towards quorum whether it is running or not; a group that
// holds a majority elects a leader (the lowest-numbered voter here; real Raft picks by log and timing);
// a leader that loses its majority can no longer commit.
const Quorum = (function () {
  const quorum = (n) => Math.floor(n / 2) + 1;
  const tolerates = (n) => n - quorum(n);

  function create(n) {
    return { n, up: Array(n).fill(true), far: Array(n).fill(false), leader: 0, term: 1 };
  }
  // voters that are running and on the same side of the cut as voter i
  function group(s, i) {
    if (!s.up[i]) return [];
    return s.up.map((u, k) => (u && s.far[k] === s.far[i] ? k : -1)).filter((k) => k >= 0);
  }
  function settle(s) {
    const q = quorum(s.n);
    if (s.leader !== null && s.up[s.leader] && group(s, s.leader).length >= q) return s;
    for (let i = 0; i < s.n; i++) {
      if (s.up[i] && group(s, i).length >= q) { s.leader = Math.min(...group(s, i)); s.term++; return s; }
    }
    s.leader = null;
    return s;
  }
  function status(s) {
    const q = quorum(s.n), g = s.leader === null ? [] : group(s, s.leader);
    const best = Math.max(0, ...s.up.map((u, i) => group(s, i).length));
    return { quorum: q, leader: s.leader, term: s.term, acks: s.leader === null ? best : g.length, canWrite: s.leader !== null, members: g };
  }
  const toggle = (s, i) => { s.up[i] = !s.up[i]; return settle(s); };
  const cut = (s, k) => { s.far = s.far.map((_, i) => i < k); return settle(s); };   // voters 0..k-1 go to the far side
  return { quorum, tolerates, create, group, settle, status, toggle, cut };
})();
if (typeof module !== "undefined") module.exports = Quorum;
