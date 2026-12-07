#!/usr/bin/env bash
# Re-run every example's tests and rebuild its page. Recording scripts that need Vault are not re-run here.
set -e
cd "$(dirname "$0")/examples"
X="python3 ../../scripts/explorable.py"
(cd event-router && python3 -m unittest discover -s tests -q && python3 record.py >/dev/null && $X build index.html traces=traces.json)
(cd retry-client && node --test >/dev/null && node record.js >/dev/null && $X build index.html runs=observed.json)
(cd vault-policy && node --test >/dev/null && $X build index.html observed=observed.json policies=policies.json model=model.js)
(cd raft-quorum && node --test >/dev/null && $X build index.html observed=observed.txt model=model.js)
(cd ssh-ca-talk && node --test >/dev/null && $X build index.html observed=observed.txt model=model.js)
python3 ../scripts/explorable.py check */index.html
