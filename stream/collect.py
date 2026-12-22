#!/usr/bin/env python3
"""Token usage collector: local senders stream rows into a UNIX socket, browsers read totals over Server-Sent Events.

  collect.py --dir DATA --sock PATH --port 8791 [--extra live.json] [--publish DIR] [--origin URL]

Every row has a unique key, so sending it again changes nothing."""
import argparse, asyncio, datetime, json, os, re, shutil, signal, sqlite3, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

SOURCES = ("Claude", "Codex", "Gemini", "OpenCode", "Evren", "Antigravity")
NAME, HEX, FAMILY = re.compile(r"[a-z0-9-]{1,24}"), re.compile(r"[0-9a-fA-F]{16}"), re.compile(r"[a-z0-9.-]{0,16}")
LINE, HEADER, SLOW_CLIENT = 4 << 20, 8192, 64 * 1024
GAP, HEARTBEAT, PUBLISH, SERIES_HOURS, SILENT = .2, 15.0, 60.0, 744, 90      # senders ping every 5 s
FIELDS = ["tokens", "msgs", "tools", "sessions"]
_days = {}


def day_of(ts):
    n = int(ts) // 86400
    d = _days.get(n)
    if d is None:
        d = _days[n] = time.strftime("%Y-%m-%d", time.gmtime(n * 86400))
    return d


def dump(x):
    return json.dumps(x, separators=(",", ":"))


def is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def check(r, now):
    """The row with its key as bytes, or None when any field is wrong."""
    try:
        kind, k = r[0], r[1]
        if len(r) != {"a": 10, "u": 3, "t": 3}[kind] or not HEX.fullmatch(k):
            return None
        ts = r[4] if kind == "a" else r[2]
        if not is_int(ts) or not 1.5e9 < ts < now + 300:
            return None
        if kind != "a":
            return kind, bytes.fromhex(k), ts
        src, family, counts, ses = r[2], r[3], r[5:9], r[9]
        if src not in SOURCES or not FAMILY.fullmatch(family) or (ses != "" and not HEX.fullmatch(ses)):
            return None
        if not all(is_int(c) and 0 <= c <= 2000000000 for c in counts):
            return None
        return kind, bytes.fromhex(k), src, family, ts, counts, ses
    except (TypeError, KeyError, IndexError):
        return None


class Agg:
    """All totals in memory; changed only by exact deltas."""

    def __init__(self):
        self.total, self.msgs, self.tools, self.sessions = [0, 0, 0, 0], 0, 0, set()
        self.daily, self.day, self.hour, self.last = {}, {}, {}, None

    def _buckets(self, ts):
        """The Claude day and hour of ts, each [tokens, msgs, tools, sessions]."""
        d, h = day_of(ts), ts - ts % 3600
        a = self.day.get(d)
        if a is None:
            a = self.day[d] = [0, 0, 0, set()]
        b = self.hour.get(h)
        if b is None:
            b = self.hour[h] = [0, 0, 0, set()]
        return a, b

    def add(self, src, family, ts, d4, new_answer, ses):
        i, o, cr, cw = d4
        n = i + o + cr + cw
        t = self.total
        t[0] += i
        t[1] += o
        t[2] += cr
        t[3] += cw
        days = self.daily.get(src)
        if days is None:
            days = self.daily[src] = {}
        d = day_of(ts)
        v = days.get(d)
        if v is None:
            days[d] = [i, o, cr, cw]
        else:
            v[0] += i
            v[1] += o
            v[2] += cr
            v[3] += cw
        if new_answer and ses:
            self.sessions.add(ses)
        if src == "Claude":
            for b in self._buckets(ts):
                b[0] += n
                if new_answer and ses:
                    b[3].add(ses)
        if n and (self.last is None or ts >= self.last["ts"]):
            self.last = {"src": src, "family": family, "n": n, "ts": ts}

    def user(self, ts):
        self.msgs += 1
        for b in self._buckets(ts):
            b[1] += 1

    def tool(self, ts):
        self.tools += 1
        for b in self._buckets(ts):
            b[2] += 1


