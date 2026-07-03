
from fastmcp import FastMCP
from pathlib import Path
import json, os, re, subprocess, shutil
mcp = FastMCP("validation-pipeline")
BASE = Path(__file__).resolve().parents[1]
CFG = json.loads(Path(os.environ.get("RUN_CONFIG", BASE / "config" / "run_config.json")).read_text(encoding="utf-8-sig"))
RUNS, EVIDENCE, WORK = BASE / "runs", BASE / "evidence", BASE / "work"
CONTAINER, CASE_ID, MODEL, TARGET_FILE, PROJECT_DIR = CFG["container_name"], CFG["case_id"], CFG["model"], CFG["target_file"], CFG["project_dir"]
TARGET_FILES = CFG.get("target_files") or [TARGET_FILE]
FIXED_COMMIT = CFG.get("fixed_commit_id", "")
OFFICIAL_PATCH_URL = CFG.get("official_patch_url", "")
OFFICIAL_PATCH_LOCAL = CFG.get("official_patch_local", "")
PROJECT_READY = False

def host_run(cmd, timeout=300):
    p = subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    return p.stdout + f"\nEXIT_CODE={p.returncode}\n"

def docker(cmd, timeout=300):
    return host_run(["docker", "exec", CONTAINER, "/bin/bash", "-lc", cmd], timeout=timeout)

def safe_docker(cmd, timeout=300):
    try:
        return docker(cmd, timeout=timeout)
    except Exception as e:
        return f"ERROR: {type(e).__name__}: {e}\nEXIT_CODE=999\n"

def quote(x):
    return "'" + str(x).replace("'", "'\"'\"'") + "'"

def strip_exit(text):
    return re.sub(r"\nEXIT_CODE=\d+\s*$", "", str(text), flags=re.S)

def parse_test_codes(text):
    return [int(x) for x in re.findall(r"TEST_EXIT_CODE_\d+=(\d+)", str(text))]

def run_selected_tests(project_dir):
    reps = int(CFG.get("test_repetitions", 1))
    case_safe = re.sub(r"[^A-Za-z0-9_.-]", "_", CASE_ID)
    parts = [
        "set +e",
        # Thefuck has a tests.conftest import-mismatch problem when validation
        # copies are tested away from the editable-install path. Reinstall the
        # current validation copy before every selected-test run so pytest loads
        # the code and tests from the same project directory.
        "export PY_IGNORE_IMPORTMISMATCH=1",
        "export PYTHONPATH=\"$PWD:${PYTHONPATH:-}\"",
        "find . -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true",
        f"python -m pip install -e . >/tmp/{case_safe}_editable_install.log 2>&1 || true",
    ]
    idx = 0
    for rep in range(1, reps + 1):
        for cmd in CFG["test_commands"]:
            safe = cmd.replace('"', '\"')
            parts += [
                f'echo "TEST_COMMAND_{idx}={safe}"',
                cmd,
                f'echo "TEST_EXIT_CODE_{idx}=$?"'
            ]
            idx += 1
    joined = " ; ".join(parts)
    return safe_docker(f"cd {quote(project_dir)} && source /home/env/bin/activate >/dev/null 2>&1 || true; {joined}", timeout=1200)

def parse_pylint_count(text):
    try:
        data = json.loads(strip_exit(text))
        return len(data) if isinstance(data, list) else ""
    except Exception:
        return ""

def parse_radon_cc(text):
    try:
        data, vals = json.loads(strip_exit(text)), []
        for items in data.values():
            if isinstance(items, list):
                vals += [item["complexity"] for item in items if isinstance(item, dict) and "complexity" in item]
        return {"max": max(vals), "mean": round(sum(vals)/len(vals),3), "count": len(vals)} if vals else {"max":"","mean":"","count":0}
    except Exception:
        return {"max":"","mean":"","count":""}

def parse_radon_mi(text):
    try:
        data, vals = json.loads(strip_exit(text)), []
        for item in data.values():
            if isinstance(item, dict) and "mi" in item: vals.append(item["mi"])
            elif isinstance(item, (int,float)): vals.append(item)
        return round(sum(vals)/len(vals),3) if vals else ""
    except Exception:
        return ""

def parse_smell_count(text):
    try:
        data = json.loads(strip_exit(text))
        return data.get("count", "")
    except Exception:
        return ""

