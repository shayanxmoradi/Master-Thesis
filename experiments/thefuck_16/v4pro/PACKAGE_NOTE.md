# validation_pipeline_thefuck16_deepseekv4pro_complex_v2

Case: thefuck bug 16
Difficulty: hard
Target files: thefuck/shells/bash.py; thefuck/shells/zsh.py; thefuck/shells/fish.py; thefuck/types.py
Selected tests: tests/shells/test_bash.py::TestBash::test_app_alias_variables_correctly_set and tests/shells/test_zsh.py::TestZsh::test_app_alias_variables_correctly_set
Model: deepseek-v4-pro
Design: C0-C3 each 3 repetitions; C4 has 3 repetitions with max 10 tool steps; no explicit temperature parameter.


V2 fix: selected-test execution now refreshes the editable install for each validation copy and avoids sourcing /root/.bashrc. This prevents the pytest tests.conftest import-mismatch that made the official patch fail before model calls.
