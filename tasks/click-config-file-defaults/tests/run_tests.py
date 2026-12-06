#!/usr/bin/env python3
"""Test runner for this Harbor task package.

Runs the task's fail-to-pass (new feature) tests and/or pass-to-pass
(regression) tests against a checkout of the target repository, mirroring
Harbor's verifier semantics:

- Baseline (nop) check: feature tests must FAIL, regression tests must PASS
  on the unmodified repository at the recorded base commit.
- Oracle check: with the reference solution applied, ALL feature and
  regression tests must PASS.

Usage:
    python3 run_tests.py [--mode all|feature|regression] [--repo DIR]

The repository directory defaults to $REPO_DIR, then /app (the Harbor
environment workdir), then the current working directory. Feature-test node
IDs in fail_to_pass.json are relative to this tests directory; regression
node IDs in pass_to_pass.json are relative to the repository root.

Exit code is 0 only if every selected test passes.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent


def load_ids(filename: str) -> list[str]:
    data = json.loads((TESTS_DIR / filename).read_text(encoding="utf-8"))
    if not isinstance(data, list) or not all(isinstance(x, str) for x in data):
        raise SystemExit(f"{filename}: expected a JSON list of test node IDs")
    return data


def default_repo() -> Path:
    env = os.environ.get("REPO_DIR")
    if env:
        return Path(env)
    if (Path("/app") / "tests").is_dir():
        return Path("/app")
    return Path.cwd()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode", choices=["all", "feature", "regression"], default="all"
    )
    parser.add_argument("--repo", type=Path, default=None)
    args = parser.parse_args()

    repo = (args.repo or default_repo()).resolve()
    if not (repo / "tests").is_dir():
        print(f"error: {repo} does not look like the target repository checkout")
        return 2

    node_ids: list[str] = []
    if args.mode in ("all", "feature"):
        node_ids += [str(TESTS_DIR / node) for node in load_ids("fail_to_pass.json")]
    if args.mode in ("all", "regression"):
        node_ids += load_ids("pass_to_pass.json")
    if not node_ids:
        print("error: no tests selected")
        return 2

    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *node_ids]
    print(f"repo: {repo}")
    print(f"mode: {args.mode}  tests selected: {len(node_ids)}")
    print("running:", " ".join(cmd))
    result = subprocess.run(cmd, cwd=repo)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
