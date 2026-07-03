
import argparse, asyncio, csv, hashlib, json, os, re, shutil, time, traceback
from pathlib import Path
from fastmcp import Client as MCPClient
from openai import OpenAI
BASE = Path(__file__).resolve().parents[1]
CFG = json.loads(Path(os.environ.get("RUN_CONFIG", BASE / "config" / "run_config.json")).read_text(encoding="utf-8-sig"))
RUNS, REPORTS, EVIDENCE = BASE / "runs", BASE / "reports", BASE / "evidence"
CASE_ID, MODEL, MCP_URL = CFG["case_id"], CFG["model"], CFG["mcp_url"]
API_KEY_CACHE = None

def temp_label(v):
    return "base" if v is None else "t" + str(v).replace("-","m").replace(".","p")
def save_text(p,t): p.parent.mkdir(parents=True, exist_ok=True); p.write_text(str(t), encoding="utf-8", errors="replace")
def save_json(p,d): save_text(p, json.dumps(d, indent=2))
def read(p, limit=None):
    if not p.exists(): return ""
    s = p.read_text(encoding="utf-8", errors="replace")
    return s if limit is None or len(s) <= limit else s[:limit] + "\n...[truncated]\n"
def key():
    global API_KEY_CACHE
    if API_KEY_CACHE: return API_KEY_CACHE
    API_KEY_CACHE = os.environ.get("GAPGPT_API_KEY", "").strip() or input("Paste API key: ").strip()
    if not API_KEY_CACHE: raise SystemExit("empty API key")
    return API_KEY_CACHE
def client(): return OpenAI(base_url=CFG["provider_base_url"], api_key=key(), timeout=300)
def resp_text(r):
    txt = getattr(r, "output_text", None)
    if txt:
        return txt
    try:
        return r.choices[0].message.content or ""
    except Exception:
        return str(r)

def call_model(c, prompt, temperature, out, label):
    out.mkdir(parents=True, exist_ok=True); retries=int(CFG.get("api_max_retries",4)); delay=int(CFG.get("api_retry_initial_seconds",25)); mult=int(CFG.get("api_retry_multiplier",2)); max_delay=int(CFG.get("api_retry_max_seconds",120)); temp_sent=(temperature is not None); last=None
    for attempt in range(1, retries+1):
        st=time.time()
        try:
            payload={"model":MODEL,"messages":[{"role":"user","content":prompt}]}
            if temp_sent: payload["temperature"] = temperature
            r = c.chat.completions.create(**payload); u=getattr(r,"usage",None)
            result = resp_text(r), {"model_requested":MODEL,"temperature_requested":temperature,"temperature_sent":temp_sent,"attempt":attempt,"elapsed_seconds":round(time.time()-st,3),"input_tokens":getattr(u,"prompt_tokens",None),"output_tokens":getattr(u,"completion_tokens",None),"total_tokens":getattr(u,"total_tokens",None),"api_call_mode":"chat_completions_messages"}
            pause = int(CFG.get("api_pause_after_success_seconds", 0) or 0)
            if pause > 0:
                print(f"api_pause_after_success={pause}s")
                time.sleep(pause)
            return result
        except Exception as e:
            last=e; err=traceback.format_exc(); save_text(out/f"{label}_request_error_attempt_{attempt}.txt", err); low=err.lower()
            if temp_sent and "temperature" in low and ("unsupported" in low or "not supported" in low or "unknown parameter" in low): temp_sent=False; continue
            print(f"request_retry={attempt}/{retries} wait={delay}s")
            if attempt < retries: time.sleep(delay); delay=min(delay*mult, max_delay)
    raise RuntimeError(f"request failed after {retries} attempts: {last}")
async def tool_text(r):
    if hasattr(r,"content"): return "\n".join([x.text if hasattr(x,"text") else str(x) for x in r.content])
    return str(r)
