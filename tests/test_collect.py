import asyncio, json, os, shutil, socket, sqlite3, sys, tempfile, time, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stream"))
import collect as C

NOW = int(time.time()) - 10


def k(n):
    return "%016x" % n


def answer(n, i=1, o=2, cr=3, cw=4, ts=NOW, src="Claude", ses=k(99)):
    return ["a", k(n), src, "opus", ts, i, o, cr, cw, ses]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.open = []

    def tearDown(self):
        for db in self.open:
            db.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def store(self):
        s = C.Store(os.path.join(self.tmp, "data"))
        self.open.append(s.db)
        return s

    def app(self, sock="", **kw):
        a = C.arguments(["--dir", os.path.join(self.tmp, "data"), "--sock", sock, "--port", "0", "--min-free-mb", "0",
                         "--publish", os.path.join(self.tmp, "pub")])
        for name, v in kw.items():
            setattr(a, name, v)
        app = C.App(a)
        self.open.append(app.store.db)
        return app


def state(agg):
    return (agg.total, agg.msgs, agg.tools, agg.sessions, agg.daily, agg.day, agg.hour)


class StoreTest(Base):
    def test_same_row_twice(self):
        s = self.store()
        rows = [answer(1), ["u", k(2), NOW], ["t", k(3), NOW]]
        self.assertEqual(s.apply(rows + rows), (0, True))
        self.assertEqual(s.apply(rows), (0, False))
        self.assertEqual((s.agg.total, s.agg.msgs, s.agg.tools, len(s.agg.sessions)), ([1, 2, 3, 4], 1, 1, 1))
        self.assertEqual(C.today_of(s.agg, C.day_of(NOW)), C.quad(10, 1, 1, 1))

    def test_growing_answer_keeps_first_identity(self):
        s = self.store()
        s.apply([answer(1, 5, 1, 0, 0)])
        s.apply([answer(1, 3, 9, 0, 2, ts=NOW - 90000, src="Codex", ses=k(7))])
        self.assertEqual(s.agg.total, [5, 9, 0, 2])
        self.assertEqual(s.agg.daily, {"Claude": {C.day_of(NOW): [5, 9, 0, 2]}})
        self.assertEqual(s.agg.sessions, {k(99)})

    def test_restart_gives_identical_totals(self):
        s = self.store()
        s.apply([answer(1), answer(2, ts=NOW - 100000, ses=k(5)), answer(3, src="Gemini", ses=""), ["u", k(1), NOW], ["t", k(1), NOW - 7200]])
        s.apply([answer(1, 50)])
        self.assertEqual(state(self.store().agg), state(s.agg))

    def test_bad_rows_counted_and_skipped(self):
        s = self.store()
        bad = [answer(1, -1), answer(1, True), answer(1, 2000000001), answer(1, 1.5), answer(1, ts=int(time.time()) + 900),
               answer(1, ts=1000), answer(1, src="Other"), answer(1, ses="x"), ["u", "zz", NOW], ["u", k(1) + "\n", NOW],
               ["x", k(1), NOW], ["t", k(1)], [], None, "a", {"a": 1}, [["a"], k(1), NOW]]
        self.assertEqual(s.apply(bad + [answer(2)]), (len(bad), True))
        self.assertEqual(s.agg.total, [1, 2, 3, 4])

    def test_600k_rows_load_fast(self):
        s = self.store()
        s.db.execute("begin")
        s.db.executemany("insert into a values(?,1,2,3,4,?,'Claude','opus',?)",
                         ((n.to_bytes(8, "big"), NOW - n * 5, k(n // 100)) for n in range(600000)))
        s.db.execute("commit")
        t = time.process_time()
        self.assertEqual(sum(self.store().agg.total), 6000000)
        self.assertLess(time.process_time() - t, 5)


class PublishTest(Base):
    def test_midnight_changes_today(self):
        app = self.app()
        mid = NOW // 86400 * 86400
        app.apply([answer(1, ts=mid - 1), ["u", k(1), mid - 1]])
        self.assertEqual(app.snapshot(mid - 1)["today"], C.quad(10, 1, 0, 1))
        after = app.snapshot(mid)
        self.assertEqual((after["today"], after["day"]), (C.quad(0, 0, 0, 0), C.day_of(mid)))
        self.assertEqual(after["total"]["tokens"], 10)

    def test_files(self):
        app = self.app()
        app.apply([answer(n, ts=NOW - n * 3600, ses=k(n)) for n in range(5)] + [answer(10, src="Codex", ses="", ts=NOW - 40 * 86400)])
        app.publish(NOW)
        app.publish(NOW)
        out = {}
        for name in ("live", "series", "tokens"):
            with open(os.path.join(self.tmp, "pub", name + ".json"), encoding="utf-8") as f:
                out[name] = json.load(f)
        live, series, tokens = out["live"], out["series"], out["tokens"]
        self.assertEqual((live["at"], live["full"]), (NOW, NOW))       # no sender yet: now
        self.assertEqual(live["total"], C.quad(60, 0, 0, 5))
        self.assertEqual(len(live["hours"]), 3)
        self.assertEqual(len(series["hours"]), 744)
        self.assertEqual(series["h0"], NOW // 3600 * 3600 - 743 * 3600)
        self.assertEqual(series["hours"][-1], [10, 0, 0, 1])
        self.assertEqual(sum(v[0] for v in series["days"].values()), 50)
        self.assertEqual(sum(tokens["total"].values()), 60)
        self.assertEqual(sum(tokens["last30"].values()), 50)
        self.assertEqual(tokens["by_source"], {"Claude": 50, "Codex": 10})
        self.assertEqual(sum(tokens["by_month"].values()), 60)
        self.assertEqual(sorted(os.listdir(os.path.join(self.tmp, "pub"))), ["live.json", "series.json", "tokens.json"])


class Writer:
    """Stands for a sender's connection: notes what another reader of the database sees when each answer leaves."""

    def __init__(self, db):
        self.db, self.got = db, []

    def write(self, b):
        c = sqlite3.connect(self.db)
        self.got.append((json.loads(b), c.execute("select count(*) from a").fetchone()[0]))
        c.close()

    async def drain(self):
        pass

    def close(self):
        pass


class SenderTest(Base):
    def talk(self, app, *messages):
        async def go():
            r = asyncio.StreamReader()
            for m in messages:
                r.feed_data(json.dumps(m).encode() + b"\n")
            r.feed_eof()
            w = Writer(app.store.path)
            await app.sender(r, w)
            return w.got
        with mock.patch("builtins.print"):
            return asyncio.run(go())

    def test_ack_only_after_commit(self):
        app = self.app()
        got = self.talk(app, {"hello": "pc"}, {"b": 1, "rows": [answer(1), ["x"]]}, {"ping": 1})
        self.assertEqual(got, [({"hello": "pc"}, 0), ({"ok": 1, "bad": 1}, 1), ({"pong": 1}, 1)])
        self.assertEqual(app.names, [])
        self.assertGreaterEqual(app.seen, NOW)

    def test_full_stores_nothing(self):
        got = self.talk(self.app(max_db_mb=0), {"hello": "pc"}, {"b": 3, "rows": [answer(1)]})
        self.assertEqual(got[1], ({"full": 3}, 0))

    def test_bad_name(self):
        self.assertEqual(self.talk(self.app(), {"hello": "No Name"}), [])


async def get(port, path):
    r, w = await asyncio.open_connection("127.0.0.1", port)
    w.write(b"GET %s HTTP/1.1\r\nHost: x\r\n\r\n" % path.encode())
    head = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 5)
    return r, w, head


async def event(r):
    while True:
        block = await asyncio.wait_for(r.readuntil(b"\n\n"), 5)
        if block.startswith(b"data: "):
            return json.loads(block[6:])


class HttpTest(Base):
    def test_sse_change_and_client_limit(self):
        app = self.app(sock=None, max_clients=1)

        async def go():
            await app.start()
            r, w, head = await get(app.port, "/stream")
            self.assertIn(b"text/event-stream", head)
            self.assertEqual((await event(r))["total"]["tokens"], 0)
            _, w2, head = await get(app.port, "/stream")
            self.assertIn(b" 503 ", head)
            t = time.time()
            app.apply([answer(1)])
            self.assertEqual((await event(r))["total"]["tokens"], 10)
            self.assertLess(time.time() - t, 3)      # a busy machine; the real delay is measured on the live page
            _, w3, head = await get(app.port, "/nothing")
            self.assertIn(b" 404 ", head)
            for x in (w, w2, w3):
                x.close()
            await app.stop()
        asyncio.run(go())


@unittest.skipUnless(hasattr(socket, "AF_UNIX") and os.name != "nt", "needs UNIX sockets")
class EndToEndTest(Base):
    def test_socket_to_browser(self):
        app = self.app(sock=os.path.join(self.tmp, "s"))

        async def go():
            await app.start()
            self.assertEqual(os.stat(app.a.sock).st_mode & 0o777, 0o600)
            r, w, _ = await get(app.port, "/stream")
            await event(r)
            sr, sw = await asyncio.open_unix_connection(app.a.sock)

            async def ask(d):
                sw.write(json.dumps(d).encode() + b"\n")
                return json.loads(await asyncio.wait_for(sr.readline(), 5))
            self.assertEqual(await ask({"hello": "server"}), {"hello": "server"})
            self.assertEqual(await ask({"b": 1, "rows": [answer(1)]}), {"ok": 1, "bad": 0})
            while (await event(r))["total"]["tokens"] != 10:
                pass
            r2, w2, _ = await get(app.port, "/now.json")
            now = json.loads(await r2.read())
            self.assertEqual((now["total"]["tokens"], now["server"], now["pc"], now["seen"]), (10, True, False, 0))
            for x in (w, w2, sw):
                x.close()
            await app.stop()
        with mock.patch("builtins.print"):
            asyncio.run(go())


if __name__ == "__main__":
    unittest.main()
