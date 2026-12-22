#!/usr/bin/env python3
"""Collect how the owner works with AI from local Claude Code session logs (numbers only).

Reads every *.jsonl under the given Claude projects roots and writes a public JSON summary.
Privacy: nothing but counts leaves this script. No message text, project or repo names, paths,
e-mail addresses or session ids are written to the output; dates and hours are the only labels.

Usage:
  ai_usage.py --out data/ai.json [--tz 7] ROOT [ROOT ...]
  --series FILE   also write counts by day and by hour (UTC) for the zoomable chart
  --base FILE     also write the local starting point for live_counts.py (never leaves the machine)
  --tokens FILE   tokens.json of every tool, so the base starts from the full total
  ROOT: a Claude projects folder, e.g. ~/.claude/projects (unreachable roots keep their cached data)

A per-file cache (~/.cache/ai-usage/cache.json.gz) keyed on size and mtime keeps daily runs fast.
"""
import argparse, datetime as dt, gzip, json, os, sys, time
from collections import Counter, defaultdict

CACHE_VERSION = 3
CACHE = os.path.join(os.path.expanduser("~"), ".cache", "ai-usage", "cache.json.gz")
AUTO_ORIGINS = {"peer", "scheduled", "host_synthetic", "task_notification", "system", "sdk", "hook"}
AUTO_PREFIX = ("this session is being continued", "[request interrupted", "caveat:", "another claude session",
               "background (from the session", "<", "[system", "base directory for this skill")
COMMAND_OK = ("<command-name>", "<command-message>")
AUTO_EXACT = {"keep working", "keep going", "continue", "devam", "devam et"}


def _ts(s):
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def _origin(d):
    o = d.get("turnOrigin")
    if isinstance(o, dict):
        o = o.get("kind") or o.get("type")
    return o


def human_text(d):
    """Return the typed text if this row is a message the owner wrote by hand, else None."""
    if d.get("isMeta") or d.get("isSidechain"):
        return None
    if d.get("promptSource") == "system" or _origin(d) in AUTO_ORIGINS:
        return None
    m = (d.get("message") or {}).get("content")
    if isinstance(m, list):
        if any(isinstance(x, dict) and x.get("type") == "tool_result" for x in m):
            return None
        parts = [x.get("text", "").strip() for x in m if isinstance(x, dict) and x.get("type") == "text"]
        # drop injected blocks (system reminders, notices) but keep the typed text next to them
        parts = [t for t in parts if t and (t.lower().startswith(COMMAND_OK) or not t.lower().startswith(AUTO_PREFIX))]
        txt = " ".join(parts)
    elif isinstance(m, str):
        txt = m
    else:
        return None
    t = txt.strip()
    if not t:
        return None
    low = t.lower()
    if low.startswith(COMMAND_OK):
        return t
    if low.startswith(AUTO_PREFIX):
        return None
    if low in AUTO_EXACT and d.get("promptSource") != "typed":
        return None
    return t


def _nlines(x):
    return x.count("\n") + 1 if isinstance(x, str) and x else 0


def written_lines(b):
    """Lines of code an edit tool call writes (Write: whole file, Edit: replacement text)."""
    name, i = b.get("name") or "", b.get("input") or {}
    if not isinstance(i, dict):
        return 0
    if name == "Write":
        return _nlines(i.get("content"))
    if name == "Edit":
        return _nlines(i.get("new_string"))
    if name == "MultiEdit":
        return sum(_nlines(e.get("new_string")) for e in i.get("edits") or [] if isinstance(e, dict))
    if name == "NotebookEdit":
        return _nlines(i.get("new_source"))
    return 0


def model_family(m):
    m = (m or "").lower()
    for k in ("fable", "opus", "sonnet", "haiku"):
        if k in m:
            return k
    return "other"


def scan_file(path, limit=None):
    """Per-file records, up to byte `limit` (a log may grow while it is read; live_counts.py goes on from there).
    users: [uuid, ts, chars]; asst: [key, ts, family, in, out, cr, cw, tools]."""
    users, asst, tools, wl = [], {}, defaultdict(set), defaultdict(dict)
    norm = os.path.normpath(path).replace("\\", "/")
    sub = "/subagents/" in norm or os.path.basename(path).startswith("agent-")
    pos = 0
    with open(path, "rb") as fh:
        for line in fh:
            pos += len(line)
            if limit is not None and pos > limit:
                break
            if b'"user"' not in line and b'"assistant"' not in line:
                continue
            try:
                d = json.loads(line.decode("utf-8", "ignore"))
            except Exception:
                continue
            kind = d.get("type") if isinstance(d, dict) else None
            if kind not in ("user", "assistant"):
                continue
            ts = _ts(d.get("timestamp", ""))
            if ts is None:
                continue
            if kind == "user":
                if sub:
                    continue          # prompts inside subagent logs are written by the parent agent
                t = human_text(d)
                if t is not None:
                    users.append([d.get("uuid") or f"{path}:{ts}", ts, len(t)])
                continue
            msg = d.get("message") or {}
            mid = msg.get("id") or d.get("uuid")
            if not mid or msg.get("model") == "<synthetic>":
                continue
            for b in msg.get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    tools[mid].add(b.get("id"))
                    n = written_lines(b)
                    if n:
                        wl[mid][b.get("id")] = n
            u = msg.get("usage") or {}
            rec = asst.get(mid)
            row = [mid, ts, model_family(msg.get("model")), u.get("input_tokens", 0) or 0,
                   u.get("output_tokens", 0) or 0, u.get("cache_read_input_tokens", 0) or 0,
                   u.get("cache_creation_input_tokens", 0) or 0, 0, 0]
            if rec is None or row[4] >= rec[4]:   # streamed rows repeat; keep the most complete usage
                asst[mid] = row
    for mid, r in asst.items():
        r[7] = len(tools.get(mid, ()))
        r[8] = sum(wl.get(mid, {}).values())
    # the answer that may still be growing: live_counts.py must know which of its tool calls are counted already
    end = max(asst.values(), key=lambda r: r[1])[0] if asst else None
    return {"users": users, "asst": list(asst.values()), "sub": sub, "end": [end, sorted(x for x in tools.get(end, ()) if x)] if end else None}