class Store:
    def __init__(self, folder):
        os.makedirs(folder, exist_ok=True)
        self.folder, self.path = folder, os.path.join(folder, "collect.db")
        self.db = sqlite3.connect(self.path, isolation_level=None)
        self.db.execute("pragma journal_mode=wal")
        self.db.execute("pragma synchronous=full")     # an acknowledged row is never sent again
        for q in ("a(k blob primary key, i int, o int, cr int, cw int, ts int, src text, family text, ses text)",
                  "u(k blob primary key, ts int)", "t(k blob primary key, ts int)", "meta(k text primary key, v)"):
            self.db.execute("create table if not exists %s without rowid" % q)
        self.agg = agg = Agg()
        for i, o, cr, cw, ts, src, family, ses in self.db.execute("select i,o,cr,cw,ts,src,family,ses from a"):
            agg.add(src, family, ts, (i, o, cr, cw), True, ses)
        for (ts,) in self.db.execute("select ts from u"):
            agg.user(ts)
        for (ts,) in self.db.execute("select ts from t"):
            agg.tool(ts)

    def apply(self, rows, now=None):
        """Commits one batch and then adds it to the totals. Returns (number of bad rows, something changed)."""
        now = time.time() if now is None else now
        bad, todo, db = 0, [], self.db
        db.execute("begin immediate")
        try:
            for raw in rows:
                r = check(raw, now)
                if r is None:
                    bad += 1
                elif r[0] == "a":
                    _, k, src, family, ts, c, ses = r
                    old = db.execute("select i,o,cr,cw,ts,src,family,ses from a where k=?", (k,)).fetchone()
                    if old is None:
                        db.execute("insert into a values(?,?,?,?,?,?,?,?,?)", [k] + c + [ts, src, family, ses])
                        todo.append((self.agg.add, (src, family, ts, c, True, ses)))
                    else:
                        new = [max(x, y) for x, y in zip(old[:4], c)]
                        if new != list(old[:4]):
                            db.execute("update a set i=?,o=?,cr=?,cw=? where k=?", new + [k])
                            delta = [x - y for x, y in zip(new, old[:4])]
                            todo.append((self.agg.add, (old[5], old[6], old[4], delta, False, old[7])))
                else:
                    kind, k, ts = r
                    if db.execute("insert or ignore into %s values(?,?)" % kind, (k, ts)).rowcount == 1:
                        todo.append((self.agg.user if kind == "u" else self.agg.tool, (ts,)))
            db.execute("commit")
        except BaseException:
            db.execute("rollback")
            raise
        for f, args in todo:
            f(*args)
        return bad, bool(todo)

    def get(self, k, default=None):
        r = self.db.execute("select v from meta where k=?", (k,)).fetchone()
        return default if r is None else r[0]

    def put(self, k, v):
        self.db.execute("insert or replace into meta values(?,?)", (k, v))

    def full(self, max_db_mb, min_free_mb):
        size = sum(os.path.getsize(p) for p in (self.path, self.path + "-wal") if os.path.exists(p))
        return size > max_db_mb << 20 or shutil.disk_usage(self.folder).free < min_free_mb << 20


def quad(tokens, msgs, tools, sessions):
    return {"tokens": tokens, "msgs": msgs, "tools": tools, "sessions": sessions}


def today_of(agg, day):
    b = agg.day.get(day) or [0, 0, 0, ()]
    return quad(sum(sum(d.get(day, ())) for d in agg.daily.values()), b[1], b[2], len(b[3]))    # tokens of every tool


def plain(b):
    return [b[0], b[1], b[2], len(b[3])]


def last_hours(agg, now):
    h = int(now) // 3600 * 3600
    return {str(x): plain(agg.hour[x]) for x in (h - 7200, h - 3600, h) if x in agg.hour}


def live_data(agg, seen, now):
    at, day = int(seen or now), day_of(now)
    return {"v": 1, "at": at, "full": at, "tz": "UTC", "day": day,
            "total": quad(sum(agg.total), agg.msgs, agg.tools, len(agg.sessions)), "today": today_of(agg, day),
            "hours": last_hours(agg, now)}


def series_data(agg, now):
    h0 = int(now) // 3600 * 3600 - (SERIES_HOURS - 1) * 3600
    return {"tz": "UTC", "source": "Claude Code", "fields": FIELDS, "at": int(now),
            "days": {d: plain(agg.day[d]) for d in sorted(agg.day)}, "h0": h0,
            "hours": [plain(agg.hour[h]) if h in agg.hour else [0, 0, 0, 0]
                      for h in range(h0, h0 + SERIES_HOURS * 3600, 3600)]}


