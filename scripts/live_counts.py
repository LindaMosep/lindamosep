#!/usr/bin/env python3
"""Minute counts between two full scans, numbers only.

ai_usage.py reads every log every few minutes and leaves a base file (totals, plus the size of each recently used
log). This script reads only what was appended since then and writes base + new rows:

  live_counts.py --base base.json --out live.json

Nothing is estimated: a number moves only when a new row is in a log. The base file stays on the machine; the
output holds counts and times, never a name, a path or a word of text."""
import argparse, json, os, sys, time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_usage as au

RECENT = 6 * 3600      # logs untouched for longer wait for the next full scan
SLACK = 600            # rows older than base - SLACK are history copied into a resumed session, already counted
TAIL = 4 << 20         # how far back to look for the start of the row that was being written
FIELDS = ("tokens", "msgs", "tools", "sessions")


def _hour(ts):
    return int(ts // 3600) * 3600


def rows(files):
    """Every message once: ("u", id, ts) typed, ("a", id, ts, tokens, tools, session or None) answered."""
    seen_u, seen_a = set(), set()
    for fk, ent in sorted(files.items()):
        sid = os.path.basename(fk.replace("\\", "/"))
        for uid, ts, _ in ent["users"]:
            if uid not in seen_u:
                seen_u.add(uid)
                yield "u", uid, ts, 0, 0, None
        for r in ent["asst"]:
            if r[0] not in seen_a:
                seen_a.add(r[0])
                yield "a", r[0], r[1], r[3] + r[4] + r[5] + r[6], r[7], None if ent["sub"] else sid


def series(files, now=None, hours=24 * 31):
    """Claude Code by UTC day (all time) and by UTC hour (last 31 days): tokens, messages, tool calls, sessions."""
    now = now or time.time()
    h0 = _hour(now) - (hours - 1) * 3600
    day, hour, sd, sh = {}, {}, {}, {}
    for kind, _, ts, tok, tools, sid in rows(files):
        d, h = time.strftime("%Y-%m-%d", time.gmtime(ts)), _hour(ts)
        for box, ses, k in ((day, sd, d), (hour, sh, h)):
            v = box.setdefault(k, [0, 0, 0, 0])
            v[0] += tok; v[1] += kind == "u"; v[2] += tools
            if sid:
                ses.setdefault(k, set()).add(sid)
    for box, ses in ((day, sd), (hour, sh)):
        for k, s in ses.items():
            box[k][3] = len(s)
    return {"tz": "UTC", "source": "Claude Code", "fields": list(FIELDS), "at": int(now), "days": dict(sorted(day.items())),
            "h0": h0, "hours": [hour.get(h0 + i * 3600, [0, 0, 0, 0]) for i in range(hours)]}


def base(files, started, all_tokens=None):
    """What the minute run needs. all_tokens: tokens.json of every tool, measured in the same full run."""
    tot, sids, hours, hsid = Counter(), set(), {}, {}
    today = time.strftime("%Y-%m-%d", time.gmtime(started))
    tday, tsid, keys, users, claude = Counter(), set(), {}, [], 0
    for kind, i, ts, tok, tools, sid in rows(files):
        is_today, h = time.strftime("%Y-%m-%d", time.gmtime(ts)) == today, _hour(ts)
        for c in (tot, tday) if is_today else (tot,):
            c["msgs"] += kind == "u"; c["tools"] += tools; c["tokens"] += tok
        if sid:
            sids.add(sid)
            if is_today:
                tsid.add(sid)
        if ts > started - 7200:
            v = hours.setdefault(str(h), [0, 0, 0])
            v[0] += tok; v[1] += kind == "u"; v[2] += tools
            if sid:
                hsid.setdefault(str(h), set()).add(sid)
            if kind == "a":
                keys[i] = [tok, tools, ts]
            else:
                users.append(i)
    if all_tokens:
        tot["tokens"] = sum(all_tokens["total"].values())
        tday["tokens"] = sum(sum(d.get(today, [0])) for d in all_tokens["daily"].values())
    logs, dirs, open_tools = {}, {}, {}
    for fk, ent in files.items():
        root, rel = fk.split("|", 1)
        p = os.path.join(root, rel)
        if ent["sig"][1] > started - RECENT:
            logs[p] = [ent["sig"][0], bool(ent["sub"])]
            if ent.get("end"):
                open_tools.setdefault(ent["end"][0], []).extend(ent["end"][1])
            d = os.path.dirname(p)
            while len(d) >= len(root):
                dirs[d] = 0
                if d == root:
                    break
                d = os.path.dirname(d)
        dirs.setdefault(root, 0)
    return {"at": started, "today": today, "total": {k: tot[k] for k in FIELDS[:3]}, "day": {k: tday[k] for k in FIELDS[:3]},
            "sids": sorted(sids), "day_sids": sorted(tsid), "hours": hours, "hour_sids": {k: sorted(v) for k, v in hsid.items()},
            "keys": keys, "open": open_tools, "users": users, "logs": logs, "dirs": sorted(dirs)}


def tail(path, start):
    """Rows appended after byte `start`, beginning with the row that was being written at that moment."""
    with open(path, "rb") as f:
        size = f.seek(0, 2)
        if size <= start:
            return []
        at = max(0, start - TAIL)
        f.seek(at)
        cut = f.read(start - at).rfind(b"\n") + 1
        f.seek(at + cut)
        return f.read().split(b"\n")


def fresh(b):
    """Logs that may have grown: the recent ones plus new files in the folders in use."""
    logs = dict(b["logs"])
    new = b["at"] - SLACK

    def look(d, deep):
        try:
            with os.scandir(d) as it:
                for e in it:
                    p = os.path.join(d, e.name)
                    if e.name.endswith(".jsonl"):
                        if p not in logs and e.stat().st_mtime > new:
                            logs[p] = [0, "/subagents/" in p.replace("\\", "/") or e.name.startswith("agent-")]
                    elif deep and "." not in e.name[-6:] and p not in known and e.is_dir() and e.stat().st_mtime > new:
                        look(p, deep - 1)
        except OSError:
            pass
    known = set(b["dirs"])
    for d in b["dirs"]:
        try:
            if os.stat(d).st_mtime > new:
                look(d, 3)
        except OSError:
            pass
    return logs


def quick(b, now=None):
    now = now or time.time()
    tot, day = Counter(b["total"]), Counter(b["day"])
    sids, dsid = set(b["sids"]), set(b["day_sids"])
    hours = {int(k): list(v) for k, v in b["hours"].items()}
    hsid = {int(k): set(v) for k, v in b["hour_sids"].items()}
    today = time.strftime("%Y-%m-%d", time.gmtime(now))
    if today != b["today"]:          # midnight since the base: yesterday's count does not belong to today
        day, dsid = Counter(), set()
    users, best, tools, first, main = set(b["users"]), {}, {}, {}, {}
    old = b["at"] - SLACK
    for path, (size, sub) in fresh(b).items():
        try:
            lines = tail(path, size)
        except OSError:
            continue
        sid = os.path.basename(path)
        for line in lines:
            if b'"user"' not in line and b'"assistant"' not in line:
                continue
            try:
                d = json.loads(line)
                ts = au._ts(d.get("timestamp", ""))
                kind = d.get("type")
            except (ValueError, AttributeError):
                continue
            if ts is None or ts < old or ts > now + 60:
                continue
            is_today, h = time.strftime("%Y-%m-%d", time.gmtime(ts)) == today, _hour(ts)
            if kind == "user" and not sub:
                uid = d.get("uuid")
                if uid and uid not in users and au.human_text(d) is not None:
                    users.add(uid)
                    tot["msgs"] += 1; day["msgs"] += is_today
                    hours.setdefault(h, [0, 0, 0])[1] += 1
            elif kind == "assistant":
                m = d.get("message") or {}
                mid = m.get("id") or d.get("uuid")
                if not mid or m.get("model") == "<synthetic>":
                    continue
                u = m.get("usage") or {}
                n = sum(u.get(k) or 0 for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
                best[mid] = max(best.get(mid, 0), n)
                first[mid] = max(first.get(mid, 0), ts)
                for x in m.get("content") or []:
                    if isinstance(x, dict) and x.get("type") == "tool_use":
                        tools.setdefault(mid, set()).add(x.get("id"))
                if not sub:
                    main[mid] = sid
    for mid, n in best.items():
        had = b["keys"].get(mid, [0, 0, 0])
        ts = had[2] or first[mid]
        dt, dn = max(0, n - had[0]), len(tools.get(mid, set()) - set(b["open"].get(mid, ())))
        is_today = time.strftime("%Y-%m-%d", time.gmtime(ts)) == today
        for c in (tot, day) if is_today else (tot,):
            c["tokens"] += dt; c["tools"] += dn
        h = _hour(ts)
        v = hours.setdefault(h, [0, 0, 0])
        v[0] += dt; v[2] += dn
        if mid in main:
            sids.add(main[mid]); hsid.setdefault(h, set()).add(main[mid])
            if is_today:
                dsid.add(main[mid])
    return {"v": 1, "at": int(now), "full": int(b["at"]), "tz": "UTC", "day": today,
            "total": {**{k: tot[k] for k in FIELDS[:3]}, "sessions": len(sids)},
            "today": {**{k: day[k] for k in FIELDS[:3]}, "sessions": len(dsid)},
            "hours": {str(h): v + [len(hsid.get(h, ()))] for h, v in sorted(hours.items())[-3:]}}


def write(path, d):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"))
    os.replace(tmp, path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with open(a.base, encoding="utf-8") as f:
        b = json.load(f)
    if time.time() - b["at"] > 1800:
        sys.exit("the base is older than half an hour, run ai_usage.py first")
    r = quick(b)
    write(a.out, r)
    print("live:", r["total"])
