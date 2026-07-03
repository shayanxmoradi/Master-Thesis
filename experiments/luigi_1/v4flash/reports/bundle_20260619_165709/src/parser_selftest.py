from runner import extract_patch
TARGET = "luigi/server.py"
raw_with_index = """diff --git a/luigi/server.py b/luigi/server.py
index 0000000..1111111 100644
--- a/luigi/server.py
+++ b/luigi/server.py
@@ -1,2 +1,2 @@
-a = 1
+a = 2
"""
p = extract_patch(raw_with_index)
assert "diff --git a/luigi/server.py b/luigi/server.py" in p
assert "+++ b/luigi/server.py" in p
print("parser_selftest_ok")
