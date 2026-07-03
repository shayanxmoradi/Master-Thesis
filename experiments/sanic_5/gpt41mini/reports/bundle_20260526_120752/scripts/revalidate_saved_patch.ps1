$ErrorActionPreference = "Stop"

$env:RUN_CONFIG = "$PWD\config\run_config.json"

$PatchFile = "$PWD\seed_gpt53codex_C3_patch_from_previous_run.diff"
if (!(Test-Path $PatchFile)) {
    $PatchFile = "$PWD\runs\C3\t0p0\round_1\patch.diff"
}
if (!(Test-Path $PatchFile)) {
    throw "No saved patch found. Expected seed_gpt53codex_C3_patch_from_previous_run.diff or runs\C3\t0p0\round_1\patch.diff"
}

$py = @'
import asyncio, json, sys
from pathlib import Path
from runner import MCPClient, MCP_URL, call_tool, save_text, save_json, RUNS

patch_path = Path(sys.argv[1])
patch_text = patch_path.read_text(encoding="utf-8", errors="replace")
cond = "C3"
tl = "t0p0"
rnd = 1
out = RUNS / cond / tl / f"round_{rnd}"
out.mkdir(parents=True, exist_ok=True)

async def main():
    async with MCPClient(MCP_URL) as mcp:
        guard = await call_tool(mcp, "precheck_bug", {})
        print("precheck=" + guard[:1000])
        if not str(guard).strip().startswith("PRECHECK_OK_BUG_FAILS_OFFICIAL_PATCH_PASSES_PROCESS_APPLIES"):
            raise RuntimeError("precheck failed: " + guard[:1000])
        prep = await call_tool(mcp, "prepare_case", {})
        print("prepare=" + prep[:200])
        if not str(prep).strip().startswith("prepared"):
            raise RuntimeError("prepare_case failed: " + prep[:500])
        save_text(out / "patch.diff", patch_text)
        await call_tool(mcp, "submit_patch", {"condition": cond, "temperature_label": tl, "round_id": rnd, "patch_text": patch_text})
        resp = await call_tool(mcp, "validate_patch", {"condition": cond, "temperature_label": tl, "round_id": rnd})
        save_text(out / "validation_response.json", resp)
        full = await call_tool(mcp, "read_validation", {"condition": cond, "temperature_label": tl, "round_id": rnd})
        save_text(out / "validation_full.txt", full)
        save_json(out / "status.json", {"done": "VALIDATION_STATUS=" in full, "condition": cond, "temperature": 0.0, "temperature_label": tl, "status": "revalidated_saved_patch", "manual_edit": "none", "patch_source": str(patch_path)})
        print(full.splitlines()[-8:])
        print("revalidate_done")

asyncio.run(main())
'@

Set-Content -Path ".\_revalidate_saved_patch.py" -Value $py -Encoding UTF8
python .\_revalidate_saved_patch.py $PatchFile
