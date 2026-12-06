#!/usr/bin/env python3
"""Coding Task Factory — automated task-generation pipeline.

Generates Harbor v0.25.x task packages for feature-development tasks on
pallets/click and validates them locally with pytest (the no-Docker
equivalent of Harbor's nop / oracle verifier checks).

Pipeline stages
---------------
1. ``assemble`` — build each task package under ``tasks/<slug>/`` from the
   curated task library in ``pipeline/task_library/<slug>/`` (instruction,
   reference patch, feature tests, fail-to-pass / pass-to-pass lists) plus
   the shared templates in ``pipeline/templates/``.
2. ``validate`` — for every task, create a fresh sandbox (clone of click at
   the pinned base commit + a dedicated virtualenv) and run:
     - nop/feature     feature tests on the pristine baseline -> must FAIL
     - nop/regression  regression tests on the pristine baseline -> must PASS
     - oracle/tests    feature + regression tests with the reference
                       solution applied -> must PASS
     - oracle/full     the full upstream test suite with the solution
                       applied -> must PASS
   Logs are written to ``validation/`` and aggregated into
   ``validation/SUMMARY.md``.

Usage:
    python3 pipeline/generate.py assemble [--tasks slug,slug]
    python3 pipeline/generate.py validate [--tasks slug,slug] [--keep-work]
    python3 pipeline/generate.py all      [--tasks slug,slug]

Requires: git, python3 (>= 3.12), network access for the initial clone and
pip installs (a local mirror of the repository, if present at
``work/click-src``, is used to speed up sandbox creation).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PIPELINE_DIR = ROOT / "pipeline"
LIBRARY_DIR = PIPELINE_DIR / "task_library"
TEMPLATES_DIR = PIPELINE_DIR / "templates"
TASKS_DIR = ROOT / "tasks"
VALIDATION_DIR = ROOT / "validation"
SANDBOX_ROOT = ROOT / "work" / "pipeline-validation"
LOCAL_MIRROR = ROOT / "work" / "click-src"

TASK_TOML_TEMPLATE = '''schema_version = "1.4"

[task]
name = "{org}/{slug}"
version = "1.0.0"
description = "{description}"
authors = [{{ name = "Sahil Saeid" }}]
keywords = {keywords}

[metadata]
repo = "{repo}"
repo_url = "{repo_url}"
base_commit = "{base_commit}"
base_ref = "{base_ref}"
task_name = "{slug}"
category = "feature-development"
difficulty = "{difficulty}"
license = "{license}"

[verifier]
timeout_sec = 900.0
environment_mode = "separate"

[agent]
timeout_sec = 1800.0

[environment]
build_timeout_sec = 600.0
'''


def load_spec() -> dict:
    return json.loads((PIPELINE_DIR / "tasks_spec.json").read_text(encoding="utf-8"))


def select_tasks(spec: dict, filter_arg: str | None) -> list[dict]:
    tasks = spec["tasks"]
    if filter_arg:
        wanted = {s.strip() for s in filter_arg.split(",") if s.strip()}
        tasks = [t for t in tasks if t["slug"] in wanted]
        missing = wanted - {t["slug"] for t in tasks}
        if missing:
            raise SystemExit(f"unknown task slug(s): {', '.join(sorted(missing))}")
    return tasks


def run_cmd(cmd: list[str], cwd: Path | None = None, log_file: Path | None = None,
            check: bool = False) -> subprocess.CompletedProcess:
    """Run a command, optionally tee-ing output to a log file."""
    print("  $", " ".join(str(c) for c in cmd), flush=True)
    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        with log_file.open("w", encoding="utf-8") as fh:
            fh.write("$ " + " ".join(str(c) for c in cmd) + "\n\n")
            fh.flush()
            proc = subprocess.run(cmd, cwd=cwd, stdout=fh,
                                  stderr=subprocess.STDOUT, text=True)
        if check and proc.returncode != 0:
            raise SystemExit(f"command failed ({proc.returncode}): {cmd}")
        return proc
    proc = subprocess.run(cmd, cwd=cwd, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if proc.stdout:
        print(proc.stdout, end="" if proc.stdout.endswith("\n") else "\n")
    if check and proc.returncode != 0:
        raise SystemExit(f"command failed ({proc.returncode}): {cmd}")
    return proc


# --------------------------------------------------------------------------
# Stage 1: assemble
# --------------------------------------------------------------------------

def assemble_task(spec: dict, task: dict) -> Path:
    slug = task["slug"]
    lib = LIBRARY_DIR / slug
    dest = TASKS_DIR / slug
    for required in ("instruction.md", "solution.patch", "test_feature.py",
                     "fail_to_pass.json", "pass_to_pass.json"):
        if not (lib / required).exists():
            raise SystemExit(f"task library incomplete for {slug}: missing {required}")

    if dest.exists():
        shutil.rmtree(dest)
    (dest / "solution").mkdir(parents=True)
    (dest / "tests").mkdir(parents=True)
    (dest / "environment").mkdir(parents=True)

    shutil.copy2(lib / "instruction.md", dest / "instruction.md")
    shutil.copy2(lib / "solution.patch", dest / "solution" / "solution.patch")
    shutil.copy2(TEMPLATES_DIR / "solve.sh", dest / "solution" / "solve.sh")
    for name in ("test_feature.py", "fail_to_pass.json", "pass_to_pass.json"):
        shutil.copy2(lib / name, dest / "tests" / name)
    for name in ("run_tests.py", "run_tests.sh", "test.sh"):
        shutil.copy2(TEMPLATES_DIR / name, dest / "tests" / name)
    shutil.copy2(TEMPLATES_DIR / "Dockerfile.tests", dest / "tests" / "Dockerfile")
    shutil.copy2(TEMPLATES_DIR / "Dockerfile.environment",
                 dest / "environment" / "Dockerfile")

    keywords = "[" + ", ".join(f'"{k}"' for k in task["keywords"]) + "]"
    (dest / "task.toml").write_text(
        TASK_TOML_TEMPLATE.format(
            org=spec["org"], slug=slug, description=task["description"],
            keywords=keywords, repo=spec["repo"], repo_url=spec["repo_url"],
            base_commit=spec["base_commit"], base_ref=spec["base_ref"],
            difficulty=task["difficulty"], license=spec["license"],
        ),
        encoding="utf-8",
    )
    for script in (dest / "solution" / "solve.sh", dest / "tests" / "run_tests.sh",
                   dest / "tests" / "test.sh"):
        script.chmod(0o755)
    print(f"assembled {slug} -> {dest}")
    return dest


# --------------------------------------------------------------------------
# Stage 2: validate
# --------------------------------------------------------------------------

def pytest_counts(log_text: str) -> str:
    """Extract the trailing pytest summary (e.g. '12 passed, 1 failed')."""
    summary = ""
    for line in log_text.splitlines():
        if re.search(r"\d+ (passed|failed)", line) and re.search(
            r"\bin [\d.]+s\b", line
        ):
            summary = line.strip()
    return summary or "(no pytest summary found)"


def make_sandbox(spec: dict, slug: str) -> tuple[Path, Path]:
    sandbox = SANDBOX_ROOT / slug
    if sandbox.exists():
        shutil.rmtree(sandbox)
    sandbox.mkdir(parents=True)
    clone = sandbox / "repo"
    source = str(LOCAL_MIRROR) if LOCAL_MIRROR.exists() else spec["repo_url"]
    run_cmd(["git", "clone", "--quiet", source, str(clone)], check=True)
    run_cmd(["git", "-C", str(clone), "checkout", "--quiet", spec["base_commit"]],
            check=True)
    venv_dir = sandbox / ".venv"
    venv.EnvBuilder(with_pip=True).create(venv_dir)
    py = venv_dir / "bin" / "python"
    run_cmd([str(py), "-m", "pip", "install", "--quiet", "--upgrade", "pip"],
            check=True)
    run_cmd([str(py), "-m", "pip", "install", "--quiet", "-e", str(clone), "pytest"],
            check=True)
    return clone, py


def validate_task(spec: dict, task: dict) -> dict:
    slug = task["slug"]
    pkg_tests = TASKS_DIR / slug / "tests"
    pkg_solution = TASKS_DIR / slug / "solution" / "solution.patch"
    print(f"\n=== validating {slug} ===")
    clone, py = make_sandbox(spec, slug)
    results: dict = {"slug": slug}

    def phase(name: str, mode: str) -> tuple[int, str]:
        log = VALIDATION_DIR / f"{slug}__{name}.log"
        proc = run_cmd(
            [str(py), str(pkg_tests / "run_tests.py"), "--mode", mode,
             "--repo", str(clone)],
            log_file=log,
        )
        counts = pytest_counts(log.read_text(encoding="utf-8"))
        print(f"  {name}: exit={proc.returncode}  {counts}")
        return proc.returncode, counts

    rc, counts = phase("nop-feature", "feature")
    results["nop_feature"] = {"exit": rc, "counts": counts, "ok": rc != 0}
    rc, counts = phase("nop-regression", "regression")
    results["nop_regression"] = {"exit": rc, "counts": counts, "ok": rc == 0}

    apply_log = VALIDATION_DIR / f"{slug}__apply-solution.log"
    proc = run_cmd(["git", "-C", str(clone), "apply", "--check",
                    str(pkg_solution)], log_file=apply_log)
    if proc.returncode == 0:
        proc = run_cmd(["git", "-C", str(clone), "apply", str(pkg_solution)],
                       log_file=apply_log)
    results["apply"] = {"exit": proc.returncode, "ok": proc.returncode == 0}
    print(f"  apply-solution: exit={proc.returncode}")

    if results["apply"]["ok"]:
        rc, counts = phase("oracle-tests", "all")
        results["oracle_tests"] = {"exit": rc, "counts": counts, "ok": rc == 0}
        full_log = VALIDATION_DIR / f"{slug}__oracle-full-suite.log"
        proc = run_cmd([str(py), "-m", "pytest", "tests", "-q",
                        "-p", "no:cacheprovider"],
                       cwd=clone, log_file=full_log)
        counts = pytest_counts(full_log.read_text(encoding="utf-8"))
        results["oracle_full"] = {"exit": proc.returncode, "counts": counts,
                                   "ok": proc.returncode == 0}
        print(f"  oracle-full-suite: exit={proc.returncode}  {counts}")
    else:
        results["oracle_tests"] = {"exit": None, "counts": "skipped", "ok": False}
        results["oracle_full"] = {"exit": None, "counts": "skipped", "ok": False}

    results["ok"] = all(results[k]["ok"] for k in
                        ("nop_feature", "nop_regression", "apply",
                         "oracle_tests", "oracle_full"))
    return results


def write_summary(spec: dict, results: list[dict]) -> None:
    lines = [
        "# Validation Summary",
        "",
        f"Repository: {spec['repo']} ({spec['repo_url']})",
        f"Baseline: tag {spec['base_ref']}, commit `{spec['base_commit']}`",
        "Baseline full suite (unmodified): 2434 passed, 24 skipped, 1 xfailed.",
        "",
        "Semantics: **nop** = pristine baseline (feature tests must FAIL with "
        "reward 0.0, regression tests must PASS); **oracle** = reference "
        "solution applied (feature + regression tests must PASS with reward "
        "1.0, and the full upstream suite must still PASS).",
        "",
        "| Task | Nop: feature (must fail) | Nop: regression (must pass) "
        "| Oracle: feature+regression (must pass) | Oracle: full suite (must pass) | Verdict |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        verdict = "PASS" if r["ok"] else "**FAIL**"
        lines.append(
            f"| {r['slug']} | {r['nop_feature']['counts']} | "
            f"{r['nop_regression']['counts']} | {r['oracle_tests']['counts']} | "
            f"{r['oracle_full']['counts']} | {verdict} |"
        )
    lines += [
        "",
        "Per-phase logs (one file per task per phase) are in this directory: "
        "`<slug>__nop-feature.log`, `<slug>__nop-regression.log`, "
        "`<slug>__apply-solution.log`, `<slug>__oracle-tests.log`, "
        "`<slug>__oracle-full-suite.log`.",
        "",
    ]
    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    (VALIDATION_DIR / "SUMMARY.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"\nwrote {VALIDATION_DIR / 'SUMMARY.md'}")


# --------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stage", choices=["assemble", "validate", "all"])
    parser.add_argument("--tasks", default=None,
                        help="comma-separated task slugs (default: all)")
    args = parser.parse_args()

    spec = load_spec()
    tasks = select_tasks(spec, args.tasks)

    if args.stage in ("assemble", "all"):
        for task in tasks:
            assemble_task(spec, task)
    if args.stage in ("validate", "all"):
        VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
        results = [validate_task(spec, task) for task in tasks]
        write_summary(spec, results)
        failed = [r["slug"] for r in results if not r["ok"]]
        if failed:
            print(f"VALIDATION FAILED for: {', '.join(failed)}")
            return 1
        print("VALIDATION PASSED for all tasks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