def norm(tool,args):
    args=args or {}
    aliases={"read_evidence":"read_evidence_file","submit_diff":"submit_patch","submit":"submit_patch"}
    tool=aliases.get(tool, tool)
    if tool=="read_file":
        selected=str(args.get("path") or args.get("filename") or "")
        if selected.endswith(".py") or "/" in selected:
            tool="read_project_file"
        else:
            tool="read_evidence_file"
    if tool=="read_evidence_file":
        selected=str(args.get("path") or args.get("filename") or "")
        if selected in (CFG.get("target_files") or [CFG["target_file"]]) or selected.endswith(".py"):
            tool="read_project_file"
    if tool=="read_project_file" and "path" not in args and "filename" in args: args["path"]=args.pop("filename")
    if tool=="read_evidence_file" and "filename" not in args and "path" in args: args["filename"]=args.pop("path")
    if tool=="search_project" and "pattern" not in args and "query" in args: args["pattern"]=args.pop("query")
    if tool=="submit_patch" and "patch_text" not in args:
        for k in ["patch","diff","patch_diff"]:
            if k in args: args["patch_text"]=args.pop(k); break
    return tool,args
async def call_tool(mcp,name,args):
    name,args=norm(name,args)
    try: return await tool_text(await mcp.call_tool(name, args or {}))
    except Exception: return "TOOL_ERROR\n" + traceback.format_exc()
def compact_runtime(s, limit):
    marks=["FAIL:","ERROR:","Traceback","AssertionError","TEST_COMMAND","TEST_EXIT_CODE","FAILED","Ran "]; lines=[x for x in s.splitlines() if any(m in x for m in marks)]; out="\n".join(lines) if lines else s; return out if len(out)<=limit else out[:limit]+"\n...[truncated]\n"
def prompt_for(cond):
    lim=CFG["evidence_limits"]
    target=CFG["target_file"]
    targets=CFG.get("target_files") or [target]
    target_list="\n".join([f"- {x}" for x in targets])
    source=read(EVIDENCE/"target_source.py",lim["source_chars"])
    if CFG.get("project") == "black" and int(CFG.get("bug_id", 0)) == 14:
        full_source = read(EVIDENCE/"target_source.py")
        key = "def get_future_imports"
        idx = full_source.find(key)
        if idx >= 0:
            start = max(0, idx - 2500)
            end = min(len(full_source), idx + 6500)
            source = full_source[start:end]
            source = "# Focused excerpt from black.py around get_future_imports\n" + source
    tests=read(EVIDENCE/"selected_tests.py",lim["test_chars"])
    runtime=compact_runtime(read(EVIDENCE/"runtime_before.txt"),lim["runtime_chars"])
    static=read(EVIDENCE/"static_before.json",lim["static_chars"])
    commands=read(EVIDENCE/"test_commands.txt",2000)
    p=f"""Task:
Produce a patch for the Python bug.

Project:
{CFG['project']}

Bug ID:
{CFG['bug_id']}

Allowed target files:
{target_list}

Output format:
Return only a raw unified diff patch.
Do not include markdown fences.
Do not include explanations.
Do not use *** Begin Patch / *** Update File / *** End Patch format.
Start with diff --git a/<path> b/<path>.
Use --- a/<path> and +++ b/<path>.
Use real unified diff hunk headers with line numbers, for example @@ -10,7 +10,7 @@.
Do not output fake hunks like @@ alone.
The patch may modify one or more allowed target files only.

Buggy source files:
{source}

Important for this case:
The patch must target the exact allowed repository file path shown above. Do not invent another path.
"""
    if cond=="C1": p += f"\nStatic evidence:\n{static}\n"
    elif cond=="C2": p += f"\nRuntime evidence:\n{runtime}\n\nTest commands:\n{commands}\n\nRelevant tests:\n{tests}\n"
    elif cond=="C3": p += f"\nStatic evidence:\n{static}\n\nRuntime evidence:\n{runtime}\n\nTest commands:\n{commands}\n\nRelevant tests:\n{tests}\n"
    return p.strip()+"\n"
def convert_apply_patch(s):
    lines=str(s).replace("\r\n","\n").replace("\r","\n").split("\n")
    targets=CFG.get("target_files") or [CFG["target_file"]]
    current=None
    hunks=[]
    buf=[]
    allowed=set(targets)
    def flush():
        nonlocal buf
        if current and buf:
            hunks.append((current, buf))
        buf=[]
    for line in lines:
        if line.startswith("*** Update File: "):
            flush()
            current=line.split(":",1)[1].strip()
            if current not in allowed:
                current=None
            continue
        if line.startswith("*** End Patch") or line.startswith("*** Begin Patch"):
            continue
        if line.startswith("*** "):
            flush()
            current=None
            continue
        if current:
            if line.startswith("@@ ") or line.startswith(" ") or line.startswith("+") or line.startswith("-") or line.startswith("\\") or line.strip()=="":
                buf.append(line)
    flush()
    if not hunks:
        return ""
    out=[]
    for target, body in hunks:
        out += [f"diff --git a/{target} b/{target}", f"--- a/{target}", f"+++ b/{target}"]
        out += body
    return "\n".join(out).strip()+"\n"

