from runner import extract_patch
TARGET = "black.py"
raw_with_index = """diff --git a/black.py b/black.py
index 0000000..1111111 100644
--- a/black.py
+++ b/black.py
@@ -1,2 +1,2 @@
-a = 1
+a = 2
"""
p = extract_patch(raw_with_index)
assert "diff --git a/black.py b/black.py" in p
assert "+++ b/black.py" in p
print("parser_selftest_ok")
