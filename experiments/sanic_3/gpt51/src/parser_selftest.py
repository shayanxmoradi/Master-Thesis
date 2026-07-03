from runner import normalize_patch_text

TARGET = "sanic/app.py"

raw_with_index = """diff --git a/sanic/app.py b/sanic/app.py
index abdd36f..d12dc59 100644
--- a/sanic/app.py
+++ b/sanic/app.py
@@ -862,7 +862,7 @@ class Sanic:
-            netloc = self.config.get("SERVER_NAME", "")
+            netloc = host or self.config.get("SERVER_NAME", "")
"""

p = normalize_patch_text(raw_with_index)
assert "diff --git a/sanic/app.py b/sanic/app.py" in p
assert "+++ b/sanic/app.py" in p
print("parser_selftest_ok")
