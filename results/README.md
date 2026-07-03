# Results

Merged results from all experiments.

## Files

| File | Rows | Description |
|------|------|-------------|
| `all_runs.csv` | 697 | Every individual round across all bug × model combinations |
| `all_conditions.csv` | 230 | Best result per condition per experiment (derived from results_by_condition.csv) |

The individual per-experiment CSV files live in `experiments/<bug>/<model>/reports/`.

## Quick summary (thesis findings)

Functional plausibility (patch passes selected test) by condition across all C0–C3 runs (n=159 per condition) and C4 runs (n=156):

| Condition | Patch Applicable | Functionally Plausible | Notes |
|-----------|-----------------|------------------------|-------|
| C0 (code-only) | 60.4% | 0.6% | Baseline |
| C1 (static) | 57.9% | 2.5% | p=0.068 vs C0 |
| C2 (runtime) | 44.0% | **11.9%** | p<0.001 vs C0 |
| C3 (static+runtime) | 44.0% | 11.9% | p=1.000 vs C2 (no gain) |
| C4 (agentic) | **66.7%** | **39.7%** | p<0.001 vs C0, Cohen's h=1.205 |

Key result: adding static evidence to runtime evidence (C3 vs C2) produced **no improvement** — more context is not automatically better when evidence sources point in different directions.

## Column reference

See `experiments/README.md` for the full column description of each CSV.

## Loading in Python

```python
import pandas as pd

runs = pd.read_csv("results/all_runs.csv")
# filter to passing runs
passed = runs[runs["validation_status"] == "passed"]
print(f"Passed: {len(passed)} / {len(runs)}")

# plausibility rate by condition
rate = runs.groupby("condition").apply(
    lambda df: (df["validation_status"] == "passed").mean()
).round(3)
print(rate)
```
