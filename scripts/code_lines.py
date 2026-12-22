#!/usr/bin/env python3
"""Count lines of code added across every local git repository (numbers only).

scan:  code_lines.py scan --out part.json ROOT [ROOT ...]
       Finds git repositories under the roots (bare clones included) and records every
       non-merge commit once: hash -> [epoch, mine, added, deleted]. mine is 1 when the author
       name matches OWNER_RE (the owner and the owner's agent accounts), else 0. No names or
       e-mails are stored.
merge: code_lines.py merge --out data/code.json part.json [part.json ...]
       Unions the parts by commit hash (the same repo cloned on several machines counts once),
       keeps the owner's commits and writes public totals.
Lock files, build output, vendored code, images, JSON and minified files are excluded.
"""
import argparse, collections, datetime as dt, json, os, re, subprocess, sys, time

EXCLUDE = ["*node_modules*", "*package-lock.json", "*yarn.lock", "*pnpm-lock.yaml", "*dist/*", "*.min.js",
           "*.lock", "*build/*", "*.png", "*.jpg", "*.jpeg", "*.gif", "*.webp", "*.svg", "*.json", "*vendor/*",
           "*.map", "*.csv", "*.pb", "*.bin", "*__pycache__*", "*.venv*", "*venv/*", "*.min.css", "*.lockb"]
SKIP_DIRS = {"node_modules", ".venv", "venv", "__pycache__", "AppData", ".cache", ".npm", ".cargo", ".rustup",
             "site-packages", ".nuget", "Library", "go", ".local", "snap", ".vscode-server", ".cursor-server"}
BULK = 0   # 0: every owner commit counts (owner choice); >0 skips single commits adding more lines than this
# Author names that count as the owner. The default is the owner's own GitHub name; the private daily
# job passes its full list (the owner's agent accounts) with --owner-re.
DEFAULT_OWNER_RE = r"^(linda|lindamosep|linda[- ]?mosep)$"
OWNER_RE = re.compile(DEFAULT_OWNER_RE, re.I)


def find_repos(root, max_depth=6):
    root = os.path.abspath(os.path.expanduser(root))
    found = []
    for dp, dirs, files in os.walk(root, onerror=lambda e: None):
        depth = dp[len(root):].count(os.sep)
        if ".git" in dirs or ".git" in files:   # .git as a file: worktree or submodule
            found.append(dp)
        if os.path.basename(dp).endswith(".git") and "HEAD" in files and "objects" in dirs:
            found.append(dp)       # bare clone
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and d != ".git" and not d.startswith(".Trash")]
        if depth >= max_depth:
            dirs[:] = []
    return found


def scan_repo(gd):
    base = ["git", "-c", "safe.directory=*", "-C", gd]
    try:   # cheap pass first: skip repos without a single commit by the owner (cloned third-party code)
        names = subprocess.run(base + ["log", "--all", "--no-merges", "--format=%an"], capture_output=True,
                               text=True, timeout=300, errors="replace").stdout.splitlines()
    except Exception:
        return {}
    if not any(OWNER_RE.match(n.strip()) for n in set(names)):
        return {}
    # diff only the owner's commits: git matches --author against "Name <email>"
    pat = OWNER_RE.pattern[:-1] if OWNER_RE.pattern.endswith("$") else OWNER_RE.pattern
    args = base + ["log", "--perl-regexp", "--regexp-ignore-case", "--author=" + pat + " <", "--all", "--no-merges", "--format=@%H|%at|%an", "--numstat", "--", "."]
    args += [f":(exclude){p}" for p in EXCLUDE]
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=900, errors="replace")
        if r.returncode != 0:   # git without PCRE: diff every commit, the name filter below still applies
            r = subprocess.run([x for x in args if not x.startswith(("--perl-regexp", "--regexp-ignore", "--author="))],
                               capture_output=True, text=True, timeout=900, errors="replace")
        out = r.stdout
    except Exception:
        return {}
    commits, cur = {}, None
    for line in out.splitlines():
        if line.startswith("@"):
            h, t, e = (line[1:].split("|", 2) + ["", ""])[:3]
            cur = [int(t) if t.isdigit() else 0, 1 if OWNER_RE.match(e.strip()) else 0, 0, 0]
            commits[h] = cur
        elif cur is not None and line.strip():
            p = line.split("\t")
            if len(p) == 3 and p[0].isdigit() and p[1].isdigit():
                cur[2] += int(p[0]); cur[3] += int(p[1])
    return commits


