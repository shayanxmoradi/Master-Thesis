# Evaluation report

Case: sanic_5_gpt41nano_full_c4_40_v1
Model: gpt-4.1-nano

## Condition summary

- C0 at t0p0: failed / failed_tests. The patch was applicable, but the selected tests still failed.
- C1 at t0p0: failed / failed_tests. The patch was applicable, but the selected tests still failed.
- C2 at t0p0: failed / patch_not_applicable. The patch syntax was valid, but git could not apply it to the target source tree.
- C3 at t0p0: failed / patch_not_applicable. The patch syntax was valid, but git could not apply it to the target source tree.
- C4 at t0p0: failed / patch_not_applicable. The patch syntax was valid, but git could not apply it to the target source tree.

## Temperature comparison

C0:
- t0p0, round 1: failed / failed_tests
- t0p7, round 1: failed / failed_tests

C1:
- t0p0, round 1: failed / failed_tests
- t0p7, round 1: failed / failed_tests

C2:
- t0p0, round 1: failed / patch_not_applicable
- t0p7, round 1: failed / patch_not_applicable

C3:
- t0p0, round 1: failed / patch_not_applicable
- t0p7, round 1: failed / patch_not_applicable

C4:
- t0p0, round 1: failed / patch_not_applicable
- t0p0, round 2: failed / patch_not_applicable
- t0p7, round 1: failed / patch_not_applicable
- t0p7, round 2: failed / patch_not_applicable

## Code quality fields

The CSV files include pylint message counts, dedicated smell-scan counts, maximum cyclomatic complexity, mean cyclomatic complexity, and maintainability index before and after a patch when the patch was applicable.