def tokens_data(agg, now):
    first30 = day_of(now - 29 * 86400)
    total, last30, by_source, by_month = [0] * 4, [0] * 4, {}, {}
    for src, days in agg.daily.items():
        for d, v in days.items():
            n = sum(v)
            by_source[src] = by_source.get(src, 0) + n
            by_month[d[:7]] = by_month.get(d[:7], 0) + n
            total = [x + y for x, y in zip(total, v)]
            if d >= first30:
                last30 = [x + y for x, y in zip(last30, v)]
    names = ("in", "out", "cr", "cw")
    return {"generated": day_of(now), "total": dict(zip(names, total)), "last30": dict(zip(names, last30)),
            "by_source": by_source, "by_month": dict(sorted(by_month.items())),
            "daily": {src: dict(sorted(days.items())) for src, days in agg.daily.items()}}


def write_atomic(path, data):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(dump(data))
    os.chmod(path + ".tmp", 0o644)
    os.replace(path + ".tmp", path)


class Cards:
    """The counter picture of the README, drawn with the total of this moment (scripts/sayac.py), kept for two seconds."""
    NAME = re.compile(r"/sayac-(en|tr|de|es|fr)-(dark|light)(-narrow)?\.svg")

    def __init__(self, repo, facts):
        sys.path.insert(0, os.path.join(repo, "scripts"))
        import sayac
        self.s, self.facts, self.kept, self.one = sayac, facts, {}, ThreadPoolExecutor(1)      # studio.LANG is global: one at a time

    def draw(self, m, tokens):
        old = self.kept.get(m.group(0))
        if old and time.monotonic() - old[0] < 2:
            return old[1]
        with open(self.facts, encoding="utf-8") as f:
            d = json.load(f)
        now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
        d.update(tokens=tokens, rendered=int(now.timestamp()))
        self.s.studio.LANG = m.group(1)
        body = self.s.card(d, now, self.s.DARK if m.group(2) == "dark" else self.s.LIGHT, 1 if m.group(3) else 0).svg().encode()
        self.kept[m.group(0)] = (time.monotonic(), body)
        return body