def json_object_from_text(s):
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

def patch_text_from_action(raw):
    obj = json_object_from_text(raw)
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

def decode_patch_escapes(s):
    s = str(s or "")
    if "\\n" in s and s.count("\n") <= 2:
        s = s.replace("\\r\\n", "\n").replace("\\n", "\n").replace('\\"', '"')
    return s

def extract_patch(s):
    embedded = patch_text_from_action(s)
    if embedded:
        s = embedded
    s=decode_patch_escapes(s).replace("```diff","").replace("```patch","").replace("```","").replace("\r\n","\n").replace("\r","\n")
    converted=convert_apply_patch(s)
    if converted:
        return converted
    targets=CFG.get("target_files") or [CFG["target_file"]]
    markers=[]
    for target in targets:
        for m in [f"diff --git a/{target} b/{target}", f"--- a/{target}", f"--- {target}"]:
            i=s.find(m)
            if i>=0: markers.append(i)
    if not markers:
        return s.strip()+"\n"
    lines=s[min(markers):].split("\n")
    kept=[]; in_patch=False
    for line in lines:
        if line.startswith("*** End Patch"):
            break
        if line.startswith("diff --git ") or line.startswith("--- ") or line.startswith("+++ ") or line.startswith("@@"):
            in_patch=True; kept.append(line); continue
        if in_patch and (line.startswith("index ") or line.startswith("new file mode ") or line.startswith("deleted file mode ")):
            kept.append(line); continue
        if in_patch and (line.startswith(" ") or line.startswith("+") or line.startswith("-") or line.startswith("\\") or line.strip()==""):
            kept.append(line); continue
        if in_patch:
            break
    return "\n".join(kept).strip()+"\n"

def looks_like_patch(text):
    text=str(text or "")
    if patch_text_from_action(text):
        return False
    targets=CFG.get("target_files") or [CFG["target_file"]]
    if "*** Begin Patch" in text or "diff --git" in text:
        return True
    return any((f"--- a/{t}" in text and f"+++ b/{t}" in text) for t in targets)

async def precheck_case():
    async with MCPClient(MCP_URL) as mcp:
        prep = await call_tool(mcp, "precheck_bug", {})
        print("precheck=" + prep[:1000])
        save_text(REPORTS / "precheck_output.txt", prep)
        if not str(prep).strip().startswith("PRECHECK_OK_BUG_FAILS_OFFICIAL_PATCH_PASSES_PROCESS_APPLIES"):
            raise RuntimeError("precheck failed before model calls: " + str(prep)[:1000])

