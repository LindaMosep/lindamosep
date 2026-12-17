#!/usr/bin/env python3
"""Lines of code written by AI agents other than Claude Code, from their local logs (numbers only).

Sources: Codex sessions (apply_patch), OpenCode (sqlite: write/edit parts), Gemini CLI chats
(write_file/replace) and Antigravity CLI transcripts (write_file/edit_file). Claude Code is counted by
ai_usage.py. A file tool call counts the lines it writes: whole content for a write, the replacement
text for an edit, '+' lines for a patch. Only counts are written; no paths, names or code.

Usage: agent_lines.py --out data/agent_lines.json [--home DIR ...]
"""
import argparse, collections, datetime as dt, glob, hashlib, json, os, re, sqlite3, sys

WRITE_NAMES = {"write", "write_file", "edit", "edit_file", "replace", "multiedit", "multi_edit", "patch",
               "apply_patch", "create_file", "str_replace", "str_replace_editor", "replace_file_content",
               "write_to_file", "multi_replace_file_content"}
SHELL_NAMES = {"exec", "shell", "local_shell", "container.exec", "bash", "run_command", "run_shell_command"}
CONTENT_KEYS = {"content", "newString", "new_string", "newContent", "new_content", "CodeContent",
                "ReplacementContent", "replacement", "Content", "Replacement", "new_str", "file_text",
                "code_content", "replacement_content"}
PATCH_RE = re.compile(r"\*\*\* Begin Patch(.*?)\*\*\* End Patch", re.S)


def nlines(s):
    return s.count("\n") + 1 if isinstance(s, str) and s else 0


def patch_lines(s):
    n = 0
    for body in PATCH_RE.findall(s):
        if "\n" not in body.strip("\n") and "\\n" in body:   # patch embedded in a string literal
            body = body.replace("\\n", "\n")
        n += sum(1 for l in body.split("\n") if l.startswith("+") and not l.startswith("+++"))
    return n


def content_lines(args):
    """Lines written by one tool call's arguments (dict, list or JSON string)."""
    if isinstance(args, str):
        if "*** Begin Patch" in args:
            return patch_lines(args)
        try:
            args = json.loads(args)
        except Exception:
            return 0
    n = 0
    if isinstance(args, dict):
        for k, v in args.items():
            if k in CONTENT_KEYS and isinstance(v, str):
                n += nlines(v)
            elif isinstance(v, (dict, list)):
                n += content_lines(v)
            elif isinstance(v, str) and "*** Begin Patch" in v:
                n += patch_lines(v)
    elif isinstance(args, list):
        n += sum(content_lines(x) for x in args)
    return n


def tool_calls(o):
    """Yield (call_id, lines) for every file-writing tool call found anywhere in a JSON object."""
    if isinstance(o, dict):
        name = o.get("name") or o.get("tool") or o.get("tool_name") or ""
        if isinstance(name, str):
            low = name.lower()
            args = None
            for k in ("input", "arguments", "args", "parameters", "params"):
                if k in o:
                    args = o[k]; break
            if args is None and isinstance(o.get("state"), dict):
                args = o["state"].get("input")
            if args is not None and (low in WRITE_NAMES or (low in SHELL_NAMES and isinstance(args, str)
                                                            and "*** Begin Patch" in args)):
                n = content_lines(args)
                if n:
                    cid = o.get("call_id") or o.get("id") or o.get("callID") or \
                        hashlib.sha1(json.dumps(args, sort_keys=True, default=str).encode()).hexdigest()
                    yield str(cid), n
                    return
        for v in o.values():
            if isinstance(v, (dict, list)):
                yield from tool_calls(v)
    elif isinstance(o, list):
        for v in o:
            yield from tool_calls(v)


def ts_of(d, fallback):
    for k in ("timestamp", "created_at", "createdAt", "time"):
        v = d.get(k) if isinstance(d, dict) else None
        if isinstance(v, str):
            try:
                return dt.datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()
            except Exception:
                pass
        if isinstance(v, (int, float)) and v > 1e9:
            return v / 1000 if v > 1e12 else v
    return fallback


