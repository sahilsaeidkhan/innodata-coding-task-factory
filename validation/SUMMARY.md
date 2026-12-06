# Validation Summary

Repository: pallets/click (https://github.com/pallets/click)
Baseline: tag 8.5.1, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
Baseline full suite (unmodified): 2434 passed, 24 skipped, 1 xfailed.

Semantics: **nop** = pristine baseline (feature tests must FAIL with reward 0.0, regression tests must PASS); **oracle** = reference solution applied (feature + regression tests must PASS with reward 1.0, and the full upstream suite must still PASS).

| Task | Nop: feature (must fail) | Nop: regression (must pass) | Oracle: feature+regression (must pass) | Oracle: full suite (must pass) | Verdict |
| --- | --- | --- | --- | --- | --- |
| click-exclusive-options | 14 failed in 0.98s | 74 passed in 0.49s | 88 passed in 0.22s | 2434 passed, 24 skipped, 31000 deselected, 1 xfailed in 7.32s | PASS |
| click-command-aliases | 12 failed in 0.73s | 49 passed in 0.30s | 61 passed in 0.16s | 2434 passed, 24 skipped, 31000 deselected, 1 xfailed in 6.90s | PASS |
| click-config-file-defaults | 13 failed in 0.36s | 46 passed in 0.14s | 59 passed in 0.12s | 2434 passed, 24 skipped, 31000 deselected, 1 xfailed in 7.00s | PASS |
| click-menu-choice-prompt | 12 failed in 0.21s | 76 passed in 0.56s | 88 passed in 0.34s | 2434 passed, 24 skipped, 31000 deselected, 1 xfailed in 6.68s | PASS |
| click-daterange-type | 13 failed in 0.31s | 71 passed in 0.35s | 84 passed in 0.22s | 2434 passed, 24 skipped, 31000 deselected, 1 xfailed in 7.06s | PASS |

Per-phase logs (one file per task per phase) are in this directory: `<slug>__nop-feature.log`, `<slug>__nop-regression.log`, `<slug>__apply-solution.log`, `<slug>__oracle-tests.log`, `<slug>__oracle-full-suite.log`.