def smell_scan(project_dir):
    rules = CFG.get("code_smell_rules", {})
    script = r"""cat > /tmp/case_smell_scan.py <<'PY'
import ast, json, re, sys
from pathlib import Path

path = Path(sys.argv[1])
long_limit = int(sys.argv[2])
arg_limit = int(sys.argv[3])
ret_limit = int(sys.argv[4])
branch_limit = int(sys.argv[5])

items = []
try:
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    tree = ast.parse(text)
except Exception as exc:
    print(json.dumps({"count": 1, "items": [{"type": "parse_error", "line": 1, "detail": str(exc)}]}, indent=2))
    raise SystemExit(0)

for node in ast.walk(tree):
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        end = getattr(node, "end_lineno", node.lineno)
        length = end - node.lineno + 1
        args = len(node.args.args) + len(node.args.kwonlyargs)
        returns = sum(isinstance(x, ast.Return) for x in ast.walk(node))
        branches = sum(isinstance(x, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.ExceptHandler, ast.With, ast.AsyncWith, ast.BoolOp)) for x in ast.walk(node))
        if length > long_limit:
            items.append({"type": "long_function", "line": node.lineno, "name": node.name, "value": length, "limit": long_limit})
        if args > arg_limit:
            items.append({"type": "many_arguments", "line": node.lineno, "name": node.name, "value": args, "limit": arg_limit})
        if returns > ret_limit:
            items.append({"type": "many_returns", "line": node.lineno, "name": node.name, "value": returns, "limit": ret_limit})
        if branches > branch_limit:
            items.append({"type": "many_branches", "line": node.lineno, "name": node.name, "value": branches, "limit": branch_limit})

    if isinstance(node, ast.ExceptHandler):
        if node.type is None:
            items.append({"type": "bare_except", "line": node.lineno, "detail": "bare except"})
        elif isinstance(node.type, ast.Name) and node.type.id in ("Exception", "BaseException"):
            items.append({"type": "broad_except", "line": node.lineno, "detail": node.type.id})

    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
        items.append({"type": "print_statement", "line": getattr(node, "lineno", 1), "detail": "print call"})

for i, line in enumerate(lines, 1):
    if re.search(r"\b(TODO|FIXME|HACK)\b", line, re.I):
        items.append({"type": "todo_fixme", "line": i, "detail": line.strip()[:120]})

print(json.dumps({"count": len(items), "items": items[:200]}, indent=2))
PY
"""
    cmd = (
        f"cd {quote(project_dir)} && " + script +
        "python /tmp/case_smell_scan.py " +
        quote(TARGET_FILE) + " " +
        quote(rules.get("long_function_lines", 80)) + " " +
        quote(rules.get("many_arguments", 6)) + " " +
        quote(rules.get("many_returns", 6)) + " " +
        quote(rules.get("many_branches", 12)) +
        " || true"
    )
    return safe_docker(cmd, 300)

def collect_static_metrics(project_dir, label):
    checks = CFG.get("quality_checks", {})
    pylint = safe_docker(f"cd {quote(project_dir)} && python -m pylint {quote(TARGET_FILE)} --output-format=json || true", 300) if checks.get("pylint", True) else "[]\nEXIT_CODE=0\n"
    cc_raw = safe_docker(f"cd {quote(project_dir)} && radon cc -j {quote(TARGET_FILE)} || true", 300) if checks.get("cyclomatic_complexity", True) else "{}\nEXIT_CODE=0\n"
    mi_raw = safe_docker(f"cd {quote(project_dir)} && radon mi -j {quote(TARGET_FILE)} || true", 300) if checks.get("maintainability_index", True) else "{}\nEXIT_CODE=0\n"
    lizard = safe_docker(f"cd {quote(project_dir)} && lizard {quote(TARGET_FILE)} || true", 300) if checks.get("lizard", True) else "\nEXIT_CODE=0\n"
    smell_raw = smell_scan(project_dir) if checks.get("code_smell_scan", True) else '{"count": ""}\nEXIT_CODE=0\n'
    cc = parse_radon_cc(cc_raw)
    return {
        f"{label}_pylint_messages": parse_pylint_count(pylint),
        f"{label}_smell_count": parse_smell_count(smell_raw),
        f"{label}_cc_max": cc["max"],
        f"{label}_cc_mean": cc["mean"],
        f"{label}_cc_blocks": cc["count"],
        f"{label}_maintainability_index": parse_radon_mi(mi_raw),
        f"{label}_pylint_raw": pylint,
        f"{label}_smell_raw": smell_raw,
        f"{label}_radon_cc_raw": cc_raw,
        f"{label}_radon_mi_raw": mi_raw,
        f"{label}_lizard_raw": lizard,
    }

def ensure_project():
    global PROJECT_READY
    WORK.mkdir(parents=True, exist_ok=True)
    ok = docker(f"test -d {quote(PROJECT_DIR + '/.git')} && echo YES || echo NO", 60)
    if PROJECT_READY and "YES" in ok:
        return

    work_dir = f"/home/workspace/validation_case/{CASE_ID}"
    bug_dir = f"/home/BugsInPy_full/projects/{CFG['project']}/bugs/{CFG['bug_id']}"
    project_name = str(CFG["project"])

    checkout = safe_docker(
        f"rm -rf {quote(work_dir)} && mkdir -p {quote(work_dir)} && "
        f"/home/BugsInPy_full/framework/bin/bugsinpy-checkout -p {quote(project_name)} -i {quote(CFG['bug_id'])} -v 0 -w {quote(work_dir)}",
        timeout=1200,
    )
    (EVIDENCE / "bugsinpy_checkout_log.txt").parent.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "bugsinpy_checkout_log.txt").write_text(checkout, encoding="utf-8", errors="replace")

    exists = docker(f"test -d {quote(PROJECT_DIR + '/.git')} && echo YES || echo NO", 60)
    if "YES" not in exists:
        raise RuntimeError("BugsInPy checkout did not create expected project directory: " + PROJECT_DIR + "\n" + checkout[:4000])

    for rel in CFG.get("test_files", []):
        docker(f"mkdir -p {quote(PROJECT_DIR + '/' + os.path.dirname(rel))}", 60)
        docker(f"if [ -f {quote(bug_dir + '/' + rel)} ]; then cp {quote(bug_dir + '/' + rel)} {quote(PROJECT_DIR + '/' + rel)}; fi", 120)

    local_run_test = BASE / "case_data" / "run_test.sh"
    if local_run_test.exists():
        docker_run_test = f"/tmp/{CASE_ID}_run_test.sh"
        subprocess.run(["docker", "cp", str(local_run_test), f"{CONTAINER}:{docker_run_test}"], check=False)
        docker(f"cp {quote(docker_run_test)} {quote(PROJECT_DIR + '/bugsinpy_run_test.sh')} && chmod +x {quote(PROJECT_DIR + '/bugsinpy_run_test.sh')}", 120)

    compile_log = safe_docker(f"/home/BugsInPy_full/framework/bin/bugsinpy-compile -w {quote(PROJECT_DIR)}", timeout=1200)
    (EVIDENCE / "bugsinpy_compile_log.txt").write_text(compile_log, encoding="utf-8", errors="replace")

    PROJECT_READY = True


