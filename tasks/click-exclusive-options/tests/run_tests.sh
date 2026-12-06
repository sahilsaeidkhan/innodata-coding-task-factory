#!/bin/bash
# Runner for this task's fail-to-pass + pass-to-pass test sets.
#
# Usage:
#   tests/run_tests.sh [--mode all|feature|regression] [--repo DIR]
#
# Defaults: mode=all; repo = $REPO_DIR, else /app, else the current directory.
# Exit code is 0 only if every selected test passes.
set -u
TESTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$TESTS_DIR/run_tests.py" "$@"
