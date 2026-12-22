#!/usr/bin/env python3
"""Watches the local AI logs and streams every new token count to the collector the moment it is written.

  send.py --name pc --state FILE --ssh user@host --remote "command on the server"      a PC, over SSH
  send.py --name server --state FILE --sock /path/collect.sock                         the server itself
  send.py --scan --state FILE        only count: prints totals per tool from the logs, sends nothing
  send.py --bridge /path/collect.sock     server end of the SSH pipe (stdin/stdout <-> socket)
  send.py --install ...              Linux: keep the same command running as a systemd user service

Numbers only: a row is a hash of an id, a tool name, a model family, a time and counts. No text, no name, no path.
Every row has its own key and the collector keeps each key once, so sending a row again changes nothing. The read
position of a log moves on only after the collector has answered, so a broken connection loses nothing.
Works on Windows, WSL and Linux; the folders come from the home directory and from --home."""
import argparse, glob, hashlib, json, os, queue, shlex, socket, sqlite3, subprocess, sys, threading, time

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts")]
import ai_usage as au

CHUNK, BATCH = 4 << 20, 1500
FAST, SLOW, WALK = .25, 1.0, 20.0     # seconds: files in use, files of the last two days, every folder
HOT, WARM = 900, 2 * 86400


def key(*a):
    return hashlib.sha256("|".join(map(str, a)).encode("utf-8", "replace")).hexdigest()[:16]


def num(x):
    return x if isinstance(x, int) and not isinstance(x, bool) and x > 0 else 0


# ---- one reader per tool: a log line in, rows out. Nothing here remembers earlier lines.
def claude(path, off, line):
    if b'"assistant"' not in line and b'"user"' not in line:
        return
    d = json.loads(line.decode("utf-8", "ignore"))
    ts, kind = au._ts(d.get("timestamp", "")), d.get("type")
    if ts is None:
        return
    base = os.path.basename(path)
    sub = "/subagents/" in path.replace("\\", "/") or base.startswith("agent-")
    if kind == "user":
        if not sub and au.human_text(d) is not None:
            yield ["u", key("u", d.get("uuid") or line), int(ts)]
    elif kind == "assistant":
        m = d.get("message") or {}
        mid = m.get("id") or d.get("uuid")
        if not mid or m.get("model") == "<synthetic>":
            return
        for x in m.get("content") or []:
            if isinstance(x, dict) and x.get("type") == "tool_use":
                yield ["t", key("t", mid, x.get("id")), int(ts)]
        u = m.get("usage") or {}
        yield ["a", key("claude", mid), "Claude", au.model_family(m.get("model")), int(ts), num(u.get("input_tokens")), num(u.get("output_tokens")),
               num(u.get("cache_read_input_tokens")), num(u.get("cache_creation_input_tokens")), "" if sub else key("s", base)]


def codex(path, off, line):
    if b"token_count" not in line:
        return
    d = json.loads(line)
    p = d.get("payload") or {}
    info = p.get("info")
    if p.get("type") != "token_count" or not info:
        return
    t, c = info["last_token_usage"], num(info["last_token_usage"].get("cached_input_tokens"))
    # the running total names the event: it only grows, so a line with a total seen before reports no new use
    yield ["a", key("codex", os.path.basename(path), json.dumps(info["total_token_usage"], sort_keys=True)), "Codex", "gpt", int(au._ts(d["timestamp"])),
           max(num(t.get("input_tokens")) - c, 0), num(t.get("output_tokens")), c, num(t.get("cache_write_input_tokens")), ""]


def gemini(path, off, line):
    if b'"tokens"' not in line:
        return
    d = json.loads(line)
    t = d["tokens"]
    c = num(t.get("cached"))
    yield ["a", key("gemini", d["id"]), "Gemini", "gemini", int(au._ts(d["timestamp"])), max(num(t.get("input")) - c, 0),
           num(t.get("output")) + num(t.get("thoughts")) + num(t.get("tool")), c, 0, ""]


