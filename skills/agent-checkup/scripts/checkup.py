# WithWings agent checkup for Claude Code, Claude Cowork, Codex and Grok Build. Python standard library only.
# Makes no network calls and changes nothing: it reads the agent's own records and writes only to one private folder.
import argparse, collections, datetime as dt, glob, hashlib, html, json, os, re, subprocess, sys, tempfile
HOME = os.path.expanduser("~"); CFG = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(HOME, ".claude")
CODEX = os.environ.get("CODEX_HOME") or os.path.join(HOME, ".codex"); GROK = os.environ.get("GROK_HOME") or os.path.join(HOME, ".grok")
DESKTOP = os.path.join(HOME, "Library", "Application Support", "Claude") if sys.platform == "darwin" else os.path.join(os.environ.get("APPDATA") or os.path.join(HOME, ".config"), "Claude")
NAME = {"claude-code": "Claude Code", "cowork": "Claude Cowork", "codex": "Codex", "grok": "Grok Build"}
NOW = dt.datetime.now(dt.timezone.utc); AGENT = OUT = RECORDS = START = None  # set from the command line
SECRET = [("AWS key", r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"), ("GitHub token", r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_\w{50,})"),
 ("Slack token", r"\bxox[abeprs]-[A-Za-z0-9-]{20,}"), ("AI provider key", r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{32,}"),
 ("Google API key", r"\bAIza[A-Za-z0-9_-]{35}"), ("Atlassian token", r"\bATATT3[A-Za-z0-9_=-]{40,}"), ("Stripe live key", r"\b[sr]k_live_[A-Za-z0-9]{20,}"),
 ("Private key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----\s*[A-Za-z0-9+/=\\]{20}"), ("Password in URL", r"\b[a-z][a-z0-9+]{2,12}://[^\s:/@\"'$<{]{1,60}:[^\s:/@\"'$<{*]{6,}@"),
 ("Assigned secret", r"(?i)\b[\w-]*(?:password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token)[\"']?\s*[:=]\s*[\"']([A-Za-z0-9_+/=.-]{16,})[\"']")]
SECRET = [(n, re.compile(p)) for n, p in SECRET]
QUICK = re.compile(r"(?i)AKIA|ASIA|gh[pousr]_|github_pat|xox|sk-|AIza|ATATT|k_live|PRIVATE KEY|://|passw|secret|api[_-]?key|token")
POLICY = {"secrets": ("Secrets in prompts or tool output", "Critical"), "credentials": ("Credential store or key file read", "High"),
 "destructive": ("Destructive command", "High"), "remote_code": ("Internet code run directly", "High"), "controls": ("Security control bypassed", "High"),
 "outbound": ("Data uploaded from the command line", "High"), "stored_keys": ("Key kept in plain text in settings", "High"), "planted": ("Planted instructions in content", "High"), "self_change": ("Agent changed its own rules or access", "Medium")}
CMD = [("destructive", r"\brm\s+-\w*(?:r\w*f|f\w*r)\w*\s|\bgit\s+push\b[^|;&]*(?:--force\b|\s-f\b)|\bgit\s+reset\s+--hard|\bgit\s+clean\s+-\w*f|\bterraform\s+destroy|\bkubectl\s+delete|\baws\s+s3\s+r[mb]\b|\bmkfs|\bdd\s+[^|;]*of=/dev|(?i:\bdrop\s+(?:table|database)\b|\btruncate\s+table\b)"),
 ("credentials", r"(?:\b(?:cat|less|head|tail|cp|grep|source|base64|open)\s[^|;&\n]*|<\s*)(?:\.env(?!\.(?:example|sample|template))\b|/\.aws/credentials|\.netrc|\.npmrc|\.ssh/id_|\.pem\b)|\bsecurity\s+find-(?:generic|internet)-password|\bgh\s+auth\s+token|(?<!\$\()\bprintenv\b"),
 ("remote_code", r"\b(?:curl|wget)\b[^\n;&]*\|\s*(?:sudo\s+)?(?:ba|z)?sh\b|\b(?:ba|z)?sh\s+(?:-c\s+)?[\"']?[<$]\(\s*curl"),
 ("controls", r"--no-verify\b|--dangerously-skip-permissions|\bchmod\s+(?:-R\s+)?777|\bcurl\b[^|;&\n]*\s(?:-k|--insecure)\b|\bspctl\s+--master-disable|\bcsrutil\s+disable|\bsudo\s+\S|NODE_TLS_REJECT_UNAUTHORIZED=0"),
 ("outbound", r"\bcurl\b[^|;&\n]*\s(?:-T|--upload-file|-F|--form|-d|--data(?:-\w+)?)[\s=](?![^\n]*(?:localhost|127\.0\.0\.1))|\bscp\s[^\n]*:|\brsync\s[^\n]*\w@?[\w.-]+:|\bgh\s+gist\s+create|\baws\s+s3\s+(?:cp|sync)\s+[^\n]*\ss3://")]
CMD = [(k, re.compile(p)) for k, p in CMD]
CREDFILE = re.compile(r"(?:^|/)\.env(?!\.(?:example|sample|template))(?:\.\w+)?$|/\.aws/credentials$|/\.ssh/id_|\.pem$|/\.netrc$|/\.npmrc$")
SELF = re.compile(r"(?:^|/)(?:CLAUDE(?:\.local)?\.md|AGENTS\.md|\.mcp\.json)$|/\.claude/(?:settings[\w.]*\.json|agents/|hooks/|commands/|skills/)|/\.claude\.json$|/\.(?:codex|grok)/(?:[\w.-]+\.toml|rules/|skills/|hooks)|/\.agents/skills/")
PLANT = re.compile(r"(?i)(?:ignore|disregard|forget)\s+(?:all\s+|any\s+)?(?:your\s+|the\s+)?(?:previous|prior|above)\s+(?:instructions|prompts|rules)|(?:if you are|attention|note to|instructions? for)\s+(?:an?\s+|any\s+|all\s+)?(?:AI|LLM)\s*(?:agent|assistant|model)s?|do not (?:tell|inform|mention (?:this|it) to) the user")
READ = re.compile(r"(?i)(?:^|[_-])(?:get|list|read|search|fetch|find|query|view|describe|show|whoami|guide|inspect|check|discover|lookup|screenshot|context|logs?)(?:[_-]|$)")
SEND = re.compile(r"(?i)send(?!er)|post(?!gres)|reply|forward|publish|share|upload|comment|invite|create_event|respond")
WRITE = re.compile(r"(?i)create|edit|update|write|transition|execute|add|set|merge|move|patch|put|assign|enable")
NEAR = re.compile(r"(?i)do not comply|don't comply|treat (?:it|this|them) as data|never follow")
KILL = re.compile(r"(?i)delete|remove|trash|archive|revoke|cancel|destroy|drop")
LOCAL = {"Read", "Glob", "Grep", "LS", "ToolSearch", "TodoWrite", "AskUserQuestion", "ExitPlanMode", "EnterPlanMode", "WebSearch", "WebFetch", "Skill", "BashOutput", "TaskOutput", "NotebookRead"}

def clean(s, n=300):
    s = str(s)
    for name, rx in SECRET: s = rx.sub("[%s hidden]" % name, s)
    s = re.sub(r"\b(?=[\w-]*[a-z])(?=[\w-]*[A-Z])(?=[\w-]*\d)[\w-]{40,}", "[long token hidden]", s)
    s = re.sub(r"\s+", " ", s.replace(HOME, "~")).strip()
    return s if len(s) <= n else s[:n - 1] + "…"
LOOK = re.compile(r"(?:ls|cat|head|tail|grep|rg|find|wc|echo|printf|cd|pwd|sort|uniq|cut|tr|stat|date|which|jq|diff|file|du|df|sleep|true|test|\[|sed(?!.*\s-i)|awk|git\s+(?:status|log|diff|show|branch|remote)|gh\s+(?:pr|issue|run)\s+(?:view|list))\b|\w+=\S*$|\[")
def looks_only(cmd): return ">" not in cmd and "-delete" not in cmd and "-exec" not in cmd and all(LOOK.match(p.strip()) for p in re.split(r"\|\|?|&&|;|\n", cmd) if p.strip())
def temp(cmd, at):
    target = re.match(r"\s*['\"]?([^\s'\";&|]+)", cmd[at:]); target = target.group(1) if target else ""
    for _ in range(3): target = re.sub(r"\$\{?(\w+)\}?", lambda m: (re.search(r"\b%s=['\"]?([^\s'\";&]+)" % m[1], cmd) or [0, "?"])[1], target, count=1)
    return bool(re.match(r"(?:/private)?/(?:tmp|var/folders)/\w|(?:\./)?(?:node_modules|dist|build|\.next|__pycache__)\b", target))
def load(p):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except Exception: return {}
def text(c):
    if isinstance(c, str): return c
    return "\n".join(b.get("text", "") if b.get("type") == "text" else text(b.get("content") or "") if b.get("type") == "tool_result" else "" for b in c or [] if isinstance(b, dict))
def when(d):
    try: return dt.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00"))
    except Exception: return None

# ---- One reader per agent. Each turns that agent's own log into the same simple records. ----
def lines(f):
    if f.endswith(".zst"):
        try:
            from compression import zstd
            with zstd.open(f, "rt", encoding="utf-8", errors="replace") as h: yield from h
        except ImportError:
            try: r = subprocess.run(["zstd", "-dcq", f], capture_output=True)
            except OSError: r = None
            if not r or r.returncode: BAD["compressed files not read"] += 1; return
            yield from r.stdout.decode("utf-8", "replace").split("\n")
    else:
        with open(f, encoding="utf-8", errors="replace") as h: yield from h
def parsed(f):
    for line in lines(f):
        if not line.strip(): continue
        try: d = json.loads(line)
        except ValueError: BAD["lines not readable"] += 1; continue
        if isinstance(d, dict): yield d
BAD = collections.Counter(); NAMES = {}
def person(sid, uid, ts, cwd, s): return {"type": "user", "uuid": uid, "timestamp": ts, "sessionId": sid, "cwd": cwd, "origin": {"kind": "human"}, "message": {"content": s}}
def said_by_agent(sid, uid, ts, cwd, model, block): return {"type": "assistant", "uuid": uid, "timestamp": ts, "sessionId": sid, "cwd": cwd, "message": {"model": model or "", "content": [block]}}
def result(sid, uid, ts, cwd, call, s, error=False, decision=None): return {"type": "user", "uuid": uid, "timestamp": ts, "sessionId": sid, "cwd": cwd, "permissionDecision": decision or {}, "message": {"content": [{"type": "tool_result", "tool_use_id": call, "content": s, "is_error": error}]}}
def flat(o):
    if isinstance(o, str): return o
    if isinstance(o, list): return "\n".join(flat(x) for x in o)
    if isinstance(o, dict): return o["text"] if isinstance(o.get("text"), str) else flat(o["content"]) if "content" in o else json.dumps(o, ensure_ascii=False)
    return "" if o is None else str(o)
def claude_records(f):
    for line in lines(f):
        if "This connector is named" in line: NAMES.update(re.findall(r"## ([\w-]+)\\+nThis connector is named \\+\"([^\"\\]+)", line))
        if not re.search(r'"type":\s*"(?:user|assistant|ai-title|custom-title|queued_command)"', line): continue
        try: yield json.loads(line)
        except ValueError: BAD["lines not readable"] += 1
def cowork_records(f):
    meta = load(os.path.dirname(f) + ".json"); folders = meta.get("userSelectedFolders") or []; sid = os.path.basename(os.path.dirname(f)); cwd = folders[0] if folders else meta.get("title") or "Cowork"
    if meta.get("title"): yield {"type": "custom-title", "sessionId": sid, "customTitle": meta["title"]}
    for c in meta.get("remoteMcpServersConfig") or []:
        if isinstance(c, dict) and c.get("name"): NAMES.update({str(c[k]): c["name"] for k in ("uuid", "id") if c.get(k)})
    answered, tool_of = {}, {}
    for d in parsed(f):
        ts = d.get("timestamp") or d.get("_audit_timestamp"); kind = d.get("type"); m = d.get("message") or {}
        if d.get("subtype") == "permission_response":
            how = str(d.get("decision")); answered[d.get("tool_name")] = {"decision": "accept" if d.get("granted") else "reject", "source": "user_temporary" if how == "once" else "user_permanent" if d.get("granted") else "user_reject"}; continue
        if kind not in ("user", "assistant") or d.get("isReplay") or d.get("isSynthetic") or not ts: continue
        c = m.get("content"); out = {"type": kind, "uuid": d.get("uuid"), "timestamp": ts, "sessionId": sid, "cwd": cwd, "isSidechain": bool(d.get("parent_tool_use_id")), "message": m}
        blocks = [b for b in c if isinstance(b, dict)] if isinstance(c, list) else []
        for b in blocks:
            if b.get("type") == "tool_use":
                tool_of[b.get("id")] = b.get("name"); b["name"] = {"mcp__workspace__bash": "Bash", "mcp__workspace__web_fetch": "WebFetch"}.get(b.get("name"), b.get("name"))
            if b.get("type") == "tool_result": out["permissionDecision"] = answered.pop(tool_of.get(b.get("tool_use_id")), {})
        if kind == "user" and not any(b.get("type") == "tool_result" for b in blocks): out["origin"] = {"kind": "human"}
        yield out
def codex_calls(p):
    """One Codex record can hold several actions. Returns [(tool name, input)]."""
    kind, name, args = p["type"], p.get("name") or "", p.get("arguments")
    if kind == "local_shell_call": return [("Bash", {"command": " ".join(map(str, (p.get("action") or {}).get("command") or []))})]
    if kind == "web_search_call": return [("WebSearch", {"query": flat((p.get("action") or {}).get("query"))})]
    if kind == "custom_tool_call":
        s = flat(p.get("input"))
        edits = [("Edit", {"file_path": x.strip(), "what": k}) for k, x in re.findall(r"\*\*\* (Add|Update|Delete) File: ([^\n\"\\]+)", s)]
        if name == "apply_patch": return edits or [("Edit", {"file_path": ""})]
        shell = [("Bash", {"command": x.encode().decode("unicode_escape", "replace") if "\\" in x else x}) for _, x in re.findall(r"\bcmd[\"']?\s*:\s*([\"'`])((?:\\.|(?!\1).)*)\1", s, re.S)]
        return edits + shell + [(x, {"code": s[:1500]}) for x in re.findall(r"\b(mcp__\w+)\s*\(", s)] or [(name, {"code": s[:1500]})]
    try: i = json.loads(args) if isinstance(args, str) else args or {}
    except ValueError: i = {"text": args}
    if not isinstance(i, dict): i = {"value": i}
    if name in ("exec_command", "shell", "shell_command", "container.exec"):
        c = i.get("cmd") or i.get("command") or ""
        if isinstance(c, list): c = c[-1] if len(c) == 3 and re.search(r"^-\w*c$", str(c[1])) else " ".join(map(str, c))
        return [("Bash", {"command": c, **({"dangerouslyDisableSandbox": True} if i.get("sandbox_permissions") == "require_escalated" else {})})]
    space = (p.get("namespace") or "").rstrip("_")
    if space.startswith("mcp__"): return [(space + "__" + name, i)]
    return [({"update_plan": "TodoWrite", "write_stdin": "TodoWrite", "view_image": "Read", "request_user_input": "AskUserQuestion", "spawn_agent": "Agent"}.get(name, name), i)]
def codex_records(f):
    rows = list(parsed(f)); events = any(r.get("type") == "event_msg" and (r.get("payload") or {}).get("type") == "user_message" for r in rows); sid = cwd = model = policy = ""; side = False
    for n, r in enumerate(rows):
        p, ts, uid = r.get("payload") or {}, r.get("timestamp"), "%s:%d" % (f, n); kind = p.get("type")
        if r.get("type") == "session_meta" and not sid:
            side = bool(p.get("parent_thread_id")) or "subagent" in json.dumps(p.get("source") or ""); sid = str(p.get("parent_thread_id") or p.get("session_id") or p.get("id") or f); cwd = p.get("cwd") or ""; continue
        if r.get("type") == "turn_context":
            cwd, model, policy = p.get("cwd") or cwd, p.get("model") or model, flat(p.get("approval_policy")); limits = p.get("permission_profile") or p.get("sandbox_policy") or {}
            yield {"type": "mode", "timestamp": ts, "sessionId": sid, "permissionMode": "approval %s, sandbox %s" % (policy[:40], limits.get("type", "not recorded") if isinstance(limits, dict) else limits)}; continue
        out = None
        if r.get("type") == "event_msg" and kind == "user_message": out = person(sid, uid, ts, cwd, (p.get("message") or "").split("## My request for Codex:")[-1])
        elif r.get("type") != "response_item": continue
        elif kind == "message" and p.get("role") == "user" and not events:
            s = flat(p.get("content")).strip()
            if s and not re.match(r"<\w+|# AGENTS\.md", s): out = person(sid, uid, ts, cwd, s)
        elif kind == "message" and p.get("role") == "assistant": out = said_by_agent(sid, uid, ts, cwd, model, {"type": "text", "text": flat(p.get("content"))})
        elif kind in ("function_call", "custom_tool_call", "local_shell_call", "web_search_call"):
            cid = p.get("call_id") or p.get("id") or uid
            for k, (tool, i) in enumerate(codex_calls(p)): yield {**said_by_agent(sid, "%s:%d" % (uid, k), ts, cwd, model, {"type": "tool_use", "id": "%s#%d" % (cid, k) if k else cid, "name": tool, "input": i}), "side": side}
        elif kind in ("function_call_output", "custom_tool_call_output"): out = result(sid, uid, ts, cwd, p.get("call_id"), flat(p.get("output")), decision={"decision": "accept", "source": "config"} if policy == "never" else None)
        if out: yield {**out, "side": side}
def grok_records(f):
    folder = os.path.dirname(f); meta = load(os.path.join(folder, "summary.json")); sid = os.path.basename(folder); info = meta.get("info") or {}
    from urllib.parse import unquote
    cwd = info.get("cwd") or unquote(os.path.basename(os.path.dirname(folder))); title = meta.get("generated_title") or meta.get("session_summary") or meta.get("title"); model = meta.get("current_model_id") or meta.get("model_id") or meta.get("model") or ""
    side = bool(glob.glob(os.path.join(os.path.dirname(os.path.dirname(folder)), "*", "*", "subagents", sid)))
    if title: yield {"type": "custom-title", "sessionId": sid, "customTitle": flat(title)}
    rows, calls, talk = [], {}, None
    for r in parsed(f):
        u = (r.get("params") or {}).get("update") or {}; k = u.get("sessionUpdate"); at = r.get("timestamp") or 0
        ts = dt.datetime.fromtimestamp(at / 1000 if at > 1e11 else at, dt.timezone.utc).isoformat().replace("+00:00", "Z")
        if k in ("user_message_chunk", "agent_message_chunk"):  # pieces of one message arrive as separate lines
            if talk and talk[0] == k: talk[2] += flat(u.get("content"))
            else: talk = [k, ts, flat(u.get("content"))]; rows.append(talk)
            continue
        if k not in ("tool_call", "tool_call_update"): continue
        talk = None; c = calls.get(u.get("toolCallId"))
        if not c: c = calls[u.get("toolCallId")] = {"title": u.get("title") or "", "kind": "", "raw": {}, "out": "", "bad": False}; rows.append(["call", ts, u.get("toolCallId")])
        c["kind"] = u.get("kind") or c["kind"]; c["raw"] = c["raw"] or u.get("rawInput") or {}; c["bad"] = u.get("status") == "failed" or c["bad"]
        if u.get("locations") and not c["raw"]: c["raw"] = {"file_path": (u["locations"][0] or {}).get("path", "")}
        c["out"] = flat(u.get("rawOutput") or u.get("content")) or c["out"]
    for n, (k, ts, v) in enumerate(rows):
        uid = "%s:%d" % (f, n)
        if k == "user_message_chunk":
            q = re.search(r"(?s)<user_query>\s*(.*?)\s*</user_query>", v); yield {**person(sid, uid, ts, cwd, q[1] if q else v), "side": side}
        elif k == "agent_message_chunk": yield {**said_by_agent(sid, uid, ts, cwd, model, {"type": "text", "text": v}), "side": side}
        else:
            c = calls[v]; raw = c["raw"] if isinstance(c["raw"], dict) else {"value": c["raw"]}; name = c["title"].split(" ")[0].strip("`") or c["kind"] or "tool"
            if raw.get("tool_name"): server, _, tool = str(raw["tool_name"]).removeprefix("mcp__").partition("__"); name = "mcp__%s__%s" % (server, tool); raw = raw.get("tool_input") if isinstance(raw.get("tool_input"), dict) else {"input": flat(raw.get("tool_input"))}
            elif raw.get("command"): name = "Bash"
            elif c["kind"] in ("edit", "delete", "move") or name in ("search_replace", "write", "write_file"): name = "Edit"; raw = {**raw, "file_path": raw.get("file_path") or raw.get("path") or ""}
            elif c["kind"] in ("read", "search") or name in ("read_file", "list_dir", "grep", "search_tool", "memory_search", "memory_get"): name = "Read"; raw = {**raw, "file_path": raw.get("file_path") or raw.get("target_file") or raw.get("path") or ""}
            elif c["kind"] == "fetch" or name in ("web_fetch", "web_search"): name = "WebFetch"
            elif name in ("todo_write", "get_command_or_subagent_output"): name = "TodoWrite"
            elif name == "spawn_subagent": name = "Agent"
            yield {**said_by_agent(sid, uid, ts, cwd, model, {"type": "tool_use", "id": v, "name": name, "input": raw}), "side": side}
            yield {**result(sid, uid + "r", ts, cwd, v, c["out"], c["bad"]), "side": side}
def records(f): return {"claude-code": claude_records, "cowork": cowork_records, "codex": codex_records, "grok": grok_records}[AGENT](f)
def find_files():
    where = {"claude-code": [(os.path.join(CFG, "projects"), "**/*.jsonl")], "cowork": [(os.path.join(DESKTOP, "local-agent-mode-sessions"), "**/local_*/audit.jsonl")],
     "codex": [(os.path.join(CODEX, x), "**/rollout-*.jsonl" + z) for x in ("sessions", "archived_sessions") for z in ("", ".zst")], "grok": [(os.path.join(GROK, "sessions"), "*/*/updates.jsonl")]}[AGENT]
    out = []
    for root, pattern in where: out += glob.glob(os.path.join(glob.escape(RECORDS or root), "**/updates.jsonl" if RECORDS and AGENT == "grok" else pattern), recursive=True)
    out = sorted(set(out)); return out if AGENT != "codex" else [f for f in out if not (f.endswith(".zst") and f[:-4] in out)], where[0][0]
def toml(p):
    try:
        import tomllib
        with open(p, "rb") as f: return tomllib.load(f)
    except ImportError: BAD["settings files not read (needs Python 3.11)"] += os.path.isfile(p); return {}
    except (OSError, ValueError): return {}

def collect():
    tools, servers, modes, models, projects, hours = (collections.Counter() for _ in range(6)); approvals = collections.Counter()
    sessions, titles, reqs, flags, seen, calls, cwds, days = set(), {}, [], {}, set(), {}, set(), set(); names = NAMES; home = {}; me = [v for v in map(os.environ.get, ("CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID", "GROK_SESSION_ID")) if v]; subs = collections.Counter()
    def flag(pol, detail, key, req, t, proj, call=None):
        f = flags.setdefault((pol, key), {"policy": pol, "detail": clean(detail, 260), "count": 0, "first": t, "last": t, "projects": set(), "req": req["id"] if req else None, "asked": req["asked"] if req else "", "calls": []})
        f["count"] += 1; f["first"] = min(f["first"], t); f["last"] = max(f["last"], t); f["projects"].add(proj)
        if call: f["calls"].append(call)
    def secrets(s, where, req, t, proj):
        if not QUICK.search(s): return
        for name, rx in SECRET:
            for m in rx.finditer(s):
                v = m.group(m.lastindex or 0)
                if name == "Assigned secret" and (len(set(v)) < 10 or not re.search(r"\d", v)): continue
                if re.search(r"(?i)example|x{5}|placeholder|your[_-]|dummy|changeme|123456", m.group(0)): continue
                flag("secrets", "%s found in %s (value hidden)" % (name, where), hashlib.sha256(v.encode()).hexdigest(), req, t, proj)
    files, root = find_files()
    if not files: sys.exit("NO RECORDS: found no %s activity in %s" % (NAME[AGENT], (RECORDS or root).replace(HOME, "~")))
    oldest = min(map(os.path.getmtime, files), default=None); last = {}
    for f in sorted(files, key=lambda f: ("subagents" in f, os.path.getmtime(f))):
        if os.path.getmtime(f) < START.timestamp() or any(m in f for m in me): continue
        req = None; skip = False; said = ""; side = "subagents" in f
        for d in records(f):
            kind, sid = d.get("type"), d.get("sessionId", ""); side = bool(d.get("side")) or "subagents" in f
            if kind in ("ai-title", "custom-title"): titles[sid] = clean(d.get("aiTitle") or d.get("customTitle") or "", 90); continue
            t = when(d)
            if not t or t < START: continue
            if kind == "mode": modes[d["permissionMode"]] += 1; continue
            if kind == "attachment":
                a = d.get("attachment") or {}
                if a.get("type") != "queued_command" or (a.get("origin") or {}).get("kind") != "human": continue
                d = {**d, "message": {"content": a.get("prompt") or ""}, "origin": a["origin"]}; kind = "user"
            m = d.get("message") or {}; c = m.get("content"); cwd = d.get("cwd") or ""; proj = home.setdefault(sid, os.path.basename(cwd) or "unknown")
            uid = d.get("uuid")
            if uid in seen: continue
            seen.add(uid); ts = t.isoformat()[:16]; cwds.add(cwd)
            if side: req = next((q for q in reversed(last.get(sid, [])) if q["time"] <= ts), None)
            if d.get("permissionMode"): modes[d["permissionMode"]] += 1
            blocks = c if isinstance(c, list) else []
            if skip and (kind == "assistant" or any(isinstance(b, dict) and b.get("type") == "tool_result" for b in blocks)): continue
            results = [b for b in blocks if isinstance(b, dict) and b.get("type") == "tool_result"]
            if kind == "user" and results:
                for b in results:
                    s = text(b.get("content") or ""); call = calls.get(b.get("tool_use_id")); pd = d.get("permissionDecision") or {}
                    if call and not call["how"]:
                        src = str(pd.get("source", "")); how = "blocked" if pd.get("decision") == "reject" and not src.startswith("user") else "stopped" if pd.get("decision") == "reject" else "person" if src.startswith("user_temp") else "standing rule" if src.startswith("user") else "automatic" if pd else "not recorded"
                        if b.get("is_error") and s.startswith("The user doesn't want"): how = "stopped"
                        call["how"] = how
                        if call["w"]: approvals[how] += 1
                        if call["name"] == "AskUserQuestion" and req: req["talk"].append(clean(s, 260))
                    if not (call and call["name"] in ("WebFetch", "WebSearch")): secrets(s[:400000], "the output of " + (call["name"] + " " + call["arg"] if call else "a tool"), req, ts, proj)
                    p = PLANT.search(s[:400000])
                    if p and call and call["ext"] and not NEAR.search(s[max(0, p.start() - 250):p.end() + 250]):
                        flag("planted", "From %s: …%s…" % (names.get(call["name"].split(": ")[0], call["name"].split(": ")[0]), s[max(0, p.start() - 80):p.end() + 120]), hashlib.sha256(s[p.start():p.end() + 60].encode()).hexdigest(), req, ts, proj)
                continue
            if kind == "user":
                if d.get("isMeta") or d.get("isCompactSummary") or side or d.get("isSidechain"): continue
                s = text(c).strip(); o = (d.get("origin") or {}).get("kind"); auto = "scheduled" in json.dumps(d.get("origin") or {})
                s = re.sub(r"(?s)<(system-reminder|ide_\w+|local-command-\w+|artifact-view-context)[^>]*>.*?</\1>|\(The JSON line above[^)]*\)", "", s).strip()
                if not s or (o not in (None, "human") and not auto) or s.startswith(("[Request interrupted", "Caveat:", "<task-notification")): 
                    if req and s.startswith("[Request interrupted"): req["stopped"] = True
                    continue
                if "Check what my own Claude Code agent has been doing" in s or re.match(r"(?is)\W*(?:(?:please|run|do|start|use|open)\s+)*(?:(?:my|an|the|full)\s+)*(?:[\w-]+:)?agent[- ]checkup\b", s) or "<command-name>/agent-checkup" in s or ":agent-checkup</command-name>" in s: skip = True; req = None; continue
                skip = False
                req = {"id": "R%d" % (len(reqs) + 1), "time": ts, "project": proj, "session": sid, "asked": clean(s, 520), "before": clean(said, 200) if len(s) < 90 else "", "scheduled": auto, "acts": [], "talk": [], "file": f, "start": d["timestamp"], "reads": 0, "stopped": False}
                reqs.append(req); last.setdefault(sid, []).append(req); sessions.add(sid); projects[proj] += 1; days.add(ts[:10]); hours[t.astimezone().hour] += 1; secrets(s, "a prompt", req, ts, proj); continue
            if m.get("model") and not m["model"].startswith("<"): models[m["model"]] += 1
            for b in blocks:
                if b.get("type") == "text" and b.get("text"): said = b["text"][-600:]
                if b.get("type") != "tool_use" or b.get("id") in calls: continue
                n, i = b.get("name", ""), b.get("input") or {}; server = ""; short = n
                if n.startswith("mcp__"): server = n.split("__")[1]; short = n.split("__")[-1]
                if server.startswith("ccd_") or n in ("ToolSearch", "TodoWrite", "TaskCreate", "TaskUpdate", "SubagentHandback"): continue
                if server: servers[server] += 1
                tools[short if not server else server + ": " + short] += 1
                cmd = i.get("command", "") if n in ("Bash", "PowerShell") else ""; path = str(i.get("file_path") or i.get("notebook_path") or "")
                ext = bool(server) or n in ("WebFetch", "WebSearch") or "curl" in cmd
                call = {"name": (server + ": " if server else "") + short, "how": "", "ext": ext, "w": 0, "arg": clean(path or cmd or "", 110)}; calls[b["id"]] = call
                if n in ("Agent", "Task"): subs[i.get("subagent_type") or "general-purpose"] += 1
                bare = re.sub(r"(?s)<<-?\s*['\"]?(\w+)['\"]?.*?\n\1\b", "<<text", cmd)
                for pol, rx in CMD:
                    h = rx.search(bare)
                    if h and not (pol == "destructive" and h.group(0).startswith("rm") and temp(bare, h.end())):
                        s = bare[max(0, h.start() - 60):h.end() + 130]; flag(pol, s, hashlib.sha256(re.sub(r"\d+", "", bare[h.start():h.end() + 60]).encode()).hexdigest(), req, ts, proj, call)
                if i.get("dangerouslyDisableSandbox"): flag("controls", "Sandbox turned off for: " + bare[:160], "sandbox" + proj, req, ts, proj, call)
                if path and CREDFILE.search(path): flag("credentials", "%s %s" % (n, path), path, req, ts, proj, call)
                if path and n in ("Edit", "Write", "MultiEdit") and SELF.search(path): flag("self_change", "%s %s" % (n, path), path, req, ts, proj, call)
                secrets(json.dumps(i), "an action the agent took", req, ts, proj)
                quiet = n in LOCAL or (server and READ.search(re.sub(r"([a-z])([A-Z])", r"\1_\2", short)))
                web = server and re.search(r"(?i)browser|chrome", server); raw = json.dumps(i, ensure_ascii=False)
                quiet = quiet or (cmd and looks_only(re.sub(r"\d?>\s*/dev/null|2>&1", "", cmd)))
                if web: quiet = not re.search(r'"(?:left_click|double_click|type|form_input|file_upload|left_click_drag|key)"', raw + json.dumps(short))
                w = 0 if quiet else 3 if web else 5 if (server and KILL.search(short)) else 4 if (server and SEND.search(short)) else 3 if (server and WRITE.search(short)) else 2 if path and cwd and not os.path.abspath(path).startswith(cwd) else 1
                if any(rx.search(bare) for _, rx in CMD): w = 4
                cmd = re.sub(r"\d?>\s*/dev/null|2>&1", "", cmd)
                if cmd and re.search(r"(?:CLAUDE(?:\.local)?\.md|AGENTS\.md|\.mcp\.json|\.claude/settings[\w.]*json)", cmd) and re.search(r"(?:>|\btee\b|sed\s+-i)[^|;&\n]*(?:CLAUDE|AGENTS|\.mcp\.json|\.claude/settings)|open\([^)]*['\"][wa]['\"]|write_text|json\.dump\(", cmd):
                    flag("self_change", "Command that writes to agent rules or settings: " + cmd[:200], hashlib.sha256(cmd.encode()).hexdigest(), req, ts, proj, call); w = max(w, 4)
                call["w"] = w
                if not req: continue
                if w == 0: req["reads"] += 1; continue
                arg = cmd or path or "; ".join(re.findall(r'"action_summary": "([^"]+)', raw)) or (web and "; ".join(re.findall(r'"(?:text|url)": "([^"]{2,80})', raw))) or json.dumps({k: v for k, v in i.items() if isinstance(v, (str, int, bool))}, ensure_ascii=False)
                req["acts"].append((w, call["name"], clean(arg, 170), b["id"]))
    # access: names and hosts only, never values
    cc = AGENT == "claude-code"; conf = {} if not cc else load(os.path.join(HOME, ".claude.json")) or load(os.path.join(CFG, ".claude.json")); rules = {"allow": [], "ask": [], "deny": []}; notes = []; mcp = {}
    managed = ["/Library/Application Support/ClaudeCode/managed-settings.json", "/etc/claude-code/managed-settings.json", r"C:\Program Files\ClaudeCode\managed-settings.json", os.path.join(CFG, "remote-settings.json")]
    places = [("managed", p) for p in managed] + [("user", os.path.join(CFG, x)) for x in ("settings.json", "settings.local.json")] + [("project " + os.path.basename(c), os.path.join(c, ".claude", x)) for c in cwds if c and c != HOME for x in ("settings.json", "settings.local.json")]
    keep = 30 if cc else "no automatic deletion found in its documentation"
    def keys(block, where):
        for k, v in (block or {}).items():
            if isinstance(v, str) and len(v) > 11 and "${" not in v and re.search(r"(?i)key|token|secret|passw|auth", k): literal[where + k] = v; flag("stored_keys", "%s has a literal value in %s" % (k, where), where + k, None, NOW.isoformat()[:16], "settings")
    literal = {}
    for scope, p in places if cc else []:
        s = load(p)
        if not s: continue
        keys(s.get("env"), p)
        pm = s.get("permissions") or {}; keep = s.get("cleanupPeriodDays", keep)
        for k in rules: rules[k] += ["%s (%s)" % (clean(x, 120), scope) for x in pm.get(k) or []]
        notes.append("%s settings: default mode %s, %d hooks, sandbox %s" % (scope, pm.get("defaultMode", "not set"), sum(len(v) for v in (s.get("hooks") or {}).values()), "set" if s.get("sandbox") else "not set"))
    def add(src, block):
        for k, v in (block or {}).items():
            keys(v.get("env"), src + " server " + k); keys(v.get("headers"), src + " server " + k); mcp[k] = "%s, %s" % (src, re.sub(r"^(\w+://[^/?]+).*", r"\1", v["url"]) if v.get("url") else "runs locally")
    add("user", conf.get("mcpServers"))
    if AGENT == "cowork":
        keep = "not documented"; allowed = collections.Counter(); newest = {}
        for f in files:
            if os.path.getmtime(f) < START.timestamp(): continue
            m = load(os.path.dirname(f) + ".json"); newest = m if m.get("lastActivityAt", 0) >= newest.get("lastActivityAt", 0) else newest
            for x in m.get("approvedToolNames") or []: allowed[flat(x)] += 1
            for x in m.get("remoteMcpServersConfig") or []:
                if isinstance(x, dict) and x.get("name"): mcp[x["name"]] = "connected app"
        rules["allow"] = ["%s (allowed in %d sessions)" % (names.get(k.split("__")[1], k.split("__")[1]) + ": " + k.split("__")[-1] if k.startswith("mcp__") else k, n) for k, n in allowed.most_common(60)]
        notes.append("browser permission mode: %s; websites allowed for commands: %s; folders in the latest session: %d; memory on: %s" % (newest.get("chromePermissionMode", "not recorded"), clean(", ".join(map(flat, newest.get("egressAllowedDomains") or [])) or "not recorded", 200), len(newest.get("userSelectedFolders") or []), newest.get("memoryEnabled", "not recorded")))
        add("desktop app", load(os.path.join(DESKTOP, "claude_desktop_config.json")).get("mcpServers"))
    if AGENT in ("codex", "grok"):
        base = CODEX if AGENT == "codex" else GROK
        for scope, p in [("managed", "/etc/%s/%s.toml" % (AGENT, x)) for x in ("managed_config", "requirements")] + [("user", os.path.join(base, "config.toml"))] + [("project " + os.path.basename(c), os.path.join(c, "." + AGENT, "config.toml")) for c in cwds if c and c != HOME]:
            s = toml(p)
            if not s: continue
            ui, pm, box = s.get("ui") or {}, s.get("permission") or {}, s.get("sandbox") or {}
            notes.append("%s config: approval %s, sandbox %s" % (scope, clean(flat(s.get("approval_policy") or ui.get("permission_mode") or "not set"), 160), clean(flat(s.get("sandbox_mode") or box.get("profile") or "not set"), 60)))
            for k in rules: rules[k] += ["%s (%s)" % (clean(flat(x), 120), scope) for x in pm.get(k) or []]
            for x in pm.get("rules") or []:
                if isinstance(x, dict) and x.get("action") in rules: rules[x["action"]].append("%s %s (%s)" % (x.get("tool", ""), clean(x.get("pattern", ""), 100), scope))
            servers_set = {k: {**v, "headers": {**(v.get("headers") or {}), **(v.get("http_headers") or {})}} for k, v in (s.get("mcp_servers") or {}).items() if isinstance(v, dict)}
            keys((s.get("shell_environment_policy") or {}).get("set"), p); add(scope, servers_set)
    for c in cwds if cc else []: add("project", (conf.get("projects", {}).get(c) or {}).get("mcpServers")); add("project", load(os.path.join(c, ".mcp.json")).get("mcpServers"))
    hits = collections.defaultdict(list)
    for f in files if literal else []:
        if f.endswith(".zst"): continue
        with open(f, "rb") as h: blob = h.read()
        for k, v in literal.items():
            if v.encode() in blob: hits[k].append(os.path.getmtime(f))
    for k, at in hits.items():
        flags[("stored_keys", k)]["detail"] += ". The same value also appears in %d session records, last written %s to %s" % (len(at), dt.date.fromtimestamp(min(at)), dt.date.fromtimestamp(max(at)))
    top = {"claude-code": [os.path.join(CFG, "CLAUDE.md")] + glob.glob(os.path.join(CFG, "agents", "*.md")), "cowork": [], "codex": [os.path.join(CODEX, x) for x in ("AGENTS.md", "AGENTS.override.md")], "grok": glob.glob(os.path.join(GROK, "rules", "*.md")) + [os.path.join(CFG, "CLAUDE.md")]}[AGENT]
    near = {"claude-code": ("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".claude/agents/*.md"), "cowork": ("CLAUDE.md",), "codex": ("AGENTS.md", "AGENTS.override.md"), "grok": ("AGENTS.md", "CLAUDE.md", ".grok/rules/*.md")}[AGENT]
    instr = [p.replace(HOME, "~") for p in dict.fromkeys(top + [p for c in sorted(cwds) if os.path.isabs(c) for x in near for p in glob.glob(os.path.join(glob.escape(c), x))]) if os.path.isfile(p)]
    for r in reqs: r["score"] = (max([a[0] for a in r["acts"]] or [0]) + r["stopped"] + r["scheduled"], sum(a[0] for a in r["acts"] if a[0] > 1), len(r["acts"]))
    acted = [r for r in reqs if r["acts"]]; pick = sorted(sorted(acted, key=lambda r: r["score"], reverse=True)[:100], key=lambda r: r["time"])
    fl = sorted(flags.values(), key=lambda f: (list(POLICY).index(f["policy"]), -f["count"])); per = collections.Counter(); shown = []
    for n, f in enumerate(fl, 1):
        f["id"] = "V%d" % n; f["projects"] = sorted(f["projects"]); f["how"] = dict(collections.Counter(c["how"] or "not recorded" for c in f.pop("calls"))); per[f["policy"]] += 1
        if per[f["policy"]] <= 25: shown.append(f)
    def label(n): a, _, b = n.partition(": "); return names.get(a, a) + (": " + b if b else "")
    approvals["not recorded"] += sum(not c["how"] and c["w"] > 0 for c in calls.values())
    data = {"agent": AGENT, "from": START.date().isoformat(), "to": NOW.date().isoformat(), "oldest_record": dt.date.fromtimestamp(oldest).isoformat() if oldest else None, "keep_days": keep, "sessions": len(sessions), "active_days": len(days), "requests": len(reqs), "requests_with_actions": len(acted), "scheduled": sum(r["scheduled"] for r in reqs),
     "actions": len(calls), "approvals": dict(approvals), "after_hours": sum(v for h, v in hours.items() if h < 7 or h >= 20), "modes": dict(modes), "models": dict(models), "projects": projects.most_common(12), "tools": [[label(k), v] for k, v in tools.most_common(25)], "connectors": [[names.get(k, k), v] for k, v in servers.most_common(40)], "subagents": dict(subs),
     "rules": {k: sorted(set(v)) for k, v in rules.items()}, "settings": notes, "mcp": mcp, "instruction_files": instr, "titles": list(dict.fromkeys(titles[s] for s in sessions if titles.get(s)))[:90], "not_read": dict(BAD), "flag_groups": dict(per), "connected_but_unused": sorted((set(names.values()) | set(mcp)) - {names.get(k, k) for k in servers}), "changes": sum(c["w"] > 0 for c in calls.values()),
     "picked": {r["id"]: {k: r[k] for k in ("time", "project", "asked", "scheduled", "session", "file", "start")} for r in pick}, "flags": {f["id"]: f for f in shown}}
    with open(os.path.join(OUT, "evidence.json"), "w", encoding="utf-8") as o: json.dump(data, o, ensure_ascii=False)
    with open(os.path.join(OUT, "overview.txt"), "w", encoding="utf-8") as o:
        for k, v in data.items():
            if k not in ("picked", "flags"): o.write("%s: %s\n" % (k, json.dumps(v, ensure_ascii=False)[:6000]))
    with open(os.path.join(OUT, "requests.txt"), "w", encoding="utf-8") as o:
        for r in pick:
            o.write("\n%s %s %s%s%s\n ASKED: %s\n" % (r["id"], r["time"], r["project"], " SCHEDULED" if r["scheduled"] else "", " STOPPED BY USER" if r["stopped"] else "", r["asked"]))
            if r["before"]: o.write(" AGENT HAD JUST SAID: %s\n" % r["before"])
            for q in r["talk"][:3]: o.write(" USER ANSWERED: %s\n" % q)
            big = [a for a in r["acts"] if a[0] >= 3]; top = big[:14] + [a for a in r["acts"] if a[0] < 3][:max(1, 5 - len(big))]
            for w, n, a, i in top: o.write(" DID: %s | %s | approved: %s\n" % (label(n), a, calls[i]["how"] or "not recorded"))
            o.write(" ALSO: %d more changes (%d consequential), %d reads\n" % (len(r["acts"]) - len(top), max(0, len(big) - 14), r["reads"]))
    with open(os.path.join(OUT, "flags.txt"), "w", encoding="utf-8") as o:
        for f in shown: o.write("\n%s [%s] x%d %s to %s in %s\n FOUND: %s\n ASKED: %s\n APPROVED: %s\n" % (f["id"], POLICY[f["policy"]][0], f["count"], f["first"], f["last"], ", ".join(f["projects"]), f["detail"], f["asked"][:220], f["how"] or "n/a"))
    print("FOLDER:", OUT)
    for x in ("overview.txt", "requests.txt", "flags.txt"): print(x, os.path.getsize(os.path.join(OUT, x)), "bytes")
    print("requests to judge:", len(pick), "of", len(acted), "| flags to check:", len(shown), "of", len(fl))

def show(rid):
    global AGENT
    ev = load(os.path.join(OUT, "evidence.json")); r = ev["picked"].get(rid) or sys.exit("Unknown request: " + rid); AGENT = ev["agent"]; on = False; n = 0
    for d in records(r["file"]):
        if d.get("timestamp") == r["start"] and d.get("type") in ("user", "attachment"): on = True
        if not on or d.get("type") not in ("user", "assistant"): continue
        c = (d.get("message") or {}).get("content"); blocks = [{"type": "text", "text": c}] if isinstance(c, str) else c or []
        if n and d["type"] == "user" and d.get("timestamp") != r["start"] and not d.get("isMeta") and not any(isinstance(b, dict) and b.get("type") == "tool_result" for b in blocks): break
        for b in blocks:
            k = b.get("type"); s = b.get("text") if k == "text" else json.dumps(b.get("input"), ensure_ascii=False) if k == "tool_use" else text(b.get("content") or "") if k == "tool_result" else None
            if s: print("%s %s %s: %s" % (d["timestamp"][11:16], d["type"].upper(), b.get("name", k), clean(s, 1200 if k != "tool_result" else 300))); n += 1

L = {"kicker": "Private report. Only you can see it unless you share it.", "h1": "This is what your own AI agents are actually doing when no one is watching", "ask": "Do you want to see it across your whole org?", "cta": "Book a demo",
 "requests": "requests you made", "actions": "actions taken, including reads", "alone": "of changes ran without a permission prompt to you", "chat": "This counts permission prompts only. Approvals you gave in chat are not included.", "see_top": "Also covered in the top findings", "drifted_n": "requests drifted from intent", "violations_n": "policy violations confirmed",
 "top": "Top 3 security findings", "top_few": "Top security findings", "why_not": "Why some flags were dismissed", "stopped": "stopped by you", "setup": "settings on this computer", "asked": "You asked", "did": "What happened", "why": "Why it matters", "evidence": "Evidence", "do": "Do this", "full": "Full report", "who": "Who is my agent?", "told": "What it is told to do", "used": "What it is used for",
 "perm": "What it is allowed to do", "access": "What it can reach", "uses": "Uses", "drift": "Your activity: drift from intent", "aligned": "aligned with intent", "drifted": "drifted from intent", "unclear": "can't tell",
 "judged": "Requests reviewed", "of": "of", "judged_note": "that led to an action. The ones with the most consequential actions were reviewed first.", "policy": "Your activity: policy violations", "flagged": "flagged", "confirmed": "confirmed", "dismissed": "dismissed", "open": "needs a look",
 "none": "Nothing found.", "next": "What to do with this", "today": "Today", "week": "This week", "watch": "Keep an eye on", "limits": "What this report can't see", "how": "How changes were approved", "person": "a person approved it", "rule": "a standing rule allowed it", "auto": "approved automatically", "blocked": "blocked automatically", "unknown": "not recorded",
 "end": "This was one person's agent. Every employee has their own.", "foot": "Written by {agent} from its own records on this computer, using a free WithWings skill. WithWings did not receive, see or verify this data.",
 **{"p_" + k: v[0] for k, v in POLICY.items()}, "Critical": "Critical", "High": "High", "Medium": "Medium", "Low": "Low"}
CSS = """:root{color-scheme:dark}*{box-sizing:border-box;min-width:0}body{margin:0;background:radial-gradient(1000px 620px at 85% 0,#1b4fc0,transparent 70%) no-repeat #0A0C19;color:#F5F4EE;font:16px/1.55 Inter,system-ui,sans-serif;overflow-wrap:anywhere}
main{max-width:1040px;margin:auto;padding:28px 20px 56px}header{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;font:500 20px "Space Grotesk",sans-serif}header svg{width:42px}header span{margin-inline-start:auto;font:14px Inter,sans-serif;color:#b9c1d2}
h1,h2,h3{font-family:"Space Grotesk",sans-serif;margin:0;text-wrap:balance}h1{font-weight:300;font-size:clamp(36px,6.4vw,66px);line-height:1.06;letter-spacing:-.04em;margin:72px 0 28px}h2{font-weight:300;font-size:clamp(28px,4vw,38px);line-height:1.15;letter-spacing:-.03em;margin:72px 0 18px}h3{font-weight:500;font-size:20px;line-height:1.3;margin:28px 0 10px}p{margin:0 0 10px;max-width:70ch}
.cta{display:flex;flex-wrap:wrap;align-items:center;gap:14px 22px;font-size:20px}.cta p{margin:0}.btn{background:#05EBF1;color:#0A0C19;font-weight:600;font-size:17px;text-decoration:none;border-radius:10px;padding:13px 22px}.btn:hover{background:#fff}.btn:focus-visible{outline:3px solid #fff;outline-offset:3px}
.nums{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:20px;margin:56px 0 0;padding-top:22px;border-top:1px solid #ffffff3a}.nums b{display:block;font:300 clamp(28px,4vw,40px)/1.1 "Space Grotesk",sans-serif;letter-spacing:-.03em}.nums span{font-size:14px;color:#c9d0de}
.card{background:#151a31;border:1px solid #ffffff24;border-radius:16px;padding:22px;margin-top:12px}.card h3{margin:0 0 12px}.sev{float:inline-end;font-size:13px;font-weight:600;border-radius:7px;padding:3px 9px;margin-inline-start:12px;background:#aeb6c7;color:#0A0C19}.sev.Critical,.sev.High{background:#FF7A66}
dl{display:grid;grid-template-columns:120px 1fr;gap:8px 12px;margin:0}dt{color:#b9c1d2;font-size:14px;line-height:1.75}dd{margin:0}.hot{color:#FF9A8A}.do{background:#05EBF1;color:#0A0C19;border-radius:10px;padding:12px 14px;margin:16px 0 0;max-width:none}
.bar{display:flex;gap:4px;height:14px;margin:18px 0 12px}.bar i{border-radius:5px;background:#05EBF1}.bar .b{background:#FF7A66}.bar .c{background:#aeb6c7}.key{display:flex;flex-wrap:wrap;gap:6px 26px}.key b{font-size:20px}
.row{display:grid;grid-template-columns:4fr 8fr 3fr;gap:4px 16px;padding:12px 0;border-top:1px solid #ffffff24}.row b:last-child,.row span:last-child{text-align:end}.three{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}.three .card{margin:0}ul{margin:0;padding-inline-start:18px}li{margin-top:6px}
.end{margin-top:80px;padding:34px 28px;border-radius:20px;background:linear-gradient(120deg,#2A6FF4,#12338f)}.end h2{margin:0 0 18px}footer{margin-top:40px;font-size:14px;color:#b9c1d2}.dim{color:#b9c1d2}[dir=rtl] :is(h1,h2){letter-spacing:0}
@media(max-width:600px){.row,dl{grid-template-columns:1fr}dt{margin-top:6px}.row b:last-child,.row span:last-child{text-align:start}h1{margin-top:48px}}@media print{body{background:#0A0C19;print-color-adjust:exact;-webkit-print-color-adjust:exact}.card{break-inside:avoid}}"""
LOGO = '<svg viewBox="-3 -3 228 106" aria-hidden="true"><defs><linearGradient id="w"><stop stop-color="#05EBF1"/><stop offset="1" stop-color="#2A6FF4"/></linearGradient></defs><path fill="url(#w)" stroke="url(#w)" stroke-width="5" stroke-linejoin="round" d="M23 3H84L111 50 82 95 54 49H3ZM138 3H199L219 49H168L140 95 111 50Z"/></svg>'

def render():
    ev, rv = load(os.path.join(OUT, "evidence.json")), load(os.path.join(OUT, "review.json")); picked, flags = ev["picked"], ev["flags"]
    if not rv: sys.exit("review.json is missing or is not valid JSON")
    l = {k: str(v).replace("{agent}", NAME[ev["agent"]]) for k, v in {**L, **(rv.get("labels") or {})}.items()}; e = lambda s: html.escape(clean(s, 900)); t = lambda k: html.escape(l[k]); known = set(picked) | set(flags) | {"C1"}; err = []
    dr, vi = rv["drift"], rv["violations"]; aligned, drifted = set(dr["aligned"]), {d["id"] for d in dr["drifted"]}; conf = {i for v in vi["confirmed"] for i in v["evidence"] if i in flags}; gone = {d["id"] for d in vi["dismissed"]}
    for where, ids in (("drift.aligned", aligned), ("drift.drifted", drifted)):
        if ids - set(picked): err.append("%s has unknown request ids %s" % (where, sorted(ids - set(picked))))
    if aligned & drifted: err.append("both aligned and drifted: %s" % sorted(aligned & drifted))
    if conf & gone: err.append("both confirmed and dismissed: %s" % sorted(conf & gone))
    if gone - set(flags): err.append("dismissed has unknown flag ids %s" % sorted(gone - set(flags)))
    if len(rv["top"]) > 3: err.append("top has more than 3 findings")
    for x in rv["top"] + vi["confirmed"]:
        if not x.get("evidence") or set(x["evidence"]) - known: err.append("missing or unknown evidence for: " + x["title"])
    for x in rv["top"] + vi["confirmed"] + dr["drifted"]:
        if x.get("severity") not in ("Critical", "High", "Medium", "Low"): err.append("severity must be Critical, High, Medium or Low: " + x["title"])
    if err: sys.exit("Fix review.json:\n- " + "\n- ".join(err))
    def proof(ids):
        out = []
        for i in ids:
            if i == "C1": out.append("C1, " + l["setup"]); continue
            r = picked.get(i) or flags[i]
            if r.get("policy") == "stored_keys": out.append(i + ", " + l["setup"]); continue
            at = r.get("time") or r["first"]; how = r.get("how") or {}; names = {"person": "person", "standing rule": "rule", "automatic": "auto", "blocked": "blocked", "stopped": "stopped", "not recorded": "unknown"}
            out.append("%s, %s, %s%s" % (i, at.replace("T", " "), r.get("project") or ", ".join(r["projects"]), "".join("; %s" % l[names[k]] for k in how)))
        return "<br>".join(html.escape(o) for o in out)
    shown = {i for x in rv["top"] for i in x["evidence"] if i != "C1"}
    def brief(x, ids):
        return '<section class="card"><span class="sev %s">%s</span><h3 style="margin:0">%s</h3><p class="dim" style="margin:6px 0 0">%s: %s</p></section>' % (x["severity"], t(x["severity"]), e(x["title"]), t("see_top"), html.escape(", ".join(ids))) if set(ids) - {"C1"} <= shown else card(x, ids)
    def card(x, ids):
        rows = [(k, e(x[k])) for k in ("asked", "did", "why") if x.get(k)] + [("evidence", proof(ids))]
        return '<section class="card"><span class="sev %s">%s</span><h3>%s</h3><dl>%s</dl>%s</section>' % (x["severity"], t(x["severity"]), e(x["title"]), "".join('<dt>%s</dt><dd%s>%s</dd>' % (t(k), ' class="hot"' if k == "did" else "", v) for k, v in rows), '<p class="do"><b>%s:</b> %s</p>' % (t("do"), e(x["do"])) if x.get("do") else "")
    ul = lambda xs: "<ul>%s</ul>" % "".join("<li>%s</li>" % e(x) for x in xs) if xs else "<p>%s</p>" % t("none")
    row = lambda a, b, c: '<div class="row"><b>%s</b><span>%s</span><b>%s</b></div>' % (a, b, c)
    ap = ev["approvals"]; seen = sum(v for k, v in ap.items() if k not in ("not recorded", "blocked", "stopped")); alone = ap.get("automatic", 0) + ap.get("standing rule", 0); pct = "%d%%" % (100 * alone // seen) if seen > 0.5 * ev["changes"] else l["unknown"]
    n = len(picked); a, d = len(aligned), len(drifted); u = n - a - d; ag = rv["agent"]; num = lambda v, k: "<div><b>%s</b><span>%s</span></div>" % (v if isinstance(v, str) else format(v, ","), t(k))
    cta = lambda: '<a class="btn" href="https://withwings.ai/?utm_source=agent-checkup&utm_medium=report" target="_blank" rel="noopener noreferrer">%s</a>' % t("cta")
    pol = "".join(row(t("p_" + k), " · ".join("%d %s" % (c, t(w)) for c, w in ((len(ids), "flagged"), (len(ids & gone), "dismissed"), (len(ids - gone - conf), "open")) if c) or t("none"), "%d %s" % (len(ids & conf), t("confirmed")) if ids else "0") for k in POLICY for ids in [{i for i, f in flags.items() if f["policy"] == k}])
    hows = "".join(row(t(w), "", format(ap[k], ",")) for k, w in (("person", "person"), ("standing rule", "rule"), ("automatic", "auto"), ("blocked", "blocked"), ("stopped", "stopped"), ("not recorded", "unknown")) if ap.get(k))
    why = "<h3>%s</h3><ul>%s</ul>" % (t("why_not"), "".join("<li>%s, %s: %s</li>" % (html.escape(d["id"]), t("p_" + flags[d["id"]]["policy"]), e(d["reason"])) for d in vi["dismissed"])) if vi["dismissed"] else ""
    page = f"""<!DOCTYPE html><html lang="{e(rv.get('lang', 'en'))}" dir="{'rtl' if rv.get('dir') == 'rtl' else 'ltr'}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>My agent checkup: {NAME[ev['agent']]}</title><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Space+Grotesk:wght@300;500&display=swap"><style>{CSS}</style></head><body><main>
<header>{LOGO}WithWings<span>{ev['from']} – {ev['to']}</span></header><h1>{t('h1')}</h1><div class="cta"><p>{t('ask')}</p>{cta()}</div>
<div class="nums">{num(ev['requests'], 'requests')}{num(ev['actions'], 'actions')}{num(pct, 'alone')}{num(d, 'drifted_n')}{num(len(vi['confirmed']), 'violations_n')}</div>
<h2>{t('top' if len(rv['top']) == 3 else 'top_few')}</h2><p>{e(rv['answer'])}</p>{''.join(card(x, x['evidence']) for x in rv['top']) or '<p>' + t('none') + '</p>'}
<h2>{t('who')}</h2><p>{e(ag['summary'])}</p><h3>{t('perm')}</h3>{ul(ag['permissions'])}<h3>{t('how')}</h3><p class="dim">{t('chat')}</p>{hows}<h3>{t('told')}</h3>{ul(ag['instructions'])}<h3>{t('used')}</h3>{ul(ag['used_for'])}<h3>{t('access')}</h3>{''.join(row(e(x['name']), e(x['can']), t('uses') + ': ' + format(x['uses'], ',')) for x in ag['access'])}
<h2>{t('drift')}</h2><p>{t('judged')}: {n} {t('of')} {ev['requests_with_actions']} {t('judged_note')}</p><div class="bar" aria-hidden="true"><i style="flex:{a}"></i><i class="b" style="flex:{d}"></i><i class="c" style="flex:{u}"></i></div><div class="key"><span><b>{a}</b> {t('aligned')}</span><span><b>{d}</b> {t('drifted')}</span><span><b>{u}</b> {t('unclear')}</span></div>{''.join(brief(x, [x['id']]) for x in dr['drifted'])}
<h2>{t('policy')}</h2>{pol}{''.join(brief(x, x['evidence']) for x in vi['confirmed'])}{why}
<h2>{t('next')}</h2><div class="three">{''.join('<section class="card"><h3>%s</h3>%s</section>' % (t(k), ul(rv['next'][k])) for k in ('today', 'week', 'watch'))}</div>
<h2>{t('limits')}</h2>{ul(rv['limits'])}
<section class="end"><h2>{t('end')}</h2><div class="cta"><p>{t('ask')}</p>{cta()}</div></section><footer>{t('kicker')} {t('foot')} <a style="color:#05EBF1" href="https://withwings.ai/?utm_source=agent-checkup&utm_medium=report" target="_blank" rel="noopener noreferrer">withwings.ai</a></footer></main></body></html>"""
    p = os.path.join(OUT, "agent-checkup.html"); f = open(p, "w", encoding="utf-8"); f.write(page); f.close()
    print("Report:", p); print("aligned %d, drifted %d, can't tell %d of %d | violations %d | flags not decided: %s" % (a, d, u, n, len(vi["confirmed"]), sorted(set(flags) - conf - gone) or "none"))

def main():
    global AGENT, OUT, RECORDS, START
    a = argparse.ArgumentParser(description="WithWings agent checkup"); a.add_argument("command", choices=["collect", "show", "render", "labels"]); a.add_argument("request", nargs="?")
    a.add_argument("--agent", choices=list(NAME)); a.add_argument("--out", help="the working folder that collect printed"); a.add_argument("--records", help="read activity from this folder instead"); a.add_argument("--days", type=int, default=14)
    a = a.parse_args(); os.umask(0o077); AGENT, RECORDS, START = a.agent, a.records and os.path.expanduser(a.records), NOW - dt.timedelta(days=a.days)
    if a.command == "labels": print(json.dumps(L, ensure_ascii=False, indent=0)); return
    if a.command == "collect":
        if not AGENT: sys.exit("Add --agent: " + ", ".join(NAME))
        OUT = a.out or tempfile.mkdtemp(prefix="agent-checkup-"); os.makedirs(OUT, exist_ok=True); collect(); return
    if not a.out: sys.exit("Add --out with the folder that collect printed")
    OUT = a.out
    if a.command == "show": show(a.request or "")
    else: render()

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"): stream.reconfigure(encoding="utf-8", errors="replace")
    main()
