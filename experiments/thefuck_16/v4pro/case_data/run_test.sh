#!/usr/bin/env bash
set +e
pytest tests/shells/test_bash.py::TestBash::test_app_alias_variables_correctly_set
code_bash=$?
pytest tests/shells/test_zsh.py::TestZsh::test_app_alias_variables_correctly_set
code_zsh=$?
if [ "$code_bash" -ne 0 ] || [ "$code_zsh" -ne 0 ]; then
  exit 1
fi
exit 0