def antigravity(path, off, line):
    if b'"input_tokens"' not in line and b'"output_tokens"' not in line:
        return
    d = json.loads(line)
    t = [num(d.get(k)) for k in ("input_tokens", "output_tokens", "cache_read_tokens")]
    if any(t):
        conv, step = path.replace("\\", "/").split("/brain/")[-1].split("/")[0], d.get("step_index")
        yield ["a", key("agy", conv, d["created_at"] if step is None else step), "Antigravity", "gemini", int(au._ts(d["created_at"]))] + t + [0, ""]


def evren(path, off, line):
    d = json.loads(line)
    yield ["a", key("evren", off, line.decode("utf-8", "replace").strip()), "Evren", "", int(d["t"]), num(d.get("in")), num(d.get("out")), 0, 0, ""]


def opencode_row(mid, data):
    d = json.loads(data)
    t = d.get("tokens")
    if d.get("role") != "assistant" or not t:
        return None
    c = t.get("cache") or {}
    r = ["a", key("opencode", mid), "OpenCode", "", int(d["time"]["created"] / 1000), num(t.get("input")), num(t.get("output")) + num(t.get("reasoning")),
         num(c.get("read")), num(c.get("write")), ""]
    return r if any(r[5:9]) else None


def places(homes):
    """(reader, folder, file name test) for every tool folder that exists."""
    out = []
    jl = lambda n: n.endswith(".jsonl")
    for h in homes:
        for d in sorted(glob.glob(glob.escape(h) + "/.claude*/projects")):
            out.append((claude, d, jl))
        for d in ("sessions", "archived_sessions"):
            out.append((codex, h + "/.codex/" + d, jl))
        out.append((gemini, h + "/.gemini/tmp", jl))
        out.append((antigravity, h + "/.gemini/antigravity-cli/brain", lambda n: n == "transcript_full.jsonl"))
        out.append((evren, h + "/.claude/desk/ops", lambda n: n == "evren-usage.jsonl"))
    seen, res = set(), []
    for f, d, t in out:
        r = os.path.realpath(d)
        if r not in seen and os.path.isdir(d):
            seen.add(r)
            res.append((f, d.replace("\\", "/"), t))
    return res


