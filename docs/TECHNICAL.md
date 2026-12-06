# Technical Notes — Coding Task Factory

## 1. Baseline selection

The designated repository is **pallets/click**. Candidate baselines were
the stable release tags in the clone; the newest stable tag is `8.5.1`
(commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, "Release version
8.5.1", 2026-11-05). Its full test suite was run on Python 3.12 before any
task work:

```
2434 passed, 24 skipped, 31000 deselected, 1 xfailed
```

Zero failures, so `8.5.1` was pinned as the baseline for all 5 tasks. The
full 40-character commit hash is recorded in `pipeline/tasks_spec.json`,
in every task's `task.toml` (`[metadata] base_commit`), and in every
`environment/Dockerfile` (the checkout step).

## 2. Matching Harbor v0.25.x exactly

No Docker is available in the build environment, so the task format was
matched by installing the real thing — `pip install "harbor==0.25.*"`
(resolved to **harbor 0.25.0**) — and reading its bundled template task
(`harbor/cli/template-task/`), its task-path conventions
(`harbor/models/task/paths.py`), and its configuration model
(`harbor/models/task/config.py`). Consequences:

- `task.toml` uses `schema_version = "1.4"`, a `[task]` section with the
  registry-style `org/name` package name, a free-form `[metadata]` table
  (used for repo, repo URL, base commit, difficulty, license, category),
  and `[verifier]` / `[agent]` / `[environment]` timeout sections —
  exactly the fields Harbor 0.25 parses.
- The verifier contract is Harbor's: Harbor copies `tests/` to `/tests`
  and runs `tests/test.sh` from the working directory; the script must
  write the reward to `/logs/verifier/reward.txt`. Our `test.sh` runs the
  full fail-to-pass + pass-to-pass sets via `run_tests.py` and writes
  `1`/`0` accordingly (and also exits with a matching status for
  non-Harbor use).
- The solution contract is Harbor's: `solution/` is copied to `/solution`
  and `solve.sh` is executed by the oracle agent. Our `solve.sh` applies
  `solution.patch` with `git apply` (after a `--check`) to the repository
  at `/app` (overridable via `$REPO_DIR`).
- `harbor lint` (static, Docker-free) was run over the assembled packages
  as an additional format check.

Where the participant guide's sketch of the layout was less specific than
Harbor itself (e.g. the exact `task.toml` schema), Harbor's real format
won; the guide's required contents (instruction, patch, feature tests,
fail/pass lists, runner, Dockerfile) are all present.

## 3. Per-task variation strategy

All 5 tasks are **feature-development** tasks on the same repository and
baseline, but each exercises a different subsystem of click, so the tasks
are substantively different rather than rewordings:

| Task | click subsystem | Reference patch surface |
| --- | --- | --- |
| `click-exclusive-options` | Parameter processing / context sources | `core.py` (Option + parse-time check) |
| `click-command-aliases` | Command resolution / groups | `core.py` (Command + Group) |
| `click-config-file-defaults` | Context defaults / new public class | new module `config.py` + `__init__.py` export |
| `click-menu-choice-prompt` | Terminal UI / prompting | `core.py` (Option subclass) + `__init__.py` export |
| `click-daterange-type` | Parameter type system | `types.py` + `__init__.py` export |

Feature selection rule: a candidate feature had to be (a) genuinely absent
from upstream click at the baseline (verified by grep over `src/click` —
zero matches for `exclusive`, `aliases`, `ConfigFile`, `MenuOption`,
`DateRange`), (b) implementable as a clean, reviewable patch, and
(c) specifiable precisely enough that success is decidable by tests alone.

Each feature was developed **test-first in its own git worktree**: the
feature tests were written against the pristine baseline and confirmed
failing (each test individually — new APIs are only touched inside test
functions, so failures are per-test errors, never collection errors), then
the reference implementation was written, then the regression set and the
full suite were re-run.

## 4. The validation matrix

For every task, `pipeline/generate.py validate` builds a fresh sandbox
(git clone at the pinned commit + a dedicated virtualenv with an editable
install) and runs four phases:

| Phase | State | Set | Requirement |
| --- | --- | --- | --- |
| `nop-feature` | pristine baseline | fail-to-pass | **must FAIL** (reward 0.0 at baseline) |
| `nop-regression` | pristine baseline | pass-to-pass | **must PASS** (the regression set is valid at baseline) |
| `oracle-tests` | + `solution.patch` | both sets | **must PASS** (reward 1.0) |
| `oracle-full-suite` | + `solution.patch` | full upstream suite | **must PASS** (no regressions anywhere) |

