# Leveraging LLMs with Runtime Evidence to Enhance Code Quality

**Master's Thesis — TU Dortmund University, Department of Computer Science**

| | |
|---|---|
| **Author** | Shayan Moradi |
| **Title** | Leveraging Large Language Models with Runtime Evidence to Enhance Code Quality: A Comparative Study with Static Analysis Tools |
| **Institution** | TU Dortmund University · Faculty of Computer Science · Chair 14 for Software Engineering (AQUA Group) |
| **Examiners** | Prof. Dr. Falk Howar · Dr.-Ing. Joachim Hunker |
| **Advisor** | Florian Zimmer |
| **Date** | July 2026 |

---

## Overview

This repository contains the full source code and experimental results for the master's thesis. The study evaluates how different **evidence conditions** and **LLM repair workflows** affect Automated Program Repair (APR) outcomes across 18 validated Python bugs drawn from 8 BugsInPy benchmark projects.

### What was studied

Five evidence-and-workflow conditions were compared:

| Condition | Description |
|-----------|-------------|
| **C0** | Code-only baseline — buggy source + test, no extra context |
| **C1** | Static evidence — Pylint warnings + code-smell summary |
| **C2** | Runtime evidence — failing test output + stack trace |
| **C3** | Combined static + runtime evidence |
| **C4** | Agentic tool-augmented repair via a bounded MCP feedback loop (up to 10 steps) |

Each condition was repeated **3 times** per bug/model combination to account for LLM stochasticity.

### Key findings

- **C0 (code-only)**: 60.4% patch applicability, 0.6% functional plausibility
- **C1 (static)**: 57.9% applicability, 2.5% plausibility
- **C2 (runtime)**: 44.0% applicability, **11.9%** plausibility
- **C3 (combined)**: 44.0% applicability, 11.9% plausibility (no gain over C2)
- **C4 (agentic)**: **66.7%** applicability, **39.7%** functional plausibility

