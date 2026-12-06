#!/bin/bash
# Reference solution for this task.
#
# Harbor copies this task's solution/ directory to /solution and runs this
# script in the environment. It applies the reference implementation
# (solution.patch) to the pristine repository checkout at the recorded
# base commit.
set -euo pipefail

SOLUTION_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="${REPO_DIR:-/app}"

git -C "$REPO_DIR" apply --check "$SOLUTION_DIR/solution.patch"
git -C "$REPO_DIR" apply "$SOLUTION_DIR/solution.patch"

echo "Applied reference solution: $SOLUTION_DIR/solution.patch -> $REPO_DIR"
