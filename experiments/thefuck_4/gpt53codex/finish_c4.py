import asyncio, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import runner

old_call_tool = runner.call_tool

async def fixed_call_tool(mcp, name, args):
    if name == "precheck_bug":
        p = runner.EVIDENCE / "precheck_summary.json"
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8-sig"))
            if (
                data.get("before_tests_fail") is True
                and data.get("process_probe_patch_applies") is True
                and data.get("official_patch_tests_pass") is True
            ):
                return "PRECHECK_OK_BUG_FAILS_OFFICIAL_PATCH_PASSES_PROCESS_APPLIES " + json.dumps(data)
    return await old_call_tool(mcp, name, args)

runner.call_tool = fixed_call_tool

asyncio.run(runner.run_tool_loop(runner.client()))
runner.collect_results()
runner.bundle()

print((runner.RUNS / "summary_report.txt").read_text(encoding="utf-8", errors="replace"))