def add_call(src, cid, t, n, out, seen):
    """seen maps (src, call id) -> (time, lines); a call logged twice keeps its largest count."""
    k = (src, cid)
    if k in seen:
        t0, n0 = seen[k]
        if n <= n0:
            return
        out[src][t0] -= n0
        t = t0
    seen[k] = (t, n)
    out[src][t] = out[src].get(t, 0) + n


def scan_json(paths, src, out, seen):
    """Whole-file JSON sessions (one document per file)."""
    for p in paths:
        try:
            with open(p, errors="replace") as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            continue
        mtime = os.path.getmtime(p)
        msgs = d.get("messages") if isinstance(d, dict) else d
        for m in (msgs if isinstance(msgs, list) else [d]):
            t = ts_of(m, mtime)
            for cid, n in tool_calls(m):
                add_call(src, cid, t, n, out, seen)


def scan_jsonl(paths, src, out, seen, needle):
    for p in paths:
        try:
            mtime = os.path.getmtime(p)
            with open(p, errors="replace") as fh:
                for line in fh:
                    if not any(x in line for x in needle):
                        continue
                    try:
                        d = json.loads(line)
                    except Exception:
                        continue
                    t = ts_of(d, mtime)
                    for cid, n in tool_calls(d):
                        add_call(src, cid, t, n, out, seen)
        except OSError:
            continue


def opencode(db, out, seen):
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        for pid, tc, data in c.execute("select id, time_created, data from part where data like '%\"tool\"%'"):
            try:
                d = json.loads(data)
            except Exception:
                continue
            if d.get("type") != "tool" or str(d.get("tool", "")).lower() not in WRITE_NAMES:
                continue
            n = content_lines((d.get("state") or {}).get("input") or {})
            if n:
                t = (tc or 0) / 1000 if (tc or 0) > 1e12 else (tc or 0)
                add_call("OpenCode", pid, t, n, out, seen)
    except Exception as e:
        print(f"opencode skipped: {type(e).__name__}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--home", action="append", default=[])
    ap.add_argument("--tz", type=int, default=int(os.environ.get("AI_TZ_OFFSET", "7")))
    a = ap.parse_args()
    homes = a.home or [os.path.expanduser("~")]
    out, seen = collections.defaultdict(dict), {}
    for h in homes:
        scan_jsonl(glob.glob(glob.escape(h) + "/.codex/sessions/**/*.jsonl", recursive=True), "Codex", out, seen,
                   ("Begin Patch",))
        scan_jsonl(glob.glob(glob.escape(h) + "/.gemini/tmp/*/chats/*.jsonl"), "Gemini", out, seen,
                   ('"write_file"', '"replace"'))
        scan_json(glob.glob(glob.escape(h) + "/.gemini/tmp/*/chats/*.json"), "Gemini", out, seen)
        scan_jsonl(glob.glob(glob.escape(h) + "/.gemini/antigravity-cli/brain/*/.system_generated/logs/transcript_full.jsonl"),
                   "Antigravity", out, seen, ('"write_file"', '"edit_file"', "write_to_file", "replace_file_content"))
        db = h + "/.local/share/opencode/opencode.db"
        if os.path.exists(db):
            opencode(db, out, seen)
    tz = dt.timezone(dt.timedelta(hours=a.tz))
    today = dt.datetime.now(tz).date()
    days30 = [(today - dt.timedelta(days=i)).isoformat() for i in range(30, 0, -1)]
    daily = collections.defaultdict(lambda: collections.Counter())
    for src, m in out.items():
        for t, n in m.items():
            daily[dt.datetime.fromtimestamp(t, tz).date().isoformat()][src] += n
    by_source = collections.Counter()
    for d in daily.values():
        by_source.update(d)
    res = {"generated": today.isoformat(), "total": sum(by_source.values()), "by_source": dict(by_source),
           "last30": sum(sum(daily[d].values()) for d in days30),
           "daily": {d: sum(daily[d].values()) for d in days30}}
    tmp = a.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump(res, f, indent=1)
    os.replace(tmp, a.out)
    print(f"agent lines: {res['total']} {dict(by_source)} -> {a.out}")


if __name__ == "__main__":
    main()
