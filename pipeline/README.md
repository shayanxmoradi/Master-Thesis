# Pipeline

This directory contains the **reusable evaluation pipeline** used across all experiments in the thesis. Every bug-case experiment is a self-contained directory that references this same code through its own copy of `src/runner.py` and `src/server.py`.

## Files

```
pipeline/
├── src/
│   ├── runner.py          ← host-side orchestrator
│   └── server.py          ← MCP server (FastMCP)
├── scripts/               ← PowerShell helper scripts
│   ├── run_all.ps1        ← run the full pipeline end-to-end
│   ├── run_direct.ps1     ← run C0–C3 direct conditions only
│   ├── run_tool_loop.ps1  ← run C4 agentic loop only
│   ├── start_server.ps1   ← start the MCP server
│   ├── stop_server.ps1    ← stop the MCP server
│   ├── precheck_bug.ps1   ← run precheck gate only
│   ├── prepare_session.ps1← install host deps and verify environment
│   ├── create_case.ps1    ← scaffold a new experiment case
│   └── make_bundle.ps1    ← create reproducibility ZIP
└── config/
    └── run_config.example.json  ← annotated configuration schema
```

## runner.py

The host-side orchestrator. Reads `config/run_config.json` and drives the LLM calls.

**Actions** (passed as CLI argument):

| Action | Description |
|--------|-------------|
| `precheck` | Verify the Docker container is ready: bug fails, official patch passes |
| `direct` | Run conditions C0–C3 (one prompt per condition × 3 repetitions) |
| `tool` | Run condition C4 (agentic multi-step loop × 3 repetitions) |
| `collect` | Aggregate run results into `reports/results_by_run.csv` and `.json` |
| `bundle` | Package all artifacts into a timestamped ZIP |
| `all` | Run `direct` + `tool` + `collect` + `bundle` in sequence |

**Environment variables:**

- `RUN_CONFIG` — path to `run_config.json` (defaults to `../config/run_config.json`)
- `GAPGPT_API_KEY` — LLM provider API key

## server.py

MCP server built with [FastMCP](https://github.com/jlowin/fastmcp). Listens on `http://127.0.0.1:8000/mcp` and exposes tools that runner.py and the LLM (in C4) can call. All project operations are delegated into the Docker container via `docker exec`.

**Tools exposed:**

| Tool | Description |
|------|-------------|
| `precheck_bug` | Verify bug fails / official patch passes; returns `PRECHECK_OK_*` or error |
| `prepare_case` | Reset container to buggy commit; returns `prepared` on success |
| `submit_patch` | Apply a unified diff via `git apply` inside the container |
| `validate_patch` | Run selected tests + collect before/after quality metrics |
| `read_validation` | Return the full validation log for a completed run |
| `read_project_file` | Read a source file from inside the container |
| `read_evidence_file` | Read a pre-collected evidence file from `evidence/` |
| `search_project` | `grep` inside the container |
| `run_safe_command` | Run a whitelisted shell command inside the container |

## config/run_config.example.json

See inline comments in that file for the full schema. Key fields:

```jsonc
{
  "case_id": "unique run identifier",
  "project": "black",              // BugsInPy project name
  "bug_id": 1,
  "model": "gpt-5.1",
  "container_name": "bip_black_1", // Docker container name
  "target_file": "src/foo.py",     // file the patch must target
  "mcp_url": "http://127.0.0.1:8000/mcp",
  "direct_conditions": ["C0","C1","C2","C3"],
  "experiment_repetitions": 3,
  "max_tool_steps": 10,            // C4 step budget
  "evidence_limits": { ... }       // token limits per evidence type
}
```
