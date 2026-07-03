#!/usr/bin/env bash
set +e
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD:$PWD/tqdm/build/lib:${PYTHONPATH:-}"
export HOME="/tmp/tqdm1_home_$$"
export XDG_CACHE_HOME="/tmp/tqdm1_xdg_$$"
mkdir -p "$HOME" "$XDG_CACHE_HOME"
cat > /tmp/test_tqdm1_selected.py <<'PYTEST'
from tqdm.contrib import tenumerate

items = ["a", "b", "c"]
observed = list(tenumerate(items, start=5, disable=True))
expected = [(5, "a"), (6, "b"), (7, "c")]
assert observed == expected, "tenumerate must pass start to enumerate, not to tqdm_class"
PYTEST
python /tmp/test_tqdm1_selected.py
code=$?
rm -rf "$HOME" "$XDG_CACHE_HOME"
exit $code