This is the exact local equivalent of Harbor's nop/oracle checks: the
Harbor verifier awards 1.0 only when the combined set passes, which at
baseline cannot happen (feature tests fail) and with the reference
solution must happen (everything passes). Splitting the baseline run into
two phases additionally proves the failure is caused by the *feature
tests* and not by a broken regression set.

Regression sets (pass-to-pass) were chosen per task from the existing test
files closest to the changed subsystem (e.g. `tests/test_defaults.py` for
the config-file task, `tests/test_types.py` for DateRange), 45–75 node
IDs each, and were verified passing on the pristine baseline before
adoption. Per-phase logs and the aggregated table are in `validation/`.

## 5. Design decisions per feature

- **Exclusive options** — "Given" is defined by
  `Context.get_parameter_source() != ParameterSource.DEFAULT`, so values
  from the command line, environment variables, and `default_map` all
  count, while untouched defaults never trigger a false conflict. The
  check runs at the end of `Command.parse_args` (skipped during resilient
  parsing, e.g. shell completion) and raises `UsageError` naming the
  conflicting options and the group.
- **Command aliases** — Aliases live on the command object
  (`Command.aliases`), never as extra keys in `Group.commands`, so
  `list_commands` and help listings are automatically free of duplicates.
  Resolution order in `Group.get_command`: primary names first (a primary
  name shadows another command's alias), then aliases in registration
  order. `CommandCollection` inherits the behavior.
- **Config file defaults** — `--config` is an `is_eager=True`,
  `expose_value=False` option; its callback loads the file (JSON, or TOML
  via stdlib `tomllib`) and merges it into `ctx.default_map`. Eager
  parameters are processed before all others, so the file's values are in
  place when the remaining parameters look up their defaults. Precedence
  falls out of click's own machinery: CLI > `default_map` (file) >
  declared default. A programmatic `default_map` set by the application
  wins over file values. All failure modes (missing/invalid file, non-dict
  top level, unknown extension) raise `UsageError`.
- **Menu prompt** — `MenuOption.prompt_for_value` prints the numbered
  list once, then loops on `termui.prompt`, so EOF/abort semantics are
  click's own (`Abort` propagates). Digit answers are mapped to choices;
  exact value text is accepted as-is; anything else prints an
  invalid-choice line and re-prompts. The returned value is the choice
  string, which then passes through the normal `Choice` type casting.
- **DateRange** — Parsing mirrors `click.DateTime`: formats are tried in
  order for each side of the `:` separator. The result is a
  `DateRangeValue(start, end)` namedtuple. Reversed ranges and malformed
  input fail through `ParamType.fail` (`BadParameter`) with explicit
  messages; `convert()` is idempotent for already-converted values.

## 6. Assumptions

- The evaluation environment for a task is the generated
  `environment/Dockerfile` (python:3.12-slim, clone at the pinned commit,
  editable install + pytest); the verifier runs against that checkout at
  `/app` with the task's `tests/` copied to `/tests`.
- Network access is available at environment build time (for `git clone`
  and `pip install`), as in Harbor's default environment builds.
- Local validation uses one virtualenv per task sandbox; package versions
  resolved by pip at validation time may differ marginally from a future
  Harbor build, but the repository itself is pinned by commit and
  installed editable, and pytest is the only test dependency.
- "Existing tests" for the full-suite phase means click's own `tests/`
  directory at the baseline commit, run with its default configuration
  (which deselects some parametrized cases by default — identical at
  baseline and with solutions applied).

## 7. Reused components

- **Upstream:** pallets/click 8.5.1 (the task target; BSD-3-Clause) and
  its test suite (the regression sets are selections of upstream tests).
- **Harbor 0.25.0:** package format, `task.toml` schema, and the
  verifier/solution contracts described in §2; `harbor lint` for static
  checks. No Harbor code is vendored into the generated packages.
- **This repository:** the shared scaffolding in `pipeline/templates/`
  (test runner, verifier entrypoint, `solve.sh`, Dockerfiles) is generated
  into every task package by the pipeline, keeping the five packages
  consistent by construction.