def copy_project_to_host():
    host_project = WORK / "project"
    if host_project.exists(): shutil.rmtree(host_project, ignore_errors=True)
    host_project.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["docker", "cp", f"{CONTAINER}:{PROJECT_DIR}", str(host_project)], check=False)
    return host_project

def process_probe_patch_applies(project_dir):
    # Use a copy, so the prepared buggy tree and fixed-commit test file are not modified.
    probe_dir = f"/home/workspace/{CASE_ID}_process_probe"
    first_target = TARGET_FILES[0]
    script = (
        f"rm -rf {quote(probe_dir)} && mkdir -p {quote(probe_dir)} && cp -a {quote(project_dir)} {quote(probe_dir)}/project\n"
        f"cd {quote(probe_dir + '/project')}\n"
        "python - <<'PY'\n"
        "from pathlib import Path\n"
        f"target = Path({first_target!r})\n"
        "text = target.read_text(encoding='utf-8', errors='replace')\n"
        "target.write_text(text + '\\n# process probe only - safe temporary git apply check\\n', encoding='utf-8')\n"
        "PY\n"
        f"git diff -- {quote(first_target)} > /tmp/process_probe_{CASE_ID}.diff || true\n"
        f"git checkout -- {quote(first_target)} >/tmp/process_probe_checkout_{CASE_ID}.log 2>&1 || true\n"
        f"git apply --check /tmp/process_probe_{CASE_ID}.diff >/tmp/process_probe_apply_{CASE_ID}.log 2>&1\n"
        "code=$?\n"
        f"cat /tmp/process_probe_apply_{CASE_ID}.log || true\n"
        "echo PROBE_EXIT_CODE=$code\n"
    )
    out = safe_docker(script, 180)
    return ("PROBE_EXIT_CODE=0" in out), out

def official_patch_applies_and_passes(project_dir):
    if not OFFICIAL_PATCH_URL and not OFFICIAL_PATCH_LOCAL:
        return False, "missing official_patch_url and official_patch_local", [], ""
    val_dir = f"/home/workspace/{CASE_ID}_official_patch_check"
    docker_patch = f"/tmp/{CASE_ID}_official.patch"
    local_patch = BASE / OFFICIAL_PATCH_LOCAL if OFFICIAL_PATCH_LOCAL else None
    pre = ""
    if local_patch and local_patch.exists():
        subprocess.run(["docker", "cp", str(local_patch), f"{CONTAINER}:{docker_patch}"], check=False)
        pre = f"echo OFFICIAL_PATCH_SOURCE=local:{OFFICIAL_PATCH_LOCAL}\n"
    else:
        bugsinpy_patch = f"/home/BugsInPy_full/projects/{CFG['project']}/bugs/{CFG['bug_id']}/bug_patch.txt"
        pre = (
            f"if [ -f {quote(bugsinpy_patch)} ]; then cp {quote(bugsinpy_patch)} {quote(docker_patch)}; echo OFFICIAL_PATCH_SOURCE=bugsinpy; "
            "else python - <<'PY'\n"
            "import urllib.request\n"
            f"urllib.request.urlretrieve({OFFICIAL_PATCH_URL!r}, {docker_patch!r})\n"
            "PY\n"
            "echo OFFICIAL_PATCH_SOURCE=url; fi\n"
        )
    script = (
        f"rm -rf {quote(val_dir)} && mkdir -p {quote(val_dir)} && cp -a {quote(project_dir)} {quote(val_dir)}/project\n"
        f"cd {quote(val_dir + '/project')}\n"
        + pre +
        f"git apply --check {docker_patch} >/tmp/{CASE_ID}_official_check.log 2>&1\n"
        "if [ $? -eq 0 ]; then git apply " + docker_patch + " >/tmp/" + CASE_ID + "_official_apply.log 2>&1; echo OFFICIAL_PATCH_APPLIES=YES; "
        f"elif git apply --check -p0 {docker_patch} >/tmp/{CASE_ID}_official_check_p0.log 2>&1; then git apply -p0 {docker_patch} >/tmp/{CASE_ID}_official_apply_p0.log 2>&1; echo OFFICIAL_PATCH_APPLIES=YES; "
        f"else echo OFFICIAL_PATCH_APPLIES=NO; cat /tmp/{CASE_ID}_official_check.log /tmp/{CASE_ID}_official_check_p0.log 2>/dev/null || true; fi\n"
    )
    out = safe_docker(script, 300)
    if "OFFICIAL_PATCH_APPLIES=YES" not in out:
        return False, out, [], ""
    tests = run_selected_tests(f"{val_dir}/project")
    codes = parse_test_codes(tests)
    return bool(codes) and all(c == 0 for c in codes), out + "\n----- OFFICIAL_PATCH_TESTS -----\n" + tests, codes, f"{val_dir}/project"

