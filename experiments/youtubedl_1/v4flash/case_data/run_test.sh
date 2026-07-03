#!/usr/bin/env bash
set +e
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD:${PYTHONPATH:-}"
export HOME="/tmp/youtubedl1_home_$$"
export XDG_CACHE_HOME="/tmp/youtubedl1_xdg_$$"
mkdir -p "$HOME" "$XDG_CACHE_HOME"
cat > /tmp/test_youtubedl1_selected.py <<'PYTEST'
from youtube_dl.utils import match_str

info_false = {"is_live": False}
info_true = {"is_live": True}
info_missing = {}

assert match_str("is_live", info_true) is True
assert match_str("!is_live", info_true) is False
assert match_str("is_live", info_false) is False
assert match_str("!is_live", info_false) is True
assert match_str("is_live", info_missing) is False
assert match_str("!is_live", info_missing) is True
PYTEST
python /tmp/test_youtubedl1_selected.py
code=$?
rm -rf "$HOME" "$XDG_CACHE_HOME"
exit $code