async def run_direct(c):
    async with MCPClient(MCP_URL) as mcp:
        guard = await call_tool(mcp, "precheck_bug", {})
        print("precheck=" + guard[:1000])
        save_text(REPORTS / "precheck_output.txt", guard)
        if not str(guard).strip().startswith("PRECHECK_OK_BUG_FAILS_OFFICIAL_PATCH_PASSES_PROCESS_APPLIES"):
            raise RuntimeError("precheck failed before model calls: " + str(guard)[:1000])
        prep = await call_tool(mcp, "prepare_case", {})
        print("prepare=" + prep[:120])
        if not str(prep).strip().startswith("prepared"):
            raise RuntimeError("prepare_case failed before model calls")
        reps = int(CFG.get("direct_repetitions", CFG.get("experiment_repetitions", 1)))
        for cond in CFG["direct_conditions"]:
            for temp in CFG["temperatures"]:
                tl = temp_label(temp)
                for rep in range(1, reps + 1):
                    out = RUNS / cond / tl / f"round_{rep}"
                    out.mkdir(parents=True, exist_ok=True)
                    status = out / "status.json"
                    if status.exists():
                        try:
                            if json.loads(status.read_text(encoding="utf-8")).get("done") is True:
                                print(f"{cond} r{rep} skip")
                                continue
                        except Exception:
                            pass
                    print(f"{cond} r{rep} start")
                    try:
                        p = prompt_for(cond)
                        save_text(out / "prompt.txt", p)
                        raw, metrics = call_model(c, p, temp, out, f"{cond}_{tl}_r{rep}")
                        save_text(out / "model_output.txt", raw)
                        save_json(out / "request_metrics.json", metrics)
                        patch = extract_patch(raw)
                        save_text(out / "patch.diff", patch)
                        await call_tool(mcp, "submit_patch", {"condition": cond, "temperature_label": tl, "round_id": rep, "patch_text": patch})
                        save_text(out / "validation_response.json", await call_tool(mcp, "validate_patch", {"condition": cond, "temperature_label": tl, "round_id": rep}))
                        full = await call_tool(mcp, "read_validation", {"condition": cond, "temperature_label": tl, "round_id": rep})
                        save_text(out / "validation_full.txt", full)
                        save_json(status, {"done": "VALIDATION_STATUS=" in full, "condition": cond, "temperature": temp, "temperature_label": tl, "round_id": rep, "manual_edit": "none"})
                        print(f"{cond} r{rep} done")
                    except Exception:
                        save_text(out / "run_error.txt", traceback.format_exc())
                        save_json(status, {"done": False, "condition": cond, "temperature": temp, "temperature_label": tl, "round_id": rep, "status": "request_or_pipeline_error", "manual_edit": "none"})
                        print(f"{cond} r{rep} error")

def parse_action(s):
    obj = json_object_from_text(s)
    if obj is None:
        raise ValueError("no json object found")
    return obj
def classify(s):
    low=str(s).lower()
    if "validation_status=passed" in low or '"validation_status": "passed"' in low: return "passed"
    if "malformed_patch" in low: return "malformed_patch"
    if "patch_not_applicable" in low: return "patch_not_applicable"
    if "failed_tests" in low: return "failed_tests"
    if "no_effect_patch" in low: return "no_effect_patch"
    if "validation_status=failed" in low: return "failed_tests"
    return "unknown"

