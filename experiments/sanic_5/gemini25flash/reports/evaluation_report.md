# Evaluation report

Case: sanic_5_gemini25flash_full_c4_40_v1
Model: gemini-2.5-flash

## Condition summary

- C0 at t0p7: passed / none. The patch was applicable and the selected tests passed.
- C1 at t0p0: passed / none. The patch was applicable and the selected tests passed.
- C2 at t0p7: passed / none. The patch was applicable and the selected tests passed.
- C3 at t0p0: failed / failed_tests. The patch was applicable, but the selected tests still failed.
- C4 at t0p0: passed / none. The patch was applicable and the selected tests passed.

## Temperature comparison

C0:
- t0p0, round 1: failed / failed_tests
- t0p7, round 1: passed / none

C1:
- t0p0, round 1: passed / none
- t0p7, round 1: failed / failed_tests

C2:
- t0p0, round 1: failed / failed_tests
- t0p7, round 1: passed / none

C3:
- t0p0, round 1: failed / failed_tests
- t0p7, round 1: failed / failed_tests

C4:
- t0p0, round 1: failed / patch_not_applicable
- t0p0, round 2: passed / none
- t0p7, round 1: passed / none

## Code quality fields

The CSV files include pylint message counts, dedicated smell-scan counts, maximum cyclomatic complexity, mean cyclomatic complexity, and maintainability index before and after a patch when the patch was applicable.
