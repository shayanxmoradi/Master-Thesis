Sanic bug 5 full C0-C4 package for gpt-4.1-nano.

This package is a clean rerun package. Previous run artifacts were removed to avoid mixing results.

Case: sanic bug 5
Target file: sanic/log.py
Selected test: tests/test_logging.py::test_logging_modified_root_logger_config
Model: gpt-4.1-nano
Provider base URL: GapGPT-compatible OpenAI endpoint from config/run_config.json

Run rule:
Run scripts/prepare_session.ps1 at the start of every PowerShell window before server, model test, or full run.

Design:
C0 code only
C1 code plus static evidence
C2 code plus runtime evidence
C3 code plus static and runtime evidence
C4 tool-based validation-feedback loop

Temperatures:
C0-C3: 0.0 and 0.7
C4: 0.0 and 0.7

Maximum planned model calls:
Direct calls: 8
C4 calls: 40
Total repair calls: 48
Model-test preflight calls: 2