async def run_tool_loop(c):
    async with MCPClient(MCP_URL) as mcp:
        guard = ""
        cached = EVIDENCE / "precheck_summary.json"
        if cached.exists():
            try:
                data = json.loads(cached.read_text(encoding="utf-8-sig"))
                ok = (
                    data.get("before_tests_fail") is True
                    and data.get("process_probe_patch_applies") is True
                    and data.get("official_patch_tests_pass") is True
                )
                if ok:
                    guard = "PRECHECK_OK_BUG_FAILS_OFFICIAL_PATCH_PASSES_PROCESS_APPLIES " + json.dumps(data)
            except Exception:
                guard = ""
        if not guard:
            guard = await call_tool(mcp, "precheck_bug", {})
        print("precheck=" + guard[:1000])
        save_text(REPORTS / "precheck_output.txt", guard)
        if not str(guard).strip().startswith("PRECHECK_OK_BUG_FAILS_OFFICIAL_PATCH_PASSES_PROCESS_APPLIES"):
            raise RuntimeError("precheck failed before tool loop: " + str(guard)[:1000])

        required = [
            "target_source.py",
            "runtime_before.txt",
            "static_before.json",
            "test_commands.txt",
            "precheck_summary.json",
        ]
        missing = [x for x in required if not (EVIDENCE / x).exists()]
        if missing:
            prep = await call_tool(mcp, "prepare_case", {})
        else:
            prep = "prepared_cached"
        print("prepare=" + prep[:120])
        if not str(prep).strip().startswith("prepared"):
            raise RuntimeError("prepare_case failed before tool loop")

        for temp in CFG["tool_temperatures"]:
            tl = temp_label(temp)
            previous = ""
            final = "not_completed"
            root = RUNS / "C4" / tl
            final_file = root / "status.json"

            if final_file.exists():
                try:
                    saved_final = json.loads(final_file.read_text(encoding="utf-8"))
                    if saved_final.get("done") is True:
                        print("C4 skip")
                        continue
                except Exception:
                    pass

            for rnd in range(1, int(CFG.get("c4_repetitions", CFG.get("max_rounds", 1))) + 1):
                previous = ""
                out = root / f"round_{rnd}"
                out.mkdir(parents=True, exist_ok=True)
                stfile = out / "status.json"

                if stfile.exists():
                    try:
                        st = json.loads(stfile.read_text(encoding="utf-8"))
                        if st.get("done") is True:
                            print(f"C4 r{rnd} skip")
                            previous = st.get("validation_text", "")
                            final = st.get("status", "not_completed")
                            if final == "passed":
                                break
                            continue
                    except Exception:
                        pass

                c4_source = read(EVIDENCE/"target_source.py", CFG["evidence_limits"]["source_chars"])
                c4_tests = read(EVIDENCE/"selected_tests.py", CFG["evidence_limits"]["test_chars"])
                c4_runtime = compact_runtime(read(EVIDENCE/"runtime_before.txt"), CFG["evidence_limits"]["runtime_chars"])
                c4_static = read(EVIDENCE/"static_before.json", CFG["evidence_limits"]["static_chars"])
                c4_commands = read(EVIDENCE/"test_commands.txt", 2000)
                allowed_targets = CFG.get("target_files") or [CFG["target_file"]]
                allowed_text = chr(10).join(f"- {p}" for p in allowed_targets)
                primary_target = allowed_targets[0]
                transcript = f"""Task:
Repair the bug using the evidence and tools.

Allowed target files:
{allowed_text}

Round:
{rnd}

Previous validation:
{previous}

Full target source evidence:
{c4_source}

Runtime failure evidence:
{c4_runtime}

Static evidence:
{c4_static}

Test commands:
{c4_commands}

Relevant test file evidence:
{c4_tests}

Available tools:
read_evidence_file
read_project_file
search_project
run_safe_command
submit_patch

Required behavior:
If the evidence is enough, submit a patch immediately.
If you need to inspect the repository, use read_project_file with one of the exact allowed paths listed above.
Do not use read_file for repository files.
After submit_patch, the controller validates the patch and returns feedback.
This round has {int(CFG['max_tool_steps'])} steps.

Response format before the final forced patch step:
Use one JSON object only.
For tool use: {{"action":"tool","tool":"read_project_file","arguments":{{"path":"{primary_target}"}}}}
For patch submission: {{"action":"tool","tool":"submit_patch","arguments":{{"patch_text":"diff --git a/{primary_target} b/{primary_target}\n--- a/{primary_target}\n+++ b/{primary_target}\n@@ -1,1 +1,1 @@\n-old\n+new\n"}}}}

Patch rules:
Patch only the allowed target files listed above.
Use exact repository paths from the allowed list.
A multi-file patch is allowed when the bug needs changes in more than one allowed file.
Return a raw unified diff if the final step asks for a direct patch.
Do not invent imports, files, classes, or paths.
Use exact context copied from the source above or from read_project_file.
""".strip()

                submitted = False
                submitted_any = False
                validation_text = ""
                max_steps = int(CFG["max_tool_steps"])
                force_last = bool(CFG.get("c4_force_patch_on_last_step", True))

                for step in range(1, max_steps + 1):
                    print(f"C4 r{rnd} step {step}")

                    try:
                        if force_last and step == max_steps and not submitted:
                            forced_prompt = transcript + f"""

Final step instruction:
You must now output only a raw unified diff patch.
Do not output JSON.
Do not explain anything.
Patch only the allowed target files listed earlier.
The patch must be a raw unified diff with real hunk line numbers.
Use exact context copied from the target source evidence in this conversation.
Do not output fake hunks like @@ alone.
"""
                            raw, metrics = call_model(c, forced_prompt, temp, out, f"C4_{tl}_round{rnd}_step{step}_forced_patch")
                            save_text(out / f"step_{step}_forced_patch_prompt.txt", forced_prompt)
                            save_text(out / f"step_{step}_model_output.txt", raw)
                            save_json(out / f"step_{step}_request_metrics.json", metrics)

                            patch = extract_patch(raw)
                            save_text(out / f"step_{step}_forced_patch.diff", patch)

                            await call_tool(
                                mcp,
                                "submit_patch",
                                {
                                    "condition": "C4",
                                    "temperature_label": tl,
                                    "round_id": rnd,
                                    "patch_text": patch,
                                },
                            )

                            submitted = True
                            submitted_any = True
                            save_text(
                                out / "validation_response.json",
                                await call_tool(
                                    mcp,
                                    "validate_patch",
                                    {"condition": "C4", "temperature_label": tl, "round_id": rnd},
                                ),
                            )
                            validation_text = await call_tool(
                                mcp,
                                "read_validation",
                                {"condition": "C4", "temperature_label": tl, "round_id": rnd},
                            )
                            save_text(out / "validation_full.txt", validation_text)
                            final = classify(validation_text)
                            save_json(
                                out / "forced_submit_summary.json",
                                {
                                    "forced_submit_step": step,
                                    "round_id": rnd,
                                    "temperature": temp,
                                    "temperature_label": tl,
                                    "manual_edit": "none",
                                    "source": "model_output_forced_patch_step",
                                },
                            )
                            break

                        raw, metrics = call_model(c, transcript, temp, out, f"C4_{tl}_round{rnd}_step{step}")
                    except Exception:
                        save_text(out / f"step_{step}_request_error.txt", traceback.format_exc())
                        final = "request_or_pipeline_error"
                        break

                    save_text(out / f"step_{step}_model_output.txt", raw)
                    save_json(out / f"step_{step}_request_metrics.json", metrics)

                    try:
                        action = parse_action(raw)
                    except Exception:
                        action = None

                    if action is None and looks_like_patch(raw):
                        patch = extract_patch(raw)
                        save_text(out / f"step_{step}_direct_patch.diff", patch)
                        await call_tool(mcp,"submit_patch",{"condition":"C4","temperature_label":tl,"round_id":rnd,"patch_text":patch})
                        submitted = True
                        submitted_any = True
                        save_text(out / "validation_response.json", await call_tool(mcp,"validate_patch",{"condition":"C4","temperature_label":tl,"round_id":rnd}))
                        validation_text = await call_tool(mcp,"read_validation",{"condition":"C4","temperature_label":tl,"round_id":rnd})
                        save_text(out / "validation_full.txt", validation_text)
                        final = classify(validation_text)
                        if final == "passed" or step == max_steps:
                            break
                        submitted = False
                        transcript += f"""
The direct patch was validated and rejected. Submit a corrected patch.
Validation result: {final}
Validation feedback:
{validation_text[:int(CFG['evidence_limits']['tool_observation_chars'])]}

Next response must be one JSON tool call. Prefer submit_patch with a corrected raw unified diff.
"""
                        continue

                    if action is None:
                        transcript += """
The previous response was not valid JSON and did not contain a recognizable patch. Reply with one valid JSON tool call or a raw unified diff patch.
"""
                        continue

                    save_json(out / f"step_{step}_action.json", action)

                    if action.get("action") == "done":
                        transcript += """
Do not finish. Submit a patch using submit_patch.
"""
                        continue

                    if action.get("action") != "tool":
                        transcript += """
Invalid response. Use action=tool.
"""
                        continue

                    tool, args = norm(action.get("tool"), action.get("arguments", {}) or {})

                    if tool in ["validate_patch", "read_validation"]:
                        transcript += """
Validation is automatic. Submit a patch using submit_patch.
"""
                        continue

                    if step >= max_steps - 2 and tool != "submit_patch":
                        transcript += """
Enough evidence has been read. Submit a patch now using submit_patch. The last step will force a patch submission.
"""

                    if tool == "submit_patch":
                        args.update({"condition": "C4", "temperature_label": tl, "round_id": rnd})

                    obs = await call_tool(mcp, tool, args)
                    save_text(out / f"step_{step}_{tool}_output.txt", obs)

                    if tool == "submit_patch":
                        submitted = True
                        submitted_any = True
                        save_text(
                            out / "validation_response.json",
                            await call_tool(
                                mcp,
                                "validate_patch",
                                {"condition": "C4", "temperature_label": tl, "round_id": rnd},
                            ),
                        )
                        validation_text = await call_tool(
                            mcp,
                            "read_validation",
                            {"condition": "C4", "temperature_label": tl, "round_id": rnd},
                        )
                        save_text(out / "validation_full.txt", validation_text)
                        final = classify(validation_text)
                        if final == "passed" or step == max_steps:
                            break
                        submitted = False
                        transcript += f"""
The submitted patch was validated and rejected. You must correct it and submit a new patch.
Validation result: {final}
Validation feedback:
{validation_text[:int(CFG['evidence_limits']['tool_observation_chars'])]}

Next response must be one JSON tool call. Prefer submit_patch with a corrected raw unified diff.
"""
                        continue

                    transcript += f"""
Tool call:
{json.dumps(action)}

Tool result:
{obs[:int(CFG['evidence_limits']['tool_observation_chars'])]}
"""

                if not submitted_any and final != "request_or_pipeline_error":
                    final = "no_patch_submitted"

                save_json(
                    stfile,
                    {
                        "done": True,
                        "condition": "C4",
                        "temperature": temp,
                        "temperature_label": tl,
                        "round_id": rnd,
                        "status": final,
                        "patch_submitted": submitted_any,
                        "forced_submit_enabled": force_last,
                        "validation_exists": "VALIDATION_STATUS=" in validation_text,
                        "validation_text": validation_text,
                        "manual_edit": "none",
                    },
                )

                previous = validation_text


            save_json(
                final_file,
                {
                    "done": True,
                    "condition": "C4",
                    "temperature": temp,
                    "temperature_label": tl,
                    "final_status": final,
                    "manual_edit": "none",
                },
            )

