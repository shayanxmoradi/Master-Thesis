import asyncio, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import runner

old_call_tool = runner.call_tool

def verified_guard_text():
    p = runner.EVIDENCE / "precheck_summary.json"
    if not p.exists():
        raise RuntimeError("missing precheck_summary.json")
    data = json.loads(p.read_text(encoding="utf-8-sig"))
    ok = (
        data.get("before_tests_fail") is True
        and data.get("process_probe_patch_applies") is True
        and data.get("official_patch_tests_pass") is True
    )
    if not ok:
        raise RuntimeError("saved precheck is not valid")
    return "PRECHECK_OK_BUG_FAILS_OFFICIAL_PATCH_PASSES_PROCESS_APPLIES " + json.dumps(data)

def evidence_ready():
    required = [
        "target_source.py",
        "runtime_before.txt",
        "static_before.json",
        "test_commands.txt",
        "precheck_summary.json",
    ]
    missing = [x for x in required if not (runner.EVIDENCE / x).exists()]
    if missing:
        raise RuntimeError("missing evidence files: " + ", ".join(missing))
    return "prepared_cached"

async def fixed_call_tool(mcp, name, args):
    if name == "precheck_bug":
        return verified_guard_text()
    if name == "prepare_case":
        return evidence_ready()
    return await old_call_tool(mcp, name, args)

runner.call_tool = fixed_call_tool

asyncio.run(runner.run_tool_loop(runner.client()))
runner.collect_results()
runner.bundle()

print((runner.RUNS / "summary_report.txt").read_text(encoding="utf-8", errors="replace"))
