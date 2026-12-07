// retry-client: call send() and try again when it fails, waiting longer each time.

const defaultSleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function request(send, opts = {}) {
  const maxAttempts = opts.maxAttempts ?? 4;
  const initialBackoffMs = opts.initialBackoffMs ?? 200;
  const maxBackoffMs = opts.maxBackoffMs ?? 2000;
  const sleep = opts.sleep ?? defaultSleep;
  let lastError;
  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    try {
      return await send();
    } catch (err) {
      lastError = err;
    }
    if (attempt < maxAttempts) {
      await sleep(Math.min(initialBackoffMs * 2 ** (attempt - 1), maxBackoffMs));
    }
  }
  throw lastError;
}

module.exports = { request };