class App:
    def __init__(self, a):
        self.a, self.after = a, None
        self.cards = Cards(a.cards, a.facts) if a.cards else None
        self.store = Store(a.dir)
        self.seen = self.saved_seen = int(self.store.get("seen", 0))
        self.t_saved = self.t_extra = 0
        self.names, self.clients, self.senders = [], set(), set()
        self.extra, self.extra_mtime, self.shown_day = {}, None, day_of(time.time())
        self.changed, self.servers, self.tasks, self.port = None, [], [], a.port

    # ---- state
    def last_seen(self):
        if any(n != "server" for n in self.names):
            self.seen = int(time.time())
        return self.seen

    def snapshot(self, now=None):
        now = time.time() if now is None else now
        g, day = self.store.agg, day_of(now)
        t = g.total
        s = {"v": 2, "at": int(now * 1000), "seen": self.last_seen(), "pc": any(n != "server" for n in self.names),
             "server": "server" in self.names, "day": day,
             "total": {"tokens": sum(t), "in": t[0], "out": t[1], "cr": t[2], "cw": t[3], "msgs": g.msgs,
                       "tools": g.tools, "sessions": len(g.sessions)},
             "today": today_of(g, day), "hours": last_hours(g, now), "last": g.last}
        if self.extra:                       # commits and repositories are counted elsewhere, every 10 minutes
            s["total"].update(self.extra["total"])
            if self.extra["day"] == day:
                s["today"].update(self.extra["today"])
        return s

    def touch(self):
        if self.changed is not None:
            self.changed.set()

    def apply(self, rows):
        bad, changed = self.store.apply(rows)
        if changed:
            self.touch()
        return bad

    def read_extra(self):
        if not self.a.extra:
            return
        try:
            m = os.stat(self.a.extra).st_mtime_ns
            if m == self.extra_mtime:
                return
            with open(self.a.extra, encoding="utf-8") as f:
                d = json.load(f)
            extra = {"total": {k: int(d["total"][k]) for k in ("commits", "repos") if k in d["total"]},
                     "day": d["day"], "today": {k: int(d["today"][k]) for k in ("commits",) if k in d["today"]}}
        except (OSError, ValueError, TypeError, KeyError):
            return                       # keep the old numbers, try again later
        self.extra, self.extra_mtime = extra, m
        self.touch()

    def save_seen(self, force=False):
        seen = self.last_seen()
        if seen != self.saved_seen and (force or time.time() - self.t_saved >= 60):
            self.store.put("seen", seen)
            self.saved_seen, self.t_saved = seen, time.time()

    def publish(self, now=None):
        now = time.time() if now is None else now
        g, d = self.store.agg, self.a.publish
        os.makedirs(d, exist_ok=True)
        write_atomic(os.path.join(d, "live.json"), live_data(g, self.last_seen(), now))
        write_atomic(os.path.join(d, "series.json"), series_data(g, now))
        write_atomic(os.path.join(d, "tokens.json"), tokens_data(g, now))
        if self.a.after and (self.after is None or self.after.poll() is not None):       # the copy on GitHub, never two at once
            self.after = subprocess.Popen(self.a.after, shell=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # ---- senders
    async def sender(self, reader, writer):
        name, rows_in, bad_in = None, 0, 0

        async def answer(d):
            writer.write(dump(d).encode() + b"\n")
            await writer.drain()
        self.senders.add(writer)
        try:
            hello = json.loads(await asyncio.wait_for(reader.readline(), SILENT))
            n = hello["hello"]
            if not NAME.fullmatch(n):
                return
            name = n
            self.names.append(name)
            self.touch()
            print("connect", name, flush=True)
            await answer({"hello": name})
            while True:
                line = await asyncio.wait_for(reader.readline(), SILENT)
                if not line.endswith(b"\n"):
                    break
                d = json.loads(line)
                if "ping" in d:
                    await answer({"pong": 1})
                    continue
                b, rows = d["b"], d["rows"]
                if not is_int(b) or not isinstance(rows, list):
                    break
                if self.store.full(self.a.max_db_mb, self.a.min_free_mb):
                    await answer({"full": b})
                    continue
                bad = self.apply(rows)
                rows_in, bad_in = rows_in + len(rows), bad_in + bad
                await answer({"ok": b, "bad": bad})
        except (OSError, ValueError, KeyError, TypeError, RecursionError, sqlite3.Error, asyncio.TimeoutError) as e:
            print("sender error", name or "?", type(e).__name__, flush=True)     # never the content
        finally:
            self.senders.discard(writer)
            writer.close()
            if name is not None:
                self.last_seen()
                self.names.remove(name)
                self.touch()
                print("disconnect", name, "rows=%d bad=%d" % (rows_in, bad_in), flush=True)

    # ---- browsers
    def head(self, status, kind, extra=""):
        return ("HTTP/1.1 %s\r\nContent-Type: %s\r\nCache-Control: no-cache, no-store, max-age=0\r\nAccess-Control-Allow-Origin: %s\r\n"
                "Connection: close\r\n%s\r\n" % (status, kind, self.a.origin, extra)).encode()

    def event(self):
        return ("data: %s\n\n" % dump(self.snapshot())).encode()

    async def http(self, reader, writer):
        try:
            req = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 10)
            method, path = req.split(b"\r\n", 1)[0].decode("latin-1").split(" ")[:2]
            path, body_wanted = path.split("?")[0], method == "GET"
            status, body, kind, pic = "200 OK", b"", "application/json", self.cards and Cards.NAME.fullmatch(path)
            if method not in ("GET", "HEAD"):
                status = "405 Method Not Allowed"
            elif path == "/stream":
                if body_wanted and len(self.clients) >= self.a.max_clients:
                    status = "503 Service Unavailable"
                else:
                    writer.write(self.head("200 OK", "text/event-stream", "X-Accel-Buffering: no\r\n"))
                    if body_wanted:
                        writer.write(b"retry: 1000\n\n" + self.event())
                        self.clients.add(writer)
                        while await reader.read(1024):       # until the browser leaves or is dropped
                            pass
                    return
            elif path == "/now.json":
                body = dump(self.snapshot()).encode()
            elif pic:
                body = await asyncio.get_event_loop().run_in_executor(self.cards.one, self.cards.draw, pic, sum(self.store.agg.total))
                kind = "image/svg+xml; charset=utf-8"
            elif path == "/health":
                body = b'{"ok":true}'
            else:
                status = "404 Not Found"
            writer.write(self.head(status, kind, "Content-Length: %d\r\n" % len(body)))
            if body_wanted:
                writer.write(body)
            await writer.drain()
        except (OSError, ValueError, asyncio.TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
            pass
        except Exception as e:                   # a picture that cannot be drawn must not take the counters down
            print("http error", type(e).__name__, flush=True)
        finally:
            self.clients.discard(writer)
            writer.close()

    def send_all(self, data):
        """Never waits for a client: one that does not keep up is dropped."""
        for w in list(self.clients):
            if w.transport.is_closing() or w.transport.get_write_buffer_size() > SLOW_CLIENT:
                self.clients.discard(w)
                w.transport.abort()
            else:
                w.write(data)

    async def broadcast(self):
        while True:
            try:
                await asyncio.wait_for(self.changed.wait(), HEARTBEAT)
            except asyncio.TimeoutError:
                self.send_all(b"event: beat\ndata: 1\n\n")      # an event, so that the page can tell a dead line
                continue
            self.changed.clear()
            if self.clients:
                self.send_all(self.event())
                await asyncio.sleep(GAP)

    async def tick(self):
        next_publish = time.time() + 5
        while True:
            await asyncio.sleep(1)
            now = time.time()
            try:
                if day_of(now) != self.shown_day:
                    self.shown_day = day_of(now)
                    self.touch()
                if now - self.t_extra >= 5:
                    self.t_extra = now
                    self.read_extra()
                self.save_seen()
                if self.a.publish and now >= next_publish:
                    next_publish = now + PUBLISH
                    self.publish()
            except (OSError, sqlite3.Error) as e:
                print("tick error", type(e).__name__, flush=True)

    # ---- life
    async def start(self):
        self.changed = asyncio.Event()
        self.read_extra()
        web = await asyncio.start_server(self.http, "127.0.0.1", self.a.port, limit=HEADER)
        self.servers, self.port = [web], web.sockets[0].getsockname()[1]
        if self.a.sock:
            if os.path.exists(self.a.sock):
                os.unlink(self.a.sock)
            mask = os.umask(0o177)
            try:
                self.servers.append(await asyncio.start_unix_server(self.sender, self.a.sock, limit=LINE))
            finally:
                os.umask(mask)
            os.chmod(self.a.sock, 0o600)
        self.tasks = [asyncio.ensure_future(self.broadcast()), asyncio.ensure_future(self.tick())]

    async def stop(self):
        for t in self.tasks:
            t.cancel()
        for s in self.servers:
            s.close()
        self.save_seen(True)
        for w in list(self.clients) + list(self.senders):
            w.transport.abort()
        await asyncio.sleep(.05)             # let the handlers see the closed connections
        self.store.db.close()
        if self.a.sock and os.path.exists(self.a.sock):
            os.unlink(self.a.sock)

    async def serve(self):
        done = asyncio.Event()
        for s in (signal.SIGTERM, signal.SIGINT):
            try:
                asyncio.get_event_loop().add_signal_handler(s, done.set)
            except NotImplementedError:
                pass
        await self.start()
        await done.wait()
        await self.stop()


def arguments(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--dir", required=True)
    p.add_argument("--sock", required=True)
    p.add_argument("--port", type=int, default=8791)
    p.add_argument("--extra")
    p.add_argument("--publish")
    p.add_argument("--after", help="command to run after each --publish")
    p.add_argument("--cards", help="checkout of this repository: also serve the README counter pictures")
    p.add_argument("--facts", help="sayac.json with the fixed figures of the picture")
    p.add_argument("--origin", default="https://lindamosep.github.io")
    p.add_argument("--max-clients", type=int, default=400)
    p.add_argument("--max-db-mb", type=int, default=300)
    p.add_argument("--min-free-mb", type=int, default=1024)
    return p.parse_args(argv)


if __name__ == "__main__":
    asyncio.run(App(arguments()).serve())