class Logs:
    """Finds the logs, remembers how far each one was read, hands out the rows that were added."""

    def __init__(self, homes, state):
        self.homes, self.state_file, self.pos, self.t_day = homes, state, {}, time.time()
        try:
            with open(state, encoding="utf-8") as f:
                d = json.load(f)
            self.pos, self.t_day = d["pos"], d.get("day", 0)      # the first version kept no day: reread recent logs at once
        except (OSError, ValueError, KeyError):
            pass
        self.files, self.dirs, self.db, self.bad, self.why, self.denied = {}, {}, {}, 0, {}, set()
        self.t_walk = self.t_slow = self.saved = self.t_again = 0
        self.todo = []
        self.dirty = False

    def save(self, force=False):
        if self.dirty and (force or time.time() - self.saved > 3):
            tmp = self.state_file + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"pos": self.pos, "day": self.t_day}, f, separators=(",", ":"))
            os.replace(tmp, self.state_file)
            self.saved, self.dirty = time.time(), False

    def look(self, reader, d, test):
        """Walks one folder; keeps the time of each folder so that a new file is noticed without a full walk."""
        try:
            self.dirs[d] = [os.stat(d).st_mtime, reader, test]
            with os.scandir(d) as it:
                for e in it:
                    p = d + "/" + e.name
                    try:
                        if e.is_dir(follow_symlinks=False):
                            self.look(reader, p, test)
                        elif test(e.name):
                            s = e.stat()
                            f = self.files.get(p)
                            if f is None:
                                self.files[p] = [reader, s.st_mtime, 0]
                            elif s.st_mtime > f[1]:
                                f[1] = s.st_mtime
                    except OSError:
                        pass
        except PermissionError:
            self.denied.add(d)
        except OSError:
            self.dirs.pop(d, None)

    def walk(self):
        for reader, d, test in places(self.homes):
            self.look(reader, d, test)
        for h in self.homes:
            p = h + "/.local/share/opencode/opencode.db"
            if os.path.exists(p):
                self.db.setdefault(p, None)

    def refresh(self):
        now = time.time()
        if now - self.t_walk > WALK:
            self.walk()
            self.t_walk = self.t_slow = time.time()
            return [p for p in self.files]
        if now - self.t_slow > SLOW:
            self.t_slow = now
            for d, (m, reader, test) in list(self.dirs.items()):
                if now - m < WARM:
                    try:
                        if os.stat(d).st_mtime != m:
                            self.look(reader, d, test)
                    except OSError:
                        self.dirs.pop(d, None)
            return [p for p, f in self.files.items() if now - f[1] < WARM]
        return [p for p, f in self.files.items() if now - f[1] < HOT]

    def read(self, p):
        """(rows, new position) of the complete lines added to p, or None."""
        reader = self.files[p][0]
        off, mark, ino = (list(self.pos.get(p) or [0, ""]) + [0])[:3]      # a state file of the first version has two fields
        st = os.stat(p)
        size = st.st_size
        if ino and ino != st.st_ino:         # another file under the same name
            off = 0
        if size == off and (ino or not off):
            return None
        with open(p, "rb") as f:
            if off:      # the bytes before the position must still be the ones read last time, else the log was rewritten
                n = min(64, off)
                f.seek(off - n)
                if size < off or hashlib.sha256(f.read(n)).hexdigest()[:12] != mark:
                    off = 0
            if off and size == off:          # an entry of the first version, checked once and completed with the identity
                return [], [off, mark, st.st_ino]
            f.seek(off)
            buf = f.read(CHUNK)
            while b"\n" not in buf:
                more = f.read(CHUNK)
                if not more:
                    return None          # a line is still being written
                buf += more
        buf = buf[:buf.rindex(b"\n") + 1]
        rows, at = [], off
        for line in buf.split(b"\n")[:-1]:
            try:
                rows += [r for r in reader(p, at, line) or ()]
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                self.bad += 1
                w = "%s %s %s" % (reader.__name__, type(e).__name__, "usage" if b'"usage"' in line or b"tokens" in line else "no usage")
                self.why[w] = self.why.get(w, 0) + 1
            at += len(line) + 1
        self.files[p][1] = max(self.files[p][1], time.time() if off else os.stat(p).st_mtime)
        end = off + len(buf)
        if end >= 64:
            tail = buf[-64:] if len(buf) >= 64 else None
        else:
            tail = None
        if tail is None:
            with open(p, "rb") as f:
                f.seek(max(0, end - 64))
                tail = f.read(min(64, end))
        return rows, [end, hashlib.sha256(tail).hexdigest()[:12], st.st_ino]

    def again(self):
        """Once a day every log of the last two days is read from the start, one at a time: whatever a rewritten file or an
        unnoticed fault left out is counted then. Rows that are known already change nothing."""
        now = time.time()
        if now - self.t_day > 86400:
            self.t_day, self.todo, self.dirty = now, [p for p, f in self.files.items() if now - f[1] < WARM], True
        elif self.todo and now - self.t_again > 3:
            self.t_again = now
            self.pos.pop(self.todo.pop(), None)

    def read_db(self, p):
        """OpenCode keeps its messages in SQLite: look again at the newest ones whenever the file changed."""
        sig = [os.stat(p + x).st_mtime_ns if os.path.exists(p + x) else 0 for x in ("", "-wal")]
        if self.db[p] == sig:
            return None
        last = self.pos.get(p, [0])[0]
        c = sqlite3.connect("file:%s?mode=ro" % p.replace("?", "%3f"), uri=True, timeout=5)
        try:
            top = c.execute("select max(rowid) from message").fetchone()[0] or 0
            if top < last:
                last = 0
            rows = []
            for rid, mid, data in c.execute("select rowid, id, data from message where rowid > ? order by rowid limit 20000", (max(0, last - 400),)):
                try:
                    r = opencode_row(mid, data)
                    if r:
                        rows.append(r)
                except (ValueError, KeyError, TypeError):
                    self.bad += 1
                last = max(last, rid)
        finally:
            c.close()
        self.db[p] = sig if last >= top else None
        return rows, [last]

    def news(self):
        """Yields (rows, path, new position)."""
        for p in self.refresh():
            while True:
                try:
                    r = self.read(p)
                except FileNotFoundError:
                    self.files.pop(p, None)
                    break
                except OSError:
                    break
                if not r:
                    break
                yield r[0], p, r[1]
                if self.pos.get(p, [0])[0] != r[1][0]:
                    break                # not accepted yet
        for p in list(self.db):
            try:
                r = self.read_db(p)
            except (OSError, sqlite3.Error):
                continue
            if r:
                yield r[0], p, r[1]


