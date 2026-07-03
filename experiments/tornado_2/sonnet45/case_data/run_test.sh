#!/usr/bin/env bash
set +e
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD:${PYTHONPATH:-}"
export HOME="/tmp/tornado2_home_$$"
export XDG_CACHE_HOME="/tmp/tornado2_xdg_$$"
mkdir -p "$HOME" "$XDG_CACHE_HOME"
cat > /tmp/test_tornado2_selected.py <<'PYTEST'
from tornado.http1connection import HTTP1Connection
from tornado import httputil
from tornado.concurrent import Future

class Stream:
    max_buffer_size = 1048576
    def __init__(self):
        self.data = []
    def closed(self):
        return False
    def write(self, data):
        self.data.append(data)
        return Future()
    def set_close_callback(self, callback):
        self.close_callback = callback
    def set_nodelay(self, value):
        self.nodelay = value

stream = Stream()
conn = HTTP1Connection(stream, True)
headers = httputil.HTTPHeaders({"Transfer-Encoding": "chunked"})
start = httputil.RequestStartLine("PUT", "/target", "HTTP/1.1")
conn.write_headers(start, headers)
assert conn._chunking_output is True, "chunked PUT requests must use chunked output framing"
assert headers.get("Transfer-Encoding") == "chunked"
PYTEST
python /tmp/test_tornado2_selected.py
code=$?
rm -rf "$HOME" "$XDG_CACHE_HOME"
exit $code
