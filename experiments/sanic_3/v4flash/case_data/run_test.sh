#!/usr/bin/env bash
set +e
cat > /tmp/test_sanic3_selected.py <<'PY'
from sanic import Sanic
from sanic.response import text


def test_routes_with_host_url_for_external():
    app = Sanic("test_sanic3_host", configure_logging=False)

    @app.get("/hello", host="example.com")
    async def handler(request):
        return text("ok")

    last_error = None
    for name in ("handler", "test_sanic3_host.handler"):
        try:
            built = app.url_for(name, _scheme="http", _external=True)
            break
        except Exception as exc:
            last_error = exc
    else:
        raise last_error

    assert built == "http://example.com/hello"
PY
PYTHONPATH="$PWD:${PYTHONPATH:-}" pytest -q /tmp/test_sanic3_selected.py
