#!/usr/bin/env bash
set +e
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD:${PYTHONPATH:-}"
export HOME="/tmp/black4_home_$$"
export XDG_CACHE_HOME="/tmp/black4_xdg_$$"
mkdir -p "$HOME" "$XDG_CACHE_HOME"
cat > /tmp/test_black4_selected.py <<'PYTEST'
from black import EmptyLineTracker, Line, Leaf, token

line = Line()
leaf = Leaf(token.NAME, "x")
leaf.prefix = "\n\n"
line.append(leaf, preformatted=True)

before, after = EmptyLineTracker().maybe_empty_lines(line)
assert before == 0, "Black inserted empty lines before the first line"
assert after == 0
PYTEST
python /tmp/test_black4_selected.py
code=$?
rm -rf "$HOME" "$XDG_CACHE_HOME"
exit $code
