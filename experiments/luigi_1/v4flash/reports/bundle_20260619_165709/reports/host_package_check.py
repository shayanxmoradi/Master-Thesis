import importlib, sys
mods = ["openai", "fastmcp", "httpx", "pandas", "openpyxl"]
missing = []
for m in mods:
    try:
        importlib.import_module(m)
        print("host_ok", m)
    except Exception:
        print("host_missing", m)
        missing.append(m)
sys.exit(1 if missing else 0)