class Link:
    """The way to the collector: SSH or the local socket. One batch at a time, each one answered."""

    def __init__(self, a):
        self.a, self.p, self.q, self.n, self.last = a, None, None, 0, 0

    def open(self):
        self.close()
        self.q = queue.Queue()
        if self.a.sock:
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            s.connect(self.a.sock)
            self.out, src, self.p = s.makefile("wb"), s.makefile("rb"), s
        else:
            cmd = ["ssh", "-T", "-C", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=3",
                   self.a.ssh, self.a.remote]
            self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                      creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self.out, src = self.p.stdin, self.p.stdout

        def pump(q=self.q):
            try:
                for line in src:
                    q.put(line)
            except (OSError, ValueError):
                pass
            q.put(None)
        threading.Thread(target=pump, daemon=True).start()
        self.ask({"hello": self.a.name}, "hello")

    def ask(self, d, want):
        self.out.write(json.dumps(d, separators=(",", ":")).encode() + b"\n")
        self.out.flush()
        try:
            line = self.q.get(timeout=40)
        except queue.Empty:
            raise ConnectionError("no answer")
        r = json.loads(line) if line else {}
        if want not in r:
            raise ConnectionError("collector is full" if "full" in r else "closed")
        self.last = time.time()
        return r

    def send(self, rows):
        self.n += 1
        r = self.ask({"b": self.n, "rows": rows}, "ok")
        if r["ok"] != self.n:
            raise ConnectionError("wrong answer")
        return r.get("bad", 0)

    def close(self):
        if self.p is not None:
            for f in (getattr(self, "out", None),):
                try:
                    f.close()
                except (OSError, AttributeError, ValueError):
                    pass
            if isinstance(self.p, subprocess.Popen):
                self.p.kill()
                self.p.wait()
            else:
                self.p.close()
        self.p = None


def one_only(path):
    """Two senders of the same state file would only waste work: the second one leaves."""
    f = open(path + ".lock", "a+")
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit(0)
    return f


def run(a):
    lock = one_only(a.state)
    log = a.state + ".log"

    def say(*x):
        if os.path.exists(log) and os.path.getsize(log) > 200000:
            os.replace(log, log + ".1")
        with open(log, "a", encoding="utf-8") as f:
            print(time.strftime("%m-%d %H:%M:%S"), *x, file=f)
    logs, link, wait, sent, bad = Logs(a.homes, a.state), Link(a), 1, 0, 0
    if os.name != "nt":
        os.nice(10)
    t_say = 0
    while True:
        try:
            link.open()
            say("connected")
            for p in logs.db:
                logs.db[p] = None
            wait = 1
            while True:
                batch, ends = [], {}

                def flush():
                    nonlocal batch, ends, sent, bad
                    for i in range(0, len(batch), BATCH):
                        bad += link.send(batch[i:i + BATCH])
                    sent += len(batch)
                    if ends:
                        logs.pos.update(ends)
                        logs.dirty = True
                        logs.save()
                    batch, ends = [], {}
                for rows, p, end in logs.news():
                    batch += rows
                    ends[p] = end
                    if len(batch) >= BATCH or time.time() - link.last > 5 or p in logs.files and end[0] < os.path.getsize(p):
                        flush()
                        if time.time() - link.last > 5:
                            link.ask({"ping": 1}, "pong")
                if batch or ends:
                    flush()
                logs.save()
                logs.again()
                if time.time() - link.last > 5:
                    link.ask({"ping": 1}, "pong")
                if time.time() - t_say > 3600:
                    t_say = time.time()
                    say("sent", sent, "refused", bad, "unreadable lines", logs.bad, "files", len(logs.files), "folders without permission", len(logs.denied))
                time.sleep(FAST)
        except (OSError, ValueError, ConnectionError) as e:
            link.close()
            for p in logs.db:
                logs.db[p] = None        # what was not answered is read again
            logs.save(True)
            say("connection lost:", type(e).__name__, str(e)[:60], "- again in", wait, "s")
            time.sleep(wait)
            wait = min(wait * 2, 30)


