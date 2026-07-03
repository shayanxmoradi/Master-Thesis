# Experiments

This directory contains one folder per bug-case × model combination. Each folder is a **self-contained experiment package** that includes configuration, collected evidence, run outputs, and result reports.

## Directory layout

```
experiments/
├── <bug_project>_<bug_id>/        ← one directory per bug case
│   ├── <model>/                   ← one sub-directory per model
│   │   ├── config/
│   │   │   └── run_config.json    ← full experiment configuration
│   │   ├── evidence/              ← static & runtime evidence (collected before runs)
│   │   │   ├── target_source.py   ← snapshot of the buggy source file
│   │   │   ├── static_before.json ← Pylint + code-smell summary
│   │   │   ├── runtime_before.txt ← failing test output / stack trace
│   │   │   ├── pylint_before_raw.txt
│   │   │   ├── radon_cc_before_raw.txt
│   │   │   ├── radon_mi_before_raw.txt
│   │   │   ├── lizard_before_raw.txt
│   │   │   ├── selected_tests.py  ← test file used for validation
│   │   │   ├── test_commands.txt  ← commands executed inside Docker
│   │   │   ├── case_metadata.json ← commit hashes, project info
│   │   │   └── precheck_summary.json
│   │   ├── case_data/
│   │   │   ├── bug.info           ← BugsInPy bug metadata
│   │   │   └── run_test.sh        ← test runner script
│   │   ├── reports/
│   │   │   ├── results_by_run.csv     ← outcome + metrics for every round
│   │   │   ├── results_by_condition.csv ← best outcome per condition
│   │   │   ├── results_by_run.json    ← same data as JSON
│   │   │   └── evaluation_report.md   ← human-readable summary
│   │   └── runs/
│   │       ├── C0/base/round_1/   ← C0 condition, default temperature, round 1
│   │       │   ├── patch.diff         ← submitted patch
│   │       │   ├── validation_full.txt ← test output + quality metrics
│   │       │   └── status.json        ← outcome summary
│   │       ├── C0/base/round_2/
│   │       ├── C0/base/round_3/
│   │       ├── C1/ C2/ C3/            ← same structure
│   │       └── C4/base/               ← agentic loop (step_*_*.txt files inside)
```

## Bug cases

| Directory | Project | Bug ID | Difficulty | Model Group |
|-----------|---------|--------|------------|-------------|
| `black_1` | black | 1 | Simple | A |
| `black_3` | black | 3 | Medium | A |
| `black_4` | black | 4 | Medium | A |
| `fastapi_2` | fastapi | 2 | Simple | A |
| `fastapi_8` | fastapi | 8 | Medium | A |
| `tornado_1` | tornado | 1 | Simple | A |
| `tornado_2` | tornado | 2 | Medium | A |
| `tornado_6` | tornado | 6 | Hard | B |
| `youtubedl_1` | youtube-dl | 1 | Simple | A |
| `youtubedl_2` | youtube-dl | 2 | Medium | A |
| `youtubedl_9` | youtube-dl | 9 | Hard | B |
| `tqdm_1` | tqdm | 1 | Simple | A |
| `tqdm_2` | tqdm | 2 | Medium | A |
| `thefuck_4` | thefuck | 4 | Medium | B |
| `thefuck_16` | thefuck | 16 | Hard | B |
| `luigi_1` | luigi | 1 | Simple | A |
| `sanic_3` | sanic | 3 | Medium | A |
| `sanic_5` | sanic | 5 | Hard | B |

**Model Group A** (Simple/Medium bugs): `gpt51`, `sonnet45`, `v4flash`  
**Model Group B** (Complex/Hard bugs): `gpt53codex`, `opus48`, `v4pro`

## Model directory names

| Directory name | Model |
|----------------|-------|
| `gpt51` | GPT-5.1 |
| `sonnet45` | Claude Sonnet 4.5 (`claude-sonnet-4-5-20250929`) |
| `v4flash` | DeepSeek V4 Flash |
| `gpt53codex` | GPT-5.3 Codex |
| `opus48` | Claude Opus 4.8 |
| `v4pro` | DeepSeek V4 Pro |
| `gpt41nano` | GPT-4.1 nano (pilot only, not in final thesis) |

## CSV columns (results_by_run.csv)

| Column | Description |
|--------|-------------|
| `case_id` | Unique experiment identifier |
| `project` | BugsInPy project name |
| `bug_id` | Bug number within the project |
| `model` | LLM model name |
| `condition` | Evidence condition: C0, C1, C2, C3, or C4 |
| `temperature_label` | `base` (provider default) or `t<value>` |
| `round_id` | Repetition number (1–3) |
| `validation_status` | `passed`, `not_completed`, or other |
| `failure_type` | `malformed_patch`, `patch_not_applicable`, `failed_tests`, `no_effect_patch`, `no_patch_submitted`, `request_or_pipeline_error` |
| `before_pylint_messages` | Pylint message count before patching |
| `after_pylint_messages` | Pylint message count after patching |
| `before_smell_count` | Code smell count before patching |
| `after_smell_count` | Code smell count after patching |
| `before_cc_max` | Max cyclomatic complexity before patching |
| `after_cc_max` | Max cyclomatic complexity after patching |
| `before_maintainability_index` | Maintainability index before patching |
| `after_maintainability_index` | Maintainability index after patching |
| `interpretation` | Human-readable outcome description |