def cmd_scan(a):
    global OWNER_RE
    OWNER_RE = re.compile(a.owner_re or DEFAULT_OWNER_RE, re.I)
    allc, nrepo, stores = {}, 0, set()
    for root in a.roots:
        for gd in find_repos(root):
            try:   # worktrees share one object store: scan each store once
                cd = subprocess.run(["git", "-c", "safe.directory=*", "-C", gd, "rev-parse", "--git-common-dir"],
                                    capture_output=True, text=True, timeout=60).stdout.strip()
                cd = os.path.realpath(os.path.join(gd, cd)) if cd else gd
            except Exception:
                cd = gd
            if cd in stores:
                continue
            stores.add(cd)
            c = scan_repo(gd)
            if c:
                nrepo += 1
                for h, v in c.items():
                    allc.setdefault(h, v)
    tmp = a.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"repos": nrepo, "commits": allc}, f, separators=(",", ":"))
    os.replace(tmp, a.out)
    print(f"scan: {nrepo} repos, {len(allc)} commits -> {a.out}", file=sys.stderr)


def load_parts(paths):
    allc, nrepo = {}, 0
    for p in paths:
        try:
            d = json.load(open(p))
        except Exception:
            print(f"skip unreadable part {p}", file=sys.stderr)
            continue
        nrepo += d.get("repos", 0)
        for h, v in d["commits"].items():
            allc.setdefault(h, v)
    return allc, nrepo


def cmd_merge(a):
    allc, nrepo = load_parts(a.parts)
    tz = dt.timezone(dt.timedelta(hours=a.tz))
    today = dt.datetime.now(tz).date()
    days30 = [(today - dt.timedelta(days=i)).isoformat() for i in range(30, 0, -1)]
    tot = [0, 0, 0]; per_day = collections.defaultdict(lambda: [0, 0, 0]); by_month = collections.Counter()
    bulk = 0
    others = 0
    h0 = int(time.time() // 3600) * 3600 - (24 * 31 - 1) * 3600      # UTC days and hours for the zoomable chart
    utc_days, utc_hours = collections.Counter(), [0] * (24 * 31)
    for t, mine, ad, de in allc.values():
        if not mine:
            others += 1
            continue
        if BULK and ad > BULK:
            bulk += 1
            continue
        d = dt.datetime.fromtimestamp(t, tz).date().isoformat()
        tot[0] += 1; tot[1] += ad; tot[2] += de
        p = per_day[d]; p[0] += 1; p[1] += ad; p[2] += de
        by_month[d[:7]] += ad
        utc_days[time.strftime("%Y-%m-%d", time.gmtime(t))] += 1
        if 0 <= t - h0 < 24 * 31 * 3600:
            utc_hours[int(t - h0) // 3600] += 1
    days = sorted(dt.date.fromisoformat(d) for d in per_day)
    best = run = 0; prev = None
    for d in days:
        run = run + 1 if prev and (d - prev).days == 1 else 1
        best = max(best, run); prev = d
    ai = {}
    if a.agent_lines or a.ai:
        by = {}
        try:
            by.update(json.load(open(a.agent_lines))["by_source"]) if a.agent_lines else None
        except Exception as e:
            print(f"agent lines unreadable: {type(e).__name__}", file=sys.stderr)
        try:
            by["Claude"] = int(json.load(open(a.ai))["total"]["ai_lines"]) if a.ai else 0
        except Exception as e:
            print(f"ai.json has no ai_lines: {type(e).__name__}", file=sys.stderr)
        by = {k: int(v) for k, v in by.items() if isinstance(v, (int, float)) and v > 0}
        ai = {"total": sum(by.values()), "by_source": dict(sorted(by.items(), key=lambda x: -x[1]))}
    res = {"generated": today.isoformat(), "commits": tot[0], "added": tot[1], "deleted": tot[2], "net": tot[1] - tot[2],
           "repos_scanned": nrepo, "skipped_bulk_commits": bulk, "other_authors_commits": others,
           "active_days": len(days), "longest_streak": best,
           "first": days[0].isoformat() if days else None, "last": days[-1].isoformat() if days else None,
           "ai_written": ai,
           "last30": {"commits": sum(per_day[d][0] for d in days30), "added": sum(per_day[d][1] for d in days30)},
           "by_month": dict(sorted(by_month.items())),
           "daily": {d: per_day[d] for d in days30},
           "series": {"tz": "UTC", "days": dict(sorted(utc_days.items())), "h0": h0, "hours": utc_hours}}
    tmp = a.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump(res, f, separators=(",", ":"))
    os.replace(tmp, a.out)
    print(f"code: {res['commits']} commits, +{res['added']} lines -> {a.out}")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("scan"); s.add_argument("roots", nargs="+"); s.add_argument("--out", required=True)
    s.add_argument("--owner-re", default="")
    m = sp.add_parser("merge"); m.add_argument("parts", nargs="+"); m.add_argument("--out", required=True)
    m.add_argument("--agent-lines", default=""); m.add_argument("--ai", default="")
    m.add_argument("--tz", type=int, default=int(os.environ.get("AI_TZ_OFFSET", "7")))
    a = ap.parse_args()
    {"scan": cmd_scan, "merge": cmd_merge}[a.cmd](a)


if __name__ == "__main__":
    main()
