import json
import os
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ["RUN_CONFIG"] = str(ROOT / "config" / "run_config.json")

fastmcp = types.ModuleType("fastmcp")
class DummyFastMCP:
    def __init__(self, *args, **kwargs):
        pass
    def tool(self, fn=None, *args, **kwargs):
        if fn is None:
            return lambda f: f
        return fn
class DummyClient:
    def __init__(self, *args, **kwargs):
        pass
fastmcp.FastMCP = DummyFastMCP
fastmcp.Client = DummyClient
sys.modules["fastmcp"] = fastmcp

openai = types.ModuleType("openai")
class DummyOpenAI:
    def __init__(self, *args, **kwargs):
        pass
openai.OpenAI = DummyOpenAI
sys.modules["openai"] = openai

import runner
import server

TARGET = "thefuck/shells/bash.py"

def require(cond, msg):
    if not cond:
        raise SystemExit(msg)

def check_patch_text(name, text):
    extracted = runner.extract_patch(text)
    normalized, report = server.normalize_unified_diff(extracted)
    require(f"diff --git a/{TARGET} b/{TARGET}" in extracted, name + " missing diff header")
    require("@@" in extracted, name + " missing hunk")
    require("no_unified_diff_found" not in report.get("errors", []), name + " no unified diff")
    require("no_hunks_found" not in report.get("errors", []), name + " no hunks")
    require("no_file_headers_found" not in report.get("errors", []), name + " no file headers")
    require(TARGET in report.get("files", []), name + " wrong target file")
    require("\\n" not in normalized[:200], name + " contains literal escaped newline near head")
    return extracted, normalized, report

raw_with_index = """diff --git a/thefuck/shells/bash.py b/thefuck/shells/bash.py
index 1111111..2222222 100644
--- a/thefuck/shells/bash.py
+++ b/thefuck/shells/bash.py
@@ -1,3 +1,4 @@
 from thefuck.conf import settings
+EXAMPLE_FLAG = True
 from .generic import Generic
"""
extracted, normalized, report = check_patch_text("raw_with_index", raw_with_index)
require("index 1111111" in extracted, "runner did not preserve index line during extraction")
require("index 1111111" not in normalized, "server should drop index line before git apply")

json_wrapped = json.dumps({
    "action": "tool",
    "tool": "submit_patch",
    "arguments": {
        "patch_text": raw_with_index.replace("\n", "\\n")
    }
})
extracted, normalized, report = check_patch_text("json_wrapped_literal_newlines", json_wrapped)
require("\\n" not in extracted[:200], "runner did not decode literal newlines")

malformed_hunk = """diff --git a/thefuck/shells/bash.py b/thefuck/shells/bash.py
--- a/thefuck/shells/bash.py
+++ b/thefuck/shells/bash.py
@@
 from thefuck.conf import settings
+EXAMPLE_FLAG = True
 from .generic import Generic
"""
extracted, normalized, report = check_patch_text("malformed_hunk_for_reanchor", malformed_hunk)
require(report.get("errors") == [], "malformed hunk should not be rejected before reanchor")

wrong_path = """diff --git a/wrong.py b/wrong.py
--- a/wrong.py
+++ b/wrong.py
@@ -1,1 +1,1 @@
-old
+new
"""
_, report = server.normalize_unified_diff(wrong_path)
require(any(str(e).startswith("file_not_allowed") for e in report.get("errors", [])), "wrong target path not rejected")

print("parser_selftest_ok")
print("checked: json patch_text, literal newlines, index lines, malformed hunk support, target path guard")
