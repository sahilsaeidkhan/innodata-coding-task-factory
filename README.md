# Coding Task Factory — Innodata AI Hackathon (Track 1)

An automated pipeline that generates **Harbor v0.25.x task packages** for
feature-development tasks on a real open-source repository, together with a
local validation harness that proves every generated task is solvable and
correctly calibrated (unsolved at baseline, solved by the reference
solution).

- **Target repository:** [pallets/click](https://github.com/pallets/click)
  (Python, pytest, BSD-3-Clause)
- **Baseline:** tag `8.5.1`, commit
  `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` — chosen as the newest stable
  release whose full existing test suite passes cleanly
  (2434 passed, 24 skipped, 1 xfailed on Python 3.12).
- **Output:** 5 task packages under [`tasks/`](tasks/), one per feature.

## The 5 generated tasks

| Task | Feature |
| --- | --- |
| `click-exclusive-options` | `Option(exclusive="<group>")` — mutually exclusive options; violation raises `UsageError` naming the conflicting options (CLI / envvar / default_map sources all count as "given"). |
| `click-command-aliases` | `@group.command(aliases=["ls"])` — aliases resolve in `get_command` and end-to-end, without duplicating help listings. |
| `click-config-file-defaults` | `ConfigFileCommand` + `--config` — JSON/TOML config files feed option defaults through `default_map` (CLI > file > defaults). |
| `click-menu-choice-prompt` | `MenuOption` — Choice options prompt with a numbered menu; accepts the number or the value text, re-prompts on invalid input. |
| `click-daterange-type` | `click.DateRange` — parses `"YYYY-MM-DD:YYYY-MM-DD"` into a validated `(start, end)` datetime pair. |

Every feature was verified absent from upstream click 8.5.1 before being
implemented (grep over `src/click` returned no matches for any of them), and
every task starts from the pristine baseline commit.

## Task package layout (Harbor v0.25.x)

Each `tasks/<slug>/` package follows the Harbor task format
(`schema_version = "1.4"`):

```
tasks/<slug>/
├── instruction.md          # feature requirements for the evaluated AI system
├── task.toml               # [task] identity, [metadata] repo/base_commit/
│                           # difficulty/license, [verifier]/[agent]/[environment]
├── environment/
│   └── Dockerfile          # python:3.12-slim; clones click at base_commit;
│                           # pip install -e . + pytest
├── solution/
│   ├── solution.patch      # reference implementation (git patch on baseline)
│   └── solve.sh            # applies solution.patch (Harbor oracle entrypoint)
└── tests/
    ├── test_feature.py     # new feature tests (pytest)
    ├── fail_to_pass.json   # node IDs of the new feature tests
    ├── pass_to_pass.json   # node IDs of existing click tests (regression set)
    ├── run_tests.py/.sh    # runner: --mode feature|regression|all
    ├── test.sh             # Harbor verifier entrypoint (writes reward.txt)
    └── Dockerfile          # verifier image for Harbor separate mode
```

## Validation semantics

Validation mirrors Harbor's reward rules exactly:

- **Baseline (nop) check → reward 0.0:** on the unmodified baseline the
  feature tests **fail** and the regression set **passes**.
- **Oracle check → reward 1.0:** with `solution.patch` applied, **all**
  feature + regression tests pass, and the **full upstream test suite**
  still passes.

Results live in [`validation/SUMMARY.md`](validation/SUMMARY.md) with one
log file per task per phase in the same directory.

## Usage

```bash
# Regenerate all task packages from the pipeline's task library
python3 pipeline/generate.py assemble

# Validate everything end-to-end from a clean state
# (fresh clone + venv per task; nop + oracle phases; writes validation/)
python3 pipeline/generate.py validate

# Both stages
python3 pipeline/generate.py all

# Subset
python3 pipeline/generate.py all --tasks click-daterange-type
```

Requirements: Python ≥ 3.12, git, and network access for the initial clone
and pip installs (a local mirror at `work/click-src`, if present, is used
to speed up sandbox creation). No Docker is required for local validation;
the generated `environment/Dockerfile` is what Harbor would build in
production.

## Architecture

```
pipeline/
├── generate.py        # the pipeline CLI (assemble + validate stages)
├── tasks_spec.json    # single source of truth: repo, base commit, task list
├── task_library/      # curated per-task assets the pipeline assembles from
│   └── <slug>/        # instruction.md, solution.patch, test_feature.py,
│                      # fail_to_pass.json, pass_to_pass.json
└── templates/         # shared package scaffolding (runner, solve.sh,
                       # verifier entrypoint, Dockerfiles)
```

The task library's patches and tests were authored test-first against the
pinned baseline: feature tests were written and confirmed failing on the
pristine tree before the reference implementation was written, and the
regression sets were confirmed passing on the baseline before being
adopted. `generate.py validate` then re-proves all of it from a clean
state — see [`docs/TECHNICAL.md`](docs/TECHNICAL.md) for design decisions.

## Tools and models (declared per hackathon rules)

- Python 3.12, pytest, git; task packages follow **Harbor v0.25.x**
  conventions (the `harbor` package, version 0.25.0, was used to match the
  `task.toml` schema and package layout, and `harbor lint` to statically
  check the generated packages).
- The pipeline code, reference implementations, tests, and documentation
  were **authored with an AI coding assistant (Muse)** under human
  direction, and every validation number in this repository comes from an
  actual recorded run (see `validation/`).

## License

The generated tasks target pallets/click, which is BSD-3-Clause licensed;
that license is recorded in each task's `task.toml`. The pipeline code in
this repository is provided for the hackathon submission.