def load_summary(cond,tl,r):
    p=RUNS/cond/tl/f"round_{r}"/"validation_summary.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
def interp(v,f):
    if v=="passed": return "The patch was applicable and the selected tests passed."
    if f=="malformed_patch": return "The model produced malformed unified diff syntax; the pipeline rejected it before git apply."
    if f=="patch_not_applicable": return "The patch syntax was valid, but git could not apply it to the target source tree."
    if f=="failed_tests": return "The patch was applicable, but the selected tests still failed."
    if f=="no_effect_patch": return "The patch was rejected because it had no real code change."
    if f=="invalid_before_tests_pass": return "The run was rejected because the selected test was already passing before patching."
    if f=="no_patch_submitted": return "The tool-use loop did not submit a patch within the step budget."
    if f=="request_or_pipeline_error": return "The model request or pipeline step did not complete."
    if f=="validation_error": return "The validation tool produced an internal validation error and saved the validation log."
    return "No completed validation artifact was available for this run."
def row(cond,temp,tl,r,s):
    if s:
        q=s.get("code_quality",{}); v=s.get("validation_status",""); f=s.get("failure_type","")
        return {"case_id":CASE_ID,"project":CFG["project"],"bug_id":CFG["bug_id"],"model":MODEL,"condition":cond,"temperature":temp,"temperature_label":tl,"round_id":r,"validation_status":v,"failure_type":f,"apply_mode":s.get("apply_mode",""),"apply_exit_code":s.get("apply_exit_code",""),"patch_bytes":s.get("patch_bytes",""),"before_pylint_messages":q.get("before_pylint_messages",""),"after_pylint_messages":q.get("after_pylint_messages",""),"before_smell_count":q.get("before_smell_count",""),"after_smell_count":q.get("after_smell_count",""),"before_cc_max":q.get("before_cc_max",""),"after_cc_max":q.get("after_cc_max",""),"before_cc_mean":q.get("before_cc_mean",""),"after_cc_mean":q.get("after_cc_mean",""),"before_maintainability_index":q.get("before_maintainability_index",""),"after_maintainability_index":q.get("after_maintainability_index",""),"before_tests_fail":q.get("before_tests_fail",""),"patch_has_real_code_change":q.get("patch_has_real_code_change",""),"patch_normalized":q.get("patch_normalized",""),"patch_format_errors":q.get("patch_format_errors",""),"interpretation":interp(v,f)}
    sp=RUNS/cond/tl/f"round_{r}"/"status.json"; st={}
    if sp.exists():
        try: st=json.loads(sp.read_text(encoding="utf-8"))
        except Exception: pass
    f={"no_patch_submitted":"no_patch_submitted","request_or_pipeline_error":"request_or_pipeline_error"}.get(st.get("status"),"no_validation_log"); v="not_completed"
    return {"case_id":CASE_ID,"project":CFG["project"],"bug_id":CFG["bug_id"],"model":MODEL,"condition":cond,"temperature":temp,"temperature_label":tl,"round_id":r,"validation_status":v,"failure_type":f,"apply_mode":"","apply_exit_code":"","patch_bytes":"","before_pylint_messages":"","after_pylint_messages":"","before_smell_count":"","after_smell_count":"","before_cc_max":"","after_cc_max":"","before_cc_mean":"","after_cc_mean":"","before_maintainability_index":"","after_maintainability_index":"","before_tests_fail":"","patch_has_real_code_change":"","patch_normalized":"","patch_format_errors":"","interpretation":interp(v,f)}