def bug_precheck_summary():
    ensure_project()
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    runtime = run_selected_tests(PROJECT_DIR)
    codes = parse_test_codes(runtime)
    before_fail = bool(codes) and any(c != 0 for c in codes)
    probe_ok, probe_log = process_probe_patch_applies(PROJECT_DIR)
    official_ok, official_log, official_codes, official_dir = official_patch_applies_and_passes(PROJECT_DIR)
    summary = {
        "case_id": CASE_ID,
        "project": CFG["project"],
        "bug_id": CFG["bug_id"],
        "target_file": TARGET_FILE,
        "target_files": TARGET_FILES,
        "test_commands": CFG["test_commands"],
        "before_test_exit_codes": codes,
        "before_tests_fail": before_fail,
        "before_tests_pass": bool(codes) and all(c == 0 for c in codes),
        "process_probe_patch_applies": probe_ok,
        "official_patch_tests_pass": official_ok,
        "official_patch_test_exit_codes": official_codes,
        "official_patch_validation_dir": official_dir,
        "guard": "before tests must fail, process probe must apply, and official patch must pass before any model call",
    }
    (EVIDENCE / "precheck_runtime_before.txt").write_text(runtime, encoding="utf-8", errors="replace")
    (EVIDENCE / "process_probe_log.txt").write_text(probe_log, encoding="utf-8", errors="replace")
    (EVIDENCE / "official_patch_log.txt").write_text(official_log, encoding="utf-8", errors="replace")
    (EVIDENCE / "precheck_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary

@mcp.tool
def precheck_bug() -> str:
    summary = bug_precheck_summary()
    if not summary["before_tests_fail"]:
        return "PRECHECK_FAILED_BEFORE_TESTS_DID_NOT_FAIL " + json.dumps(summary)
    if not summary["process_probe_patch_applies"]:
        return "PRECHECK_FAILED_PROCESS_PROBE_PATCH_NOT_APPLICABLE " + json.dumps(summary)
    if not summary["official_patch_tests_pass"]:
        return "PRECHECK_FAILED_OFFICIAL_PATCH_DID_NOT_PASS " + json.dumps(summary)
    return "PRECHECK_OK_BUG_FAILS_OFFICIAL_PATCH_PASSES_PROCESS_APPLIES " + json.dumps(summary)

def patch_has_real_code_change(text):
    lowered = str(text).lower()
    if "placeholder patch" in lowered or "no functional changes" in lowered:
        return False
    for line in str(text).splitlines():
        if line.startswith(("+++", "---", "@@")):
            continue
        if line.startswith(("+", "-")):
            body = line[1:].strip()
            if body and not body.startswith("#"):
                return True
    return False

def _json_object_from_text(s):
    s = str(s or "").strip().replace("```json", "").replace("```", "")
    dec = json.JSONDecoder()
    for i, ch in enumerate(s):
        if ch != "{":
            continue
        try:
            obj, _ = dec.raw_decode(s[i:])
            if isinstance(obj, dict):
                return obj
        except Exception:
            continue
    return None

def _patch_text_from_json_wrapper(s):
    obj = _json_object_from_text(s)
    if not obj:
        return ""
    args = obj.get("arguments") or obj.get("args") or {}
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except Exception:
            args = {}
    if not isinstance(args, dict):
        return ""
    tool = str(obj.get("tool") or obj.get("name") or "")
    action = str(obj.get("action") or "")
    if tool in ("submit_patch", "submit_diff", "submit") or action == "submit_patch":
        for k in ("patch_text", "patch", "diff", "patch_diff"):
            val = args.get(k)
            if isinstance(val, str) and val.strip():
                return val
    return ""

def _decode_literal_patch_escapes(s):
    s = str(s or "")
    if "\\n" in s and s.count("\n") <= 2:
        s = s.replace("\\r\\n", "\n").replace("\\n", "\n").replace('\\"', '"')
    return s

def _strip_model_patch_noise(text):
    wrapped = _patch_text_from_json_wrapper(text)
    if wrapped:
        text = wrapped
    text = _decode_literal_patch_escapes(text)
    text = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("```diff", "").replace("```patch", "").replace("```", "")
    lines = text.split("\n")
    start = None
    for i, line in enumerate(lines):
        if line.startswith("diff --git ") or line.startswith("--- a/") or line.startswith("--- b/") or any(line.startswith("--- " + t) for t in TARGET_FILES):
            start = i
            break
    if start is None:
        return ""
    kept = []
    in_patch = False
    for line in lines[start:]:
        if line.startswith("*** End Patch") or line.startswith("*** Begin Patch"):
            continue
        if line.startswith("diff --git ") or line.startswith("--- ") or line.startswith("+++ ") or line.startswith("@@"):
            in_patch = True
            kept.append(line.rstrip())
            continue
        if in_patch and (line.startswith("index ") or line.startswith("new file mode ") or line.startswith("deleted file mode ")):
            kept.append(line.rstrip())
            continue
        if in_patch and (line.startswith(" ") or line.startswith("+") or line.startswith("-") or line.startswith("\\")):
            kept.append(line.rstrip())
            continue
        if in_patch and line.strip() == "":
            kept.append("")
            continue
        if in_patch:
            break
    return "\n".join(kept).strip() + "\n"

def _normalize_hunk_header(header, old_count, new_count):
    m = re.match(r"@@\s+-(\d+)(?:,(\d+))?\s+\+(\d+)(?:,(\d+))?\s+@@(.*)$", header)
    if not m:
        return header
    old_start, _old, new_start, _new, suffix = m.groups()
    old_part = f"-{old_start}" + (f",{old_count}" if old_count != 1 else "")
    new_part = f"+{new_start}" + (f",{new_count}" if new_count != 1 else "")
    return f"@@ {old_part} {new_part} @@{suffix}"

def normalize_unified_diff(text):
    original = str(text or "")
    cleaned = _strip_model_patch_noise(original)
    report = {"changed": cleaned != original, "errors": [], "warnings": [], "files": [], "hunks": 0}
    if not cleaned.strip():
        report["errors"].append("no_unified_diff_found")
        return "", report
    lines = cleaned.split("\n")
    out = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("diff --git "):
            out.append(line.rstrip())
            i += 1
            continue
        if line.startswith("index ") or line.startswith("new file mode ") or line.startswith("deleted file mode "):
            i += 1
            continue
        if line.startswith("--- "):
            if i + 1 >= len(lines) or not lines[i + 1].startswith("+++ "):
                report["errors"].append(f"missing_plus_header_after_line_{i+1}")
                i += 1
                continue
            old_raw = line[4:].strip()
            new_raw = lines[i + 1][4:].strip()
            def clean_path(x):
                return x[2:] if x.startswith(("a/", "b/")) else x
            old_clean = clean_path(old_raw)
            new_clean = clean_path(new_raw)
            file_path = new_clean if new_clean != "/dev/null" else old_clean
            if file_path not in TARGET_FILES:
                report["errors"].append(f"file_not_allowed:{file_path}")
            report["files"].append(file_path)
            if not out or not out[-1].startswith("diff --git "):
                out.append(f"diff --git a/{file_path} b/{file_path}")
                report["changed"] = True
            out.append(f"--- a/{old_clean}")
            out.append(f"+++ b/{new_clean}")
            i += 2
            continue
        if line.startswith("@@"):
            hunk_header = line.rstrip()
            body = []
            old_count = 0
            new_count = 0
            i += 1
            while i < len(lines):
                nxt = lines[i]
                if nxt.startswith("diff --git ") or nxt.startswith("--- ") or nxt.startswith("@@"):
                    break
                if nxt == "" and i == len(lines) - 1:
                    break
                if nxt.startswith(" "):
                    old_count += 1
                    new_count += 1
                    body.append(nxt.rstrip())
                elif nxt.startswith("-") and not nxt.startswith("--- "):
                    old_count += 1
                    body.append(nxt.rstrip())
                elif nxt.startswith("+") and not nxt.startswith("+++ "):
                    new_count += 1
                    body.append(nxt.rstrip())
                elif nxt.startswith("\\"):
                    body.append(nxt.rstrip())
                elif nxt.strip() == "":
                    old_count += 1
                    new_count += 1
                    body.append(" ")
                    report["changed"] = True
                else:
                    report["warnings"].append(f"dropped_non_patch_line:{nxt[:80]}")
                    report["changed"] = True
                i += 1
            if old_count == 0 and new_count == 0:
                report["errors"].append("empty_hunk")
            new_header = _normalize_hunk_header(hunk_header, old_count, new_count)
            if new_header != hunk_header:
                report["changed"] = True
            out.append(new_header)
            out.extend(body)
            report["hunks"] += 1
            continue
        if line.strip():
            report["warnings"].append(f"dropped_line_outside_hunk:{line[:80]}")
            report["changed"] = True
        i += 1
    normalized = "\n".join(out).strip() + "\n"
    if report["hunks"] == 0:
        report["errors"].append("no_hunks_found")
    if not report["files"]:
        report["errors"].append("no_file_headers_found")
    return normalized, report


def _format_range(start, count):
    start = max(1, int(start))
    count = int(count)
    return f"{start}" if count == 1 else f"{start},{count}"

def _find_sequence(haystack, needle, preferred=None):
    if not needle:
        return None
    n = len(needle)
    candidates = []
    for i in range(0, len(haystack) - n + 1):
        if haystack[i:i+n] == needle:
            candidates.append(i + 1)
    if not candidates:
        return None
    if preferred:
        return min(candidates, key=lambda x: abs(x - preferred))
    return candidates[0]

def reanchor_unified_diff_to_project(text, project_dir):
    """Deterministically fixes unified-diff hunk line numbers.

    The model's added/removed lines are not changed. Only malformed or shifted
    @@ headers are rebuilt when the old/context lines can be found exactly in
    the current target file.
    """
    lines = str(text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out = []
    report = {"changed": False, "hunks_checked": 0, "hunks_reanchored": 0, "warnings": []}
    current_file = None
    source_cache = {}

    def read_source(rel):
        if rel not in source_cache:
            raw = strip_exit(docker(f"cd {quote(project_dir)} && cat {quote(rel)}", 120))
            source_cache[rel] = raw.splitlines()
        return source_cache[rel]

    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("+++ "):
            raw = line[4:].strip()
            current_file = raw[2:] if raw.startswith("b/") else raw
            out.append(line)
            i += 1
            continue
        if line.startswith("@@") and current_file:
            header = line.rstrip()
            body = []
            i += 1
            while i < len(lines):
                nxt = lines[i]
                if nxt.startswith("diff --git ") or nxt.startswith("--- ") or nxt.startswith("@@"):
                    break
                if nxt == "" and i == len(lines) - 1:
                    break
                body.append(nxt.rstrip())
                i += 1

            report["hunks_checked"] += 1
            old_lines = []
            old_count = 0
            new_count = 0
            for b in body:
                if b.startswith(" "):
                    old_lines.append(b[1:])
                    old_count += 1
                    new_count += 1
                elif b.startswith("-") and not b.startswith("--- "):
                    old_lines.append(b[1:])
                    old_count += 1
                elif b.startswith("+") and not b.startswith("+++ "):
                    new_count += 1
                elif b.startswith("\\"):
                    pass
                elif b.strip() == "":
                    old_lines.append("")
                    old_count += 1
                    new_count += 1

            m = re.match(r"@@\s+-(\d+)(?:,(\d+))?\s+\+(\d+)(?:,(\d+))?\s+@@(.*)$", header)
            preferred = int(m.group(1)) if m else None
            suffix = m.group(5) if m else ""
            found = None
            try:
                source_lines = read_source(current_file)
                found = _find_sequence(source_lines, old_lines, preferred=preferred)
            except Exception as exc:
                report["warnings"].append(f"read_or_match_failed:{current_file}:{type(exc).__name__}")

            if found:
                new_header = f"@@ -{_format_range(found, old_count)} +{_format_range(found, new_count)} @@{suffix}"
                if new_header != header:
                    report["changed"] = True
                    report["hunks_reanchored"] += 1
                    header = new_header
            elif old_lines:
                report["warnings"].append(f"no_anchor_match:{current_file}:{header}")

            out.append(header)
            out.extend(body)
            continue
        out.append(line)
        i += 1

    return "\n".join(out).strip() + "\n", report

@mcp.tool
def prepare_case() -> str:
    ensure_project(); host_project = copy_project_to_host(); EVIDENCE.mkdir(parents=True, exist_ok=True)
    sources = []
    for rel in TARGET_FILES:
        src = host_project / rel
        if src.exists():
            sources.append(f"===== {rel} =====\n" + src.read_text(encoding="utf-8", errors="replace"))
    (EVIDENCE/"target_source.py").write_text("\n\n".join(sources), encoding="utf-8")
    selected_tests = []
    for rel in CFG.get("test_files", []):
        test = host_project / rel
        if test.exists():
            selected_tests.append(f"===== {rel} =====\n" + test.read_text(encoding="utf-8", errors="replace"))
    (EVIDENCE/"selected_tests.py").write_text("\n\n".join(selected_tests), encoding="utf-8")
    (EVIDENCE/"test_commands.txt").write_text("\n".join(CFG["test_commands"]), encoding="utf-8")
    (EVIDENCE/"runtime_before.txt").write_text(run_selected_tests(PROJECT_DIR), encoding="utf-8")
    metrics = collect_static_metrics(PROJECT_DIR, "before")
    compact = {k:v for k,v in metrics.items() if not k.endswith("_raw")}
    (EVIDENCE/"static_before.json").write_text(json.dumps(compact, indent=2), encoding="utf-8")
    for suffix in ["pylint", "smell", "radon_cc", "radon_mi", "lizard"]: (EVIDENCE/f"{suffix}_before_raw.txt").write_text(metrics[f"before_{suffix}_raw"], encoding="utf-8")
    meta = {"case_id": CASE_ID, "project": CFG["project"], "bug_id": CFG["bug_id"], "model": MODEL, "target_file": TARGET_FILE, "target_files": TARGET_FILES, "test_commands": CFG["test_commands"], "temperatures": CFG["temperatures"], "repository_checkout": CFG.get("repository_checkout"), "fixed_commit_id": FIXED_COMMIT}
    (EVIDENCE/"case_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return "prepared"

@mcp.tool
def read_evidence_file(filename: str = "", path: str = "") -> str:
    name = filename or path; p = EVIDENCE / name
    return p.read_text(encoding="utf-8", errors="replace")[:30000] if p.exists() else f"ERROR: missing file {name}"

@mcp.tool
def read_file(filename: str = "", path: str = "") -> str:
    return read_evidence_file(filename=filename, path=path)

@mcp.tool
def list_project_files() -> str:
    ensure_project(); return docker(f"cd {quote(PROJECT_DIR)} && find . -path ./.git -prune -o -type f | head -n 300", 120)[:30000]

@mcp.tool
def read_project_file(path: str = "", filename: str = "") -> str:
    ensure_project(); selected = (path or filename).strip().lstrip("/")
    return docker(f"cd {quote(PROJECT_DIR)} && sed -n '1,280p' {quote(selected)}", 120)[:30000] if selected else "ERROR: missing path"

@mcp.tool
def search_project(pattern: str = "", query: str = "", max_matches: int = 80) -> str:
    ensure_project(); selected = pattern or query
    if not selected: return "ERROR: missing pattern"
    max_matches = max(1, min(int(max_matches), 200))
    return docker(f"cd {quote(PROJECT_DIR)} && grep -RIn --exclude-dir=.git {quote(selected)} . | head -n {max_matches}", 120)[:30000]

@mcp.tool
def run_safe_command(command: str, timeout: int = 120) -> str:
    ensure_project(); low = command.lower()
    for item in ["rm ","rm -","mv ","cp ","chmod ","chown ","apt ","curl ","wget ",">",">>","&&","||",";"]:
        if item in low: return "ERROR: blocked command"
    allowed = ["grep ","find ","sed -n ","cat ","head ","tail ","python -m unittest ","python -m pytest ","python -m pylint ","radon ","lizard "]
    if not any(command.startswith(a) for a in allowed): return "ERROR: command not allowed"
    return docker(f"cd {quote(PROJECT_DIR)} && {command}", max(10, min(int(timeout), 300)))[:30000]

@mcp.tool
def submit_patch(condition: str = "C4", temperature_label: str = "t0p0", round_id: int = 1, patch_text: str = "", patch: str = "", diff: str = "") -> str:
    raw = patch_text or patch or diff or ""
    wrapped = _patch_text_from_json_wrapper(raw)
    if wrapped:
        raw = wrapped
    text = _decode_literal_patch_escapes(raw).replace("\r\n", "\n").replace("\r", "\n")
    if text and not text.endswith("\n"):
        text += "\n"
    out = RUNS / condition / temperature_label / f"round_{round_id}"; out.mkdir(parents=True, exist_ok=True)
    patch_file = out / f"{CASE_ID}_{condition}_{temperature_label}_round{round_id}_patch.diff"; patch_file.write_bytes(text.encode("utf-8"))
    summary = {"case_id": CASE_ID, "condition": condition, "temperature_label": temperature_label, "round_id": round_id, "model_requested": MODEL, "patch_file": patch_file.name, "patch_bytes": patch_file.stat().st_size, "manual_edit": "none"}
    (out/"patch_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8"); return json.dumps(summary)

def _validate_patch_impl(condition: str = "C4", temperature_label: str = "t0p0", round_id: int = 1) -> str:
    ensure_project()
    out = RUNS / condition / temperature_label / f"round_{round_id}"
    patch_files = sorted(out.glob("*_patch.diff"))
    if not patch_files:
        return "ERROR: missing patch"
    patch_file = patch_files[-1]
    model_tag = MODEL.replace("-", "").replace(".", "")
    val_dir = f"/home/workspace/{CASE_ID}_{model_tag}_{condition}_{temperature_label}_r{round_id}"
    docker(f"rm -rf {quote(val_dir)} && mkdir -p {quote(val_dir)} && cp -a {quote(PROJECT_DIR)} {quote(val_dir)}/project", 300)

    before_tests = run_selected_tests(f"{val_dir}/project")
    before_codes = parse_test_codes(before_tests)
    before_metrics = collect_static_metrics(f"{val_dir}/project", "before")

    original_patch = patch_file.read_text(encoding="utf-8", errors="replace")
    normalized_patch, patch_report = normalize_unified_diff(original_patch)
    reanchored_patch, reanchor_report = reanchor_unified_diff_to_project(normalized_patch, f"{val_dir}/project") if normalized_patch.strip() else (normalized_patch, {"changed": False})
    normalized_patch = reanchored_patch
    patch_report["reanchoring"] = reanchor_report
    if reanchor_report.get("changed"):
        patch_report["changed"] = True
    # Keep patch files LF-only before copying to Linux.
    # On Windows, write_text() can create CRLF patch files, and git apply inside
    # the Linux container may then reject hunks that otherwise match.
    normalized_patch = str(normalized_patch or "").replace("\r\n", "\n").replace("\r", "\n")
    if normalized_patch and not normalized_patch.endswith("\n"):
        normalized_patch += "\n"
    normalized_file = out / "normalized_patch.diff"
    normalized_file.write_bytes(normalized_patch.encode("utf-8"))
    (out / "patch_format_report.json").write_text(json.dumps(patch_report, indent=2), encoding="utf-8")

    docker_patch = f"/home/workspace/{CASE_ID}_{condition}_{temperature_label}_round{round_id}_normalized.diff"
    subprocess.run(["docker", "cp", str(normalized_file), f"{CONTAINER}:{docker_patch}"], check=False)

    before_fails = bool(before_codes) and any(c != 0 for c in before_codes)
    real_change = patch_has_real_code_change(normalized_patch)
    malformed = bool(patch_report.get("errors"))

    def write_result(validation_status, failure_type, apply_mode="", apply_exit_code="", apply_output="", after_tests="", after_codes=None, after_metrics=None):
        after_codes = after_codes or []
        after_metrics = after_metrics or {}
        q = {
            "before_pylint_messages": before_metrics.get("before_pylint_messages", ""),
            "after_pylint_messages": after_metrics.get("after_pylint_messages", ""),
            "before_smell_count": before_metrics.get("before_smell_count", ""),
            "after_smell_count": after_metrics.get("after_smell_count", ""),
            "before_cc_max": before_metrics.get("before_cc_max", ""),
            "after_cc_max": after_metrics.get("after_cc_max", ""),
            "before_cc_mean": before_metrics.get("before_cc_mean", ""),
            "after_cc_mean": after_metrics.get("after_cc_mean", ""),
            "before_maintainability_index": before_metrics.get("before_maintainability_index", ""),
            "after_maintainability_index": after_metrics.get("after_maintainability_index", ""),
            "before_tests_fail": before_fails,
            "patch_has_real_code_change": real_change,
            "patch_normalized": patch_report.get("changed", False),
            "patch_format_errors": ";".join(patch_report.get("errors", [])),
        }
        log = "\n".join([
            f"CASE_ID={CASE_ID}",
            f"CONDITION={condition}",
            f"TEMPERATURE_LABEL={temperature_label}",
            f"ROUND={round_id}",
            f"MODEL_REQUESTED={MODEL}",
            f"VALIDATION_DIR={val_dir}/project",
            f"PATCH_ORIGINAL={patch_file.name}",
            f"PATCH_NORMALIZED={normalized_file.name}",
            "MANUAL_EDIT=none",
            "NORMALIZATION=deterministic_format_and_reanchor",
            "----- PATCH_FORMAT_REPORT -----",
            json.dumps(patch_report, indent=2),
            "----- ORIGINAL_PATCH_HEAD -----",
            original_patch[:2000],
            "----- NORMALIZED_PATCH_HEAD -----",
            normalized_patch[:2000],
            "----- PATCH_HEAD_END -----",
            "----- BEFORE_TESTS -----",
            before_tests,
            "----- APPLY_CHECK_AND_APPLY -----",
            apply_output or "APPLY_NOT_RUN",
            "----- AFTER_TESTS -----",
            after_tests or "AFTER_TESTS_NOT_RUN",
            f"APPLY_MODE={apply_mode}",
            f"APPLY_EXIT_CODE={apply_exit_code}",
            f"VALIDATION_STATUS={validation_status}",
            f"FAILURE_TYPE={failure_type}",
            f"BEFORE_TESTS_FAIL={before_fails}",
            f"PATCH_HAS_REAL_CODE_CHANGE={real_change}",
        ])
        (out / "validation_log.txt").write_text(log, encoding="utf-8", errors="replace")
        (out / "validated_diff.diff").write_text(docker(f"cd {quote(val_dir + '/project')} && git diff", 120) if apply_exit_code == 0 else "", encoding="utf-8", errors="replace")
        summary = {
            "case_id": CASE_ID,
            "condition": condition,
            "temperature_label": temperature_label,
            "round_id": round_id,
            "model_requested": MODEL,
            "validation_status": validation_status,
            "failure_type": failure_type,
            "patch_file": patch_file.name,
            "normalized_patch_file": normalized_file.name,
            "patch_bytes": patch_file.stat().st_size,
            "normalized_patch_bytes": normalized_file.stat().st_size,
            "patch_format": patch_report,
            "apply_mode": apply_mode,
            "apply_exit_code": apply_exit_code,
            "before_test_exit_codes": before_codes,
            "after_test_exit_codes": after_codes,
            "manual_edit": "none",
            "code_quality": q,
        }
        (out / "validation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return json.dumps(summary)

    if not before_fails:
        return write_result("failed", "invalid_before_tests_pass", "not_run", "", "APPLY_NOT_RUN_BEFORE_TESTS_DID_NOT_FAIL")
    if not real_change:
        return write_result("failed", "no_effect_patch", "not_run", "", "APPLY_NOT_RUN_NO_REAL_CODE_CHANGE")
    if malformed:
        return write_result("failed", "malformed_patch", "not_run", "", "APPLY_NOT_RUN_MALFORMED_PATCH")

    check_default = docker(f"cd {quote(val_dir + '/project')} && git apply --check {quote(docker_patch)}", 120)
    apply_mode, apply_exit_code, apply_output = "none", 1, ""
    if "EXIT_CODE=0" in check_default:
        apply_output = docker(f"cd {quote(val_dir + '/project')} && git apply {quote(docker_patch)}", 120)
        apply_mode = "default"
        apply_exit_code = 0 if "EXIT_CODE=0" in apply_output else 1
    else:
        check_p0 = docker(f"cd {quote(val_dir + '/project')} && git apply --check -p0 {quote(docker_patch)}", 120)
        if "EXIT_CODE=0" in check_p0:
            apply_output = docker(f"cd {quote(val_dir + '/project')} && git apply -p0 {quote(docker_patch)}", 120)
            apply_mode = "p0"
            apply_exit_code = 0 if "EXIT_CODE=0" in apply_output else 1
        else:
            apply_output = check_default + "\n----- CHECK_P0 -----\n" + check_p0

    if apply_exit_code != 0:
        # This is now a real non-applicable patch, not a formatting failure.
        return write_result("failed", "patch_not_applicable", apply_mode, apply_exit_code, apply_output)

    after_tests = run_selected_tests(f"{val_dir}/project")
    after_codes = parse_test_codes(after_tests)
    after_metrics = collect_static_metrics(f"{val_dir}/project", "after")
    validation_status, failure_type = ("passed", "none") if after_codes and all(c == 0 for c in after_codes) else ("failed", "failed_tests")
    return write_result(validation_status, failure_type, apply_mode, apply_exit_code, apply_output, after_tests, after_codes, after_metrics)

@mcp.tool
def validate_patch(condition: str = "C4", temperature_label: str = "t0p0", round_id: int = 1) -> str:
    try:
        return _validate_patch_impl(condition, temperature_label, round_id)
    except Exception as e:
        out = RUNS / condition / temperature_label / f"round_{round_id}"
        out.mkdir(parents=True, exist_ok=True)
        log = "VALIDATION_TOOL_ERROR\n" + str(e) + "\n"
        (out / "validation_log.txt").write_text(log, encoding="utf-8", errors="replace")
        summary = {
            "case_id": CASE_ID,
            "condition": condition,
            "temperature_label": temperature_label,
            "round_id": round_id,
            "model_requested": MODEL,
            "validation_status": "failed",
            "failure_type": "validation_error",
            "patch_file": "",
            "patch_bytes": "",
            "apply_mode": "",
            "apply_exit_code": "",
            "before_test_exit_codes": [],
            "after_test_exit_codes": [],
            "manual_edit": "none",
            "code_quality": {
                "before_pylint_messages": "",
                "after_pylint_messages": "",
                "before_smell_count": "",
                "after_smell_count": "",
                "before_cc_max": "",
                "after_cc_max": "",
                "before_cc_mean": "",
                "after_cc_mean": "",
                "before_maintainability_index": "",
                "after_maintainability_index": "",
            },
        }
        (out / "validation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return json.dumps(summary)

@mcp.tool
def read_validation(condition: str = "C4", temperature_label: str = "t0p0", round_id: int = 1) -> str:
    p = RUNS / condition / temperature_label / f"round_{round_id}" / "validation_log.txt"
    return p.read_text(encoding="utf-8", errors="replace")[:30000] if p.exists() else "ERROR: no validation log"

if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8000, path="/mcp")
