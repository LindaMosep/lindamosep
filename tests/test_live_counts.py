"""python -m unittest discover tests"""
import json, os, sys, tempfile, time, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import ai_usage as au
import live_counts as lc


def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(t))


def user(i, t, text="hello"):
    return json.dumps({"type": "user", "uuid": i, "timestamp": iso(t), "message": {"content": text}, "promptSource": "typed"}) + "\n"


def answer(i, t, tok=(1, 2, 3, 4), tools=()):
    return json.dumps({"type": "assistant", "uuid": "r" + i, "requestId": "q", "timestamp": iso(t), "message": {
        "id": i, "model": "claude-opus-5-6", "content": [{"type": "tool_use", "id": x, "name": "Bash", "input": {}} for x in tools],
        "usage": dict(zip(("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"), tok))}}) + "\n"


class LiveCounts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "projects")
        os.makedirs(self.root + "/a")
        au.CACHE = os.path.join(self.tmp.name, "cache.json.gz")
        self.now = time.time()

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, name, *rows):
        p = os.path.join(self.root, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "a", encoding="utf-8", newline="") as f:
            f.write("".join(rows))

    def scan(self):
        return au.scan_roots([self.root])

    def full(self):
        """What a full scan says right now, in the shape of quick()."""
        return lc.quick(lc.base(self.scan(), self.now), self.now)

    def same(self, b):
        q, f = lc.quick(b, self.now), self.full()
        for k in ("total", "today", "hours"):
            self.assertEqual(q[k], f[k], k)
        return q

    def test_appended_rows_equal_a_full_scan(self):
        t = self.now
        self.put("a/s1.jsonl", user("u1", t - 300), answer("m1", t - 290, tools=["t1"]))
        b = lc.base(self.scan(), t)
        self.put("a/s1.jsonl", answer("m1", t - 289, (1, 9, 3, 4), ["t2"]), user("u2", t - 5), answer("m2", t - 4, tools=["t3", "t4"]))
        q = self.same(b)
        self.assertEqual(q["total"], {"tokens": 17 + 10, "msgs": 2, "tools": 4, "sessions": 1})

    def test_new_session_and_new_folder_are_found(self):
        t = self.now
        self.put("a/s1.jsonl", user("u1", t - 300), answer("m1", t - 290))
        b = lc.base(self.scan(), t)
        self.put("a/s2.jsonl", user("u2", t - 9), answer("m2", t - 8))
        self.put("b/s3.jsonl", user("u3", t - 9), answer("m3", t - 8))
        self.put("a/s1/subagents/agent-x.jsonl", user("u4", t - 9), answer("m4", t - 8))
        q = self.same(b)
        self.assertEqual((q["total"]["sessions"], q["total"]["msgs"]), (3, 3))   # a subagent is not a session, its prompt is not typed

    def test_history_copied_into_a_resumed_session_is_not_counted_again(self):
        t = self.now
        old = [user("u1", t - 90000), answer("m1", t - 89990)]
        self.put("a/s1.jsonl", *old)
        b = lc.base(self.scan(), t)
        self.put("a/s9.jsonl", *old, user("u2", t - 3), answer("m2", t - 2))
        q = lc.quick(b, t)
        self.assertEqual((q["total"]["msgs"], q["total"]["tokens"]), (2, 20))

    def test_row_cut_in_half_by_the_scan(self):
        t = self.now
        row = answer("m2", t - 8, tools=["t1"])
        self.put("a/s1.jsonl", user("u1", t - 300), row[:60])
        b = lc.base(self.scan(), t)
        self.put("a/s1.jsonl", row[60:])
        self.assertEqual(self.same(b)["total"]["tools"], 1)

    def test_scan_stops_where_the_size_was_read(self):
        t = self.now
        self.put("a/s1.jsonl", answer("m1", t - 9, tools=["t1"]))
        p = os.path.join(self.root, "a/s1.jsonl")
        size = os.path.getsize(p)
        self.put("a/s1.jsonl", answer("m2", t - 8))
        self.assertEqual(len(au.scan_file(p, size)["asst"]), 1)

    def test_tool_call_repeated_in_a_later_row_counts_once(self):
        t = self.now
        self.put("a/s1.jsonl", answer("m1", t - 9, tools=["t1"]))
        b = lc.base(self.scan(), t)
        self.put("a/s1.jsonl", answer("m1", t - 8, tools=["t1", "t2"]))
        self.assertEqual(self.same(b)["total"]["tools"], 2)

    def test_nothing_new_changes_nothing(self):
        self.put("a/s1.jsonl", user("u1", self.now - 300), answer("m1", self.now - 290))
        b = lc.base(self.scan(), self.now)
        self.assertEqual(lc.quick(b, self.now)["total"], lc.quick(b, self.now + 60)["total"])

    def test_midnight_starts_a_new_day(self):
        self.put("a/s1.jsonl", user("u1", self.now - 30), answer("m1", self.now - 20))
        b = lc.base(self.scan(), self.now)
        q = lc.quick(b, self.now + 86400)
        self.assertEqual(q["today"], {"tokens": 0, "msgs": 0, "tools": 0, "sessions": 0})
        self.assertEqual(q["total"]["msgs"], 1)

    def test_series_adds_up_and_holds_only_numbers(self):
        t = self.now
        self.put("secret-customer/s1.jsonl", user("u1", t - 300, "very secret words"), answer("m1", t - 290, tools=["t1"]))
        f = self.scan()
        s = lc.series(f, t)
        self.assertEqual([sum(v[i] for v in s["days"].values()) for i in range(3)], [10, 1, 1])
        self.assertEqual([sum(v[i] for v in s["hours"]) for i in range(3)], [10, 1, 1])
        text = json.dumps(s) + json.dumps(lc.quick(lc.base(f, t), t))
        for w in ("secret", "s1", "jsonl", "m1", "u1"):
            self.assertNotIn(w, text)


if __name__ == "__main__":
    unittest.main()