def rank(r): return 0 if r["validation_status"]=="passed" else 1 if r["failure_type"]=="failed_tests" else 2 if r["failure_type"]=="patch_not_applicable" else 3 if r["failure_type"]=="malformed_patch" else 4 if r["failure_type"]=="no_patch_submitted" else 5
def collect_results():
    rows=[]
    reps = int(CFG.get("direct_repetitions", CFG.get("experiment_repetitions", 1)))
    c4_reps = int(CFG.get("c4_repetitions", CFG.get("max_rounds", 1)))
    for cond in CFG["direct_conditions"]:
        for temp in CFG["temperatures"]:
            tl=temp_label(temp)
            for r in range(1, reps + 1):
                rows.append(row(cond,temp,tl,r,load_summary(cond,tl,r)))
    for temp in CFG["tool_temperatures"]:
        tl=temp_label(temp)
        for r in range(1, c4_reps + 1):
            rows.append(row("C4",temp,tl,r,load_summary("C4",tl,r)))
    REPORTS.mkdir(parents=True, exist_ok=True); RUNS.mkdir(parents=True, exist_ok=True)
    if not rows:
        rows.append(row("none", "", "", 1, None))
    with (REPORTS/"results_by_run.csv").open("w",newline="",encoding="utf-8") as f: w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    save_json(REPORTS/"results_by_run.json",{"rows":rows}); best=[]
    for cond in CFG["conditions"]:
        cr=[x for x in rows if x["condition"]==cond]; cr.sort(key=rank); best.append(cr[0] if cr else row(cond,"","",1,None))
    with (REPORTS/"results_by_condition.csv").open("w",newline="",encoding="utf-8") as f: w=csv.DictWriter(f,fieldnames=list(best[0].keys())); w.writeheader(); w.writerows(best)
    save_text(REPORTS/"evaluation_report.md", "# Evaluation report\n\n"+"\n".join(f"- {r['condition']} {r['temperature_label']} r{r['round_id']}: {r['validation_status']} / {r['failure_type']}" for r in rows)+"\n")
    save_text(RUNS/"summary_report.txt", "\n".join(f"{r['condition']} {r['temperature_label']} r{r['round_id']} {r['validation_status']} {r['failure_type']}" for r in rows)+"\n")

