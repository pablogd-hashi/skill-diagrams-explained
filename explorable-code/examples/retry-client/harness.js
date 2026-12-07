// Runs one revision of the client against a server that fails its first N requests, on a virtual clock.
// Nothing sleeps for real: send() and sleep() move the clock, so results are exact and repeatable.

const REQUEST_MS = 120; // assumption: every request takes this long, whether it fails or succeeds

async function run(request, { failures, initialBackoffMs }) {
  let now = 0, served = 0;
  const attempts = [], waits = [];
  const send = async () => {
    const start = now;
    now += REQUEST_MS;
    const ok = ++served > failures;
    attempts.push({ start, end: now, ok });
    if (!ok) throw new Error("503");
    return "200";
  };
  const sleep = async (ms) => { waits.push({ start: now, ms }); now += ms; };
  let outcome;
  try { await request(send, { initialBackoffMs, sleep }); outcome = "succeeded"; }
  catch { outcome = "gave up"; }
  return { attempts, waits, outcome, finishedAt: now };
}

module.exports = { run, REQUEST_MS };