More context is not automatically better — combining static and runtime evidence (C3) did not improve over runtime evidence alone (Fisher's exact p = 1.000). The C4 agentic loop achieved the strongest results at the cost of ~14× more tokens.

---

## Repository Structure

```
llm-apr-evidence-study/
│
├── README.md                        ← this file
├── requirements-host.txt            ← host-side Python dependencies
├── .gitignore
│
├── pipeline/                        ← reusable evaluation pipeline
│   ├── src/
│   │   ├── runner.py               ← host-side orchestrator (C0–C4 loops)
│   │   └── server.py               ← MCP server (FastMCP, docker exec bridge)
│   ├── scripts/                     ← PowerShell helper scripts
│   └── config/
│       └── run_config.example.json ← annotated example configuration
│
├── experiments/                     ← one folder per bug × model combination
│   ├── black_1/                     ← black formatter, bug #1
│   │   ├── gpt51/                  ← GPT-5.1 run
│   │   ├── sonnet45/               ← Claude Sonnet 4.5 run
│   │   └── v4flash/                ← DeepSeek V4 Flash run
│   ├── black_3/  black_4/
│   ├── fastapi_2/  fastapi_8/
│   ├── tornado_1/  tornado_2/  tornado_6/
│   ├── youtubedl_1/  youtubedl_2/  youtubedl_9/
│   ├── tqdm_1/  tqdm_2/
│   ├── thefuck_4/  thefuck_16/
│   ├── luigi_1/
│   └── sanic_3/  sanic_5/
│
└── results/                         ← merged results across all experiments
    ├── all_runs.csv                 ← every individual round (697 rows)
    ├── all_conditions.csv           ← best result per condition per experiment
    └── README.md
```

Each `experiments/<bug>/<model>/` folder contains:

```
config/run_config.json     ← experiment configuration (bug, model, conditions)
evidence/                  ← static analysis & runtime evidence collected pre-repair
  target_source.py         ← buggy source file snapshot
  static_before.json       ← Pylint + code-smell summary
  runtime_before.txt       ← failing test output
  pylint_before_raw.txt    ← raw Pylint output
  radon_cc_before_raw.txt  ← cyclomatic complexity (Radon)
  radon_mi_before_raw.txt  ← maintainability index (Radon)
  lizard_before_raw.txt    ← Lizard metrics
  selected_tests.py        ← test file used for validation
  test_commands.txt        ← test command(s) executed in Docker
case_data/bug.info         ← BugsInPy metadata
reports/
  results_by_run.csv       ← per-round outcomes with quality metrics
  results_by_condition.csv ← best outcome per condition
  evaluation_report.md     ← human-readable summary
runs/                      ← per-condition, per-round artifacts
  C0/base/round_1/
    patch.diff             ← submitted patch
    validation_full.txt    ← validation log (test output + quality metrics)
    status.json            ← outcome summary
  C1/ C2/ C3/ C4/ ...
```

---

## Models Evaluated

| Model tag | Full model name | Group |
|-----------|----------------|-------|
| `gpt51` | GPT-5.1 | A (Simple/Medium bugs) |
| `sonnet45` | Claude Sonnet 4.5 | A |
| `v4flash` | DeepSeek V4 Flash | A |
| `gpt53codex` | GPT-5.3 Codex | B (Complex/Hard bugs) |
| `opus48` | Claude Opus 4.8 | B |
| `v4pro` | DeepSeek V4 Pro | B |

Group A and Group B models were matched to bug difficulty to avoid conflating model capability with task difficulty.

---

## Bug Cases

18 validated bugs from 8 open-source Python projects (BugsInPy benchmark):

| Project | Bug IDs | Difficulty | Model Group |
|---------|---------|------------|-------------|
| black | 1, 3, 4 | Simple/Medium | A |
| fastapi | 2, 8 | Simple/Medium | A |
| tornado | 1, 2 | Simple/Medium | A |
| tornado | 6 | Complex/Hard | B |
| youtube-dl | 1, 2 | Simple/Medium | A |
| youtube-dl | 9 | Complex/Hard | B |
| tqdm | 1, 2 | Simple/Medium | A |
| thefuck | 4, 16 | Complex/Hard | B |
| luigi | 1 | Simple/Medium | A |
| sanic | 3 | Simple/Medium | A |
| sanic | 5 | Complex/Hard | B |

---

## Pipeline Architecture

The pipeline has two components that run on the host machine and delegate all project-level operations into a sandboxed Docker container:

```
Host machine
├── runner.py          orchestrates model calls and condition loops
│   ├── C0–C3: single prompt → parse diff → submit via MCP
│   └── C4: multi-step loop (read tools + submit_patch, up to 10 steps)
│
└── server.py (FastMCP)  MCP server on http://localhost:8000/mcp
    ├── precheck_bug      verify bug fails / official patch passes
    ├── prepare_case      reset Docker container to buggy commit
    ├── submit_patch      apply diff via git apply inside container
    ├── validate_patch    run selected tests + collect quality metrics
    ├── read_validation   return validation log
    ├── read_project_file read source file from container
    ├── read_evidence_file read pre-collected evidence file
    └── search_project    grep inside container
```

The Docker container holds the project repository pinned at the **buggy commit**. Every `server.py` call uses `docker exec` so the host filesystem is never modified.

---

## Running the Pipeline

### Prerequisites

- Python 3.11+
- Docker (container pre-configured with BugsInPy environment)
- PowerShell 7+ (for the `.ps1` helper scripts, Windows or cross-platform)
- API key for the LLM provider (set as `GAPGPT_API_KEY` environment variable)

### Install host dependencies

```bash
pip install -r requirements-host.txt
```

### Configure an experiment

Copy `pipeline/config/run_config.example.json` and fill in:

```jsonc
{
  "case_id": "my_experiment_id",
  "project": "black",
  "bug_id": 1,
  "model": "gpt-5.1",
  "container_name": "bip_black_1",
  "target_file": "blib2to3/pygram.py",
  "mcp_url": "http://127.0.0.1:8000/mcp",
  "direct_conditions": ["C0", "C1", "C2", "C3"],
  "experiment_repetitions": 3,
  "max_tool_steps": 10
  // ... see run_config.example.json for full schema
}
```

### Run

**Window 1 — start the MCP server:**

```powershell
# from your experiment directory
$env:RUN_CONFIG = ".\config\run_config.json"
python .\src\server.py
```

**Window 2 — run all conditions:**

```powershell
$env:RUN_CONFIG = ".\config\run_config.json"
python .\src\runner.py all
# or step by step:
python .\src\runner.py precheck
python .\src\runner.py direct    # C0–C3
python .\src\runner.py tool      # C4
python .\src\runner.py collect   # aggregate CSVs
python .\src\runner.py bundle    # create ZIP artifact
```

---

## Quality Metrics

Four structural quality indicators were measured **before and after** every patch attempt using tools run inside the Docker container:

| Metric | Tool | Description |
|--------|------|-------------|
| Pylint message count | Pylint | Number of warnings/errors reported |
| Code-smell count | Custom AST scanner | Long functions, many args, bare except, TODO comments, etc. |
| Max cyclomatic complexity | Radon | Highest CC score across all functions in the file |
| Maintainability index | Radon + Lizard | MI score (0–100, higher = more maintainable) |

---

## Citation

If you use this code or data, please cite the thesis:

```
Shayan Moradi. "Leveraging Large Language Models with Runtime Evidence to Enhance
Code Quality: A Comparative Study with Static Analysis Tools."
Master's thesis, TU Dortmund University, Department of Computer Science, 2026.
```

---

## License

MIT License — see [LICENSE](LICENSE)