def scan(a):
    """Reads every log from the start and adds up each key once. Independent of what was sent before."""
    logs = Logs(a.homes, os.devnull)
    logs.pos, logs.t_walk = {}, 0
    ans, seen = {}, {"u": set(), "t": set()}
    logs.walk()
    for p in list(logs.files):
        while True:
            try:
                r = logs.read(p)
            except OSError:
                break
            if not r:
                break
            logs.pos[p] = r[1]
            keep(r[0], ans, seen)
    for p in logs.db:
        while logs.db[p] is None:
            r = logs.read_db(p)
            logs.pos[p] = r[1]
            keep(r[0], ans, seen)
    by = {}
    if a.dump:       # one line per answer, to compare with the collector's own table
        with open(a.dump, "w") as f:
            f.writelines("%s %d %d\n" % (k, sum(c), ts) for k, (_, c, ts) in ans.items())
    for src, c, _ in ans.values():
        by[src] = [x + y for x, y in zip(by.get(src, [0] * 4), c)]
    return {"at": int(time.time()), "total": sum(map(sum, by.values())), "by": by, "answers": len(ans), "msgs": len(seen["u"]), "tools": len(seen["t"]),
            "files": len(logs.files), "unreadable_lines": logs.bad, "why": logs.why, "no_permission": len(logs.denied)}, ans, seen


def keep(rows, ans, seen):
    for r in rows:
        if r[0] == "a":
            o = ans.get(r[1])
            ans[r[1]] = (r[2], r[5:9], r[4]) if o is None else (o[0], [max(x, y) for x, y in zip(o[1], r[5:9])], o[2])
        else:
            seen[r[0]].add(r[1])


def bridge(path):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(path)

    def up():
        while True:
            b = os.read(0, 65536)
            if not b:
                break
            s.sendall(b)
        s.shutdown(socket.SHUT_WR)
    threading.Thread(target=up, daemon=True).start()
    while True:
        b = s.recv(65536)
        if not b:
            break
        os.write(1, b)


def install(a, argv):
    unit = os.path.expanduser("~/.config/systemd/user/token-stream.service")
    os.makedirs(os.path.dirname(unit), exist_ok=True)
    cmd = " ".join(shlex.quote(x).replace("%", "%%") for x in [sys.executable, os.path.abspath(__file__)] + [x for x in argv if x != "--install"])
    with open(unit, "w") as f:
        f.write("[Unit]\nDescription=Token counts to the collector\nAfter=network-online.target\n\n[Service]\nExecStart=%s\nRestart=always\nRestartSec=5\nNice=10\n\n[Install]\nWantedBy=default.target\n" % cmd)
    for c in (["daemon-reload"], ["enable", "--now", "token-stream.service"], ["restart", "token-stream.service"]):
        subprocess.run(["systemctl", "--user"] + c, check=True)
    subprocess.run(["loginctl", "enable-linger"], check=False)
    print("installed:", unit)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="pc")
    ap.add_argument("--state", default=os.path.expanduser("~/.cache/token-stream.json"))
    ap.add_argument("--home", dest="homes", action="append", help="a home folder to read, may be given more than once (default: this user's)")
    ap.add_argument("--ssh", help="user@host of the collector")
    ap.add_argument("--remote", default="token-stream", help="command that opens the collector on the server")
    ap.add_argument("--sock")
    ap.add_argument("--bridge")
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--dump", help="with --scan: also write key, tokens and time of every answer to this file")
    ap.add_argument("--install", action="store_true")
    a = ap.parse_args()
    a.homes = [h.replace("\\", "/").rstrip("/") for h in a.homes or [os.path.expanduser("~")]]
    if a.bridge:
        bridge(a.bridge)
    elif a.scan:
        print(json.dumps(scan(a)[0]))
    else:
        os.makedirs(os.path.dirname(os.path.abspath(a.state)), exist_ok=True)
        if not a.ssh and not a.sock:
            ap.error("--ssh or --sock is needed")
        install(a, sys.argv[1:]) if a.install else run(a)