def load_cache():
    try:
        with gzip.open(CACHE, "rt", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_cache(c):
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    tmp = CACHE + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(c, f, separators=(",", ":"))
    os.replace(tmp, CACHE)


def scan_roots(roots, verbose=False):
    cache = load_cache()
    if cache.get("v") != CACHE_VERSION:
        cache = {"v": CACHE_VERSION}
    files = cache.setdefault("files", {})
    real_seen = set()
    for root in roots:
        key = os.path.normpath(os.path.expanduser(root))
        real = os.path.realpath(key)
        if real in real_seen:              # the same folder reached through a second account or link
            for fk in [k for k in files if k.startswith(key + "|")]:
                del files[fk]
            continue
        real_seen.add(real)
        errors = []
        try:
            walk = list(os.walk(key, onerror=errors.append))
        except OSError as e:
            errors.append(e)
            walk = []
        if errors or not walk:
            print(f"root unreadable ({len(errors)} errors), keeping its cache: {key}", file=sys.stderr)
            continue
        seen = set()
        failed = False
        n = 0
        for d, _, names in walk:
            for nm in names:
                if not nm.endswith(".jsonl"):
                    continue
                p = os.path.join(d, nm)
                fk = key + "|" + os.path.relpath(p, key)
                seen.add(fk)
                try:
                    st = os.stat(p)
                except OSError:
                    failed = True
                    continue
                sig = [st.st_size, int(st.st_mtime)]
                ent = files.get(fk)
                if ent and ent.get("sig") == sig:
                    continue
                try:
                    data = scan_file(p, sig[0])
                except OSError:
                    failed = True
                    continue
                files[fk] = {"sig": sig, **data}
                n += 1
        if seen and not failed:
            for fk in [k for k in files if k.startswith(key + "|") and k not in seen]:
                del files[fk]   # file removed from disk
        if verbose:
            print(f"{key}: rescanned {n} files", file=sys.stderr)
    save_cache(cache)
    return files


def summarize(files, tz_hours):
    tz = dt.timezone(dt.timedelta(hours=tz_hours))
    day = lambda ts: dt.datetime.fromtimestamp(ts, tz).strftime("%Y-%m-%d")
    seen_u, seen_a = set(), set()
    msgs, chars = Counter(), Counter()
    hours, hours30 = [0] * 24, [0] * 24
    tok = defaultdict(lambda: [0, 0, 0, 0])      # day -> in, out, cr, cw
    tool_day, lines_day = Counter(), Counter()
    fam_out, fam_out30 = Counter(), Counter()
    sessions_day, subs_day = defaultdict(set), defaultdict(set)
    buckets = defaultdict(set)                     # 10-minute bucket -> main sessions with AI activity
    today = dt.datetime.now(tz).date()
    lo, hi = (today - dt.timedelta(days=30)).isoformat(), (today - dt.timedelta(days=1)).isoformat()
    in30 = lambda dk: lo <= dk <= hi              # the same 30 full local days as "last30"
    for fk, ent in sorted(files.items()):
        sid = os.path.basename(fk.replace("\\", "/"))   # session / subagent file names are unique ids
        for uid, ts, n in ent["users"]:
            if uid in seen_u:
                continue
            seen_u.add(uid)
            dk = day(ts)
            msgs[dk] += 1
            chars[dk] += n
            h = dt.datetime.fromtimestamp(ts, tz).hour
            hours[h] += 1
            if in30(dk):
                hours30[h] += 1
        for mid, ts, fam, a, b, c, w, nt, nl in ent["asst"]:
            if mid in seen_a:
                continue
            seen_a.add(mid)
            dk = day(ts)
            t = tok[dk]
            t[0] += a; t[1] += b; t[2] += c; t[3] += w
            tool_day[dk] += nt
            lines_day[dk] += nl
            fam_out[fam] += b
            if in30(dk):
                fam_out30[fam] += b
                if not ent["sub"]:
                    buckets[int(ts // 600)].add(sid)
            (subs_day if ent["sub"] else sessions_day)[dk].add(sid)
    return msgs, chars, hours, hours30, tok, (tool_day, lines_day), fam_out, fam_out30, sessions_day, subs_day, buckets, today


def streaks(days_set, today):
    if not days_set:
        return 0, 0
    ds = sorted(dt.date.fromisoformat(d) for d in days_set)
    best = run = 1
    for a, b in zip(ds, ds[1:]):
        run = run + 1 if (b - a).days == 1 else 1
        best = max(best, run)
    cur, d = 0, today
    if d.isoformat() not in days_set:
        d -= dt.timedelta(days=1)          # today may not have started yet
    while d.isoformat() in days_set:
        cur += 1
        d -= dt.timedelta(days=1)
    return best, cur


def build(files, tz_hours):
    (msgs, chars, hours, hours30, tok, (tool_day, lines_day), fam_out, fam_out30,
     sessions_day, subs_day, buckets, today) = summarize(files, tz_hours)
    yday = (today - dt.timedelta(days=1)).isoformat()
    month = today.strftime("%Y-%m")
    last30 = [(today - dt.timedelta(days=i)).isoformat() for i in range(30, 0, -1)]   # 30 full days

    def agg(keys):
        keys = list(keys)
        t = [sum(tok[k][i] for k in keys if k in tok) for i in range(4)]
        return {"msgs": sum(msgs[k] for k in keys), "chars": sum(chars[k] for k in keys),
                "in": t[0], "out": t[1], "cr": t[2], "cw": t[3], "tools": sum(tool_day[k] for k in keys),
                "ai_lines": sum(lines_day[k] for k in keys)}

    alldays = sorted(set(msgs) | set(tok))
    tot = agg(alldays)

    def ratios(a):
        m, typed_tok = a["msgs"], a["chars"] / 4.0
        ctx = a["in"] + a["cr"] + a["cw"]
        return {"out_per_msg": round(a["out"] / m) if m else 0,
                "out_per_typed_token": round(a["out"] / typed_tok, 1) if typed_tok else 0,
                "cache_hit": round(a["cr"] / ctx, 4) if ctx else 0, "tools_per_msg": round(a["tools"] / m, 1) if m else 0,
                "chars_per_msg": round(a["chars"] / m) if m else 0}

    def mix(c):
        s = sum(c.values()) or 1
        out = {k: round(c.get(k, 0) / s, 4) for k in ("fable", "opus", "sonnet", "haiku", "other")}
        out["cheap"] = round(out["sonnet"] + out["haiku"], 4)
        return out

    best, cur = streaks({d for d, n in msgs.items() if n > 0}, today)
    l30 = agg(last30)
    sess30 = [len(sessions_day.get(d, ())) for d in last30]
    return {
        "generated": today.isoformat(), "tz": f"UTC{tz_hours:+d}", "source": "Claude Code",
        "first_day": alldays[0] if alldays else None,
        "yesterday": {"date": yday, **agg([yday])},
        "month": {"month": month, **agg(d for d in alldays if d.startswith(month))},
        "last30": {**l30, **ratios(l30)},
        "total": {**tot, **ratios(tot), "sessions": len(set().union(*sessions_day.values())) if sessions_day else 0},
        "hours": hours, "hours30": hours30,
        "models": mix(fam_out), "models30": mix(fam_out30),
        "parallel": {"avg_sessions_per_day30": round(sum(sess30) / 30, 1), "max_sessions_day30": max(sess30 or [0]),
                     "peak_concurrent30": max((len(v) for v in buckets.values()), default=0),
                     "subagents30": len(set().union(*(subs_day.get(d, set()) for d in last30))),
                     "subagents_total": len(set().union(*subs_day.values())) if subs_day else 0},
        "streak": {"best": best, "current": cur, "active_days": sum(1 for n in msgs.values() if n)},
        "daily": {d: [msgs[d], chars[d], tok[d][1], tool_day[d], lines_day[d]] for d in last30},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("roots", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--tz", type=int, default=int(os.environ.get("AI_TZ_OFFSET", "7")))
    ap.add_argument("--series")
    ap.add_argument("--base")
    ap.add_argument("--tokens")
    ap.add_argument("-v", action="store_true")
    a = ap.parse_args()
    started = time.time()
    files = scan_roots(a.roots, a.v)
    res = build(files, a.tz)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    os.replace(tmp, a.out)
    if a.series or a.base:
        import live_counts
        if a.series:
            live_counts.write(a.series, live_counts.series(files))
        if a.base:
            every = json.load(open(a.tokens, encoding="utf-8")) if a.tokens else None
            live_counts.write(a.base, live_counts.base(files, started, every))
    print(f"ai usage: {res['total']['msgs']} messages, {res['total']['out']} output tokens -> {a.out}")


if __name__ == "__main__":
    main()
