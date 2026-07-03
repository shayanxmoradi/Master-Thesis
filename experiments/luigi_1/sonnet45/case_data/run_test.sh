#!/usr/bin/env bash
set +e
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD:${PYTHONPATH:-}"
export HOME="/tmp/luigi1_home_$$"
export XDG_CACHE_HOME="/tmp/luigi1_xdg_$$"
mkdir -p "$HOME" "$XDG_CACHE_HOME"
cat > /tmp/test_luigi1_selected.py <<'PYTEST'
from types import SimpleNamespace
from luigi.server import MetricsHandler

class Collector(object):
    def __init__(self):
        self.configured = False
    def generate_latest(self):
        return b"luigi_metric 1\n"
    def configure_http_handler(self, handler):
        self.configured = True
        handler.set_header("Content-Type", "text/plain")

collector = Collector()
handler = object.__new__(MetricsHandler)
handler._scheduler = SimpleNamespace(_state=SimpleNamespace(_metrics_collector=collector))
writes = []
headers = {}
handler.write = lambda data: writes.append(data)
handler.set_header = lambda name, value: headers.__setitem__(name, value)

MetricsHandler.get(handler)
assert collector.configured is True
assert writes == [b"luigi_metric 1\n"]
assert headers.get("Content-Type") == "text/plain"
PYTEST
python /tmp/test_luigi1_selected.py
code=$?
rm -rf "$HOME" "$XDG_CACHE_HOME"
exit $code