def bundle():
    stamp=time.strftime("%Y%m%d_%H%M%S"); bd=REPORTS/f"bundle_{stamp}"; bd.mkdir(parents=True,exist_ok=True)
    for folder in ["config","src","scripts","docker","evidence","runs"]:
        src=BASE/folder
        if src.exists(): shutil.copytree(src,bd/folder,dirs_exist_ok=True)
    report_dir=bd/"reports"; report_dir.mkdir(parents=True,exist_ok=True)
    if REPORTS.exists():
        for item in REPORTS.iterdir():
            if item.is_file(): shutil.copy2(item, report_dir/item.name)
    for name in ["requirements-host.txt","README.md"]:
        if (BASE/name).exists(): shutil.copy2(BASE/name, bd/name)
    save_text(bd/"environment_report.txt","python\n"+os.popen("python --version").read()+"\ndocker\n"+os.popen("docker --version").read())
    man=["path,size,sha256"]
    for p in bd.rglob("*"):
        if p.is_file(): man.append(f"{p.relative_to(bd)},{p.stat().st_size},{hashlib.sha256(p.read_bytes()).hexdigest()}")
    save_text(bd/"MANIFEST_SHA256.csv","\n".join(man)+"\n"); shutil.make_archive(str(bd),"zip",bd); print("bundle="+str(bd)+".zip")
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("action", choices=["precheck","direct","tool","collect","bundle","all"]); a=ap.parse_args(); c=client() if a.action in ["direct","tool","all"] else None
    if a.action=="precheck": asyncio.run(precheck_case())
    elif a.action=="direct": asyncio.run(run_direct(c))
    elif a.action=="tool": asyncio.run(run_tool_loop(c))
    elif a.action=="collect": collect_results()
    elif a.action=="bundle": bundle()
    elif a.action=="all": asyncio.run(run_direct(c)); asyncio.run(run_tool_loop(c)); collect_results(); bundle()
if __name__=="__main__": main()
