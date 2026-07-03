#!/usr/bin/env bash
set +e
pytest tests/shells/test_fish.py::TestFish::test_get_aliases
exit $?
