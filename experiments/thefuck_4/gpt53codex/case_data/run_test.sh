#!/usr/bin/env bash
set +e
rm -rf "$HOME/.cache/thefuck" /root/.cache/thefuck 2>/dev/null || true
cat > /tmp/test_thefuck4_selected.py <<'PYTEST'
from unittest.mock import Mock, patch
from thefuck.shells.fish import _get_aliases


def test_fish_alias_equal_and_invalid_output():
    proc = Mock()
    proc.stdout.read.return_value = b"alias fish_key_reader /usr/bin/fish_key_reader\nalias g git\nalias alias_with_equal_sign=echo\ninvalid_alias\n"
    with patch("thefuck.shells.fish.Popen", return_value=proc):
        aliases = _get_aliases(set())
    assert aliases["fish_key_reader"] == "/usr/bin/fish_key_reader"
    assert aliases["g"] == "git"
    assert aliases["alias_with_equal_sign"] == "echo"
    assert "invalid_alias" not in aliases
PYTEST
PYTHONPATH="$PWD:${PYTHONPATH:-}" pytest -q /tmp/test_thefuck4_selected.py
exit $?
