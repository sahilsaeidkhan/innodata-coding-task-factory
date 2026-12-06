#!/bin/bash
# Harbor verifier entrypoint.
#
# Harbor copies this task's tests/ directory to /tests and runs this script
# from the environment working directory (the repository checkout at /app).
# Reward semantics: 1.0 only if ALL fail-to-pass (feature) and pass-to-pass
# (regression) tests pass; otherwise 0.0. The reward is written to
# /logs/verifier/reward.txt when that directory is available; the script's
# exit code mirrors the result for non-Harbor runners.
set -u
TESTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if python3 "$TESTS_DIR/run_tests.py" --mode all; then
  reward=1
else
  reward=0
fi

if [ -d /logs/verifier ]; then
  echo "$reward" > /logs/verifier/reward.txt
fi

echo "reward: $reward"
[ "$reward" = "1" ]
