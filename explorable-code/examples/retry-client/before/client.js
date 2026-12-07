// retry-client: call send() and try again when it fails.

async function request(send, opts = {}) {
  const maxAttempts = opts.maxAttempts ?? 4;
  let lastError;
  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    try {
      return await send();
    } catch (err) {
      lastError = err;
    }
  }
  throw lastError;
}

module.exports = { request };
