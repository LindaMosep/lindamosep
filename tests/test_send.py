"""The log reader: every row once, whatever happens to the file."""
import json, os, sys, tempfile, time, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stream"))
import send


def answer(i, out=5, **k):
    return json.dumps({"type": "assistant", "uuid": "x%d" % i, "timestamp": "2026-12-20T10:00:00Z", "message": dict(
        {"id": "m%d" % i, "model": "claude-opus-5-6", "usage": {"input_tokens": 1, "output_tokens": out}, "content": [{"type": "tool_use", "id": "t%d" % i}]}, **k)}) + "\n"


class Reader(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.home = self.d.name.replace("\\", "/")
        os.makedirs(self.home + "/.claude/projects/p")
        self.f = self.home + "/.claude/projects/p/s.jsonl"
        self.logs = send.Logs([self.home], self.home + "/state.json")
        self.got = {}

    def tearDown(self):
        self.d.cleanup()

    def put(self, text, mode="a"):
        with open(self.f, mode, encoding="utf-8", newline="\n") as f:
            f.write(text)

    def step(self, accept=True):
        self.logs.t_walk = 0
        n = 0
        for rows, p, end in self.logs.news():
            n += len(rows)
            if accept:
                for r in rows:
                    if r[0] == "a":
                        self.got[r[1]] = max(self.got.get(r[1], 0), sum(r[5:9]))
                self.logs.pos[p] = end
                self.logs.dirty = True
        return n

    def test_only_new_and_only_whole_lines(self):
        self.put(answer(1))
        self.assertEqual(self.step(), 2)
        self.assertEqual(self.step(), 0)
        half = answer(2)
        self.put(half[:40])
        self.assertEqual(self.step(), 0)
        self.put(half[40:] + answer(3))
        self.assertEqual(self.step(), 4)
        self.assertEqual(sum(self.got.values()), 18)

    def test_not_accepted_is_read_again_also_after_a_restart(self):
        self.put(answer(1))
        self.assertEqual(self.step(accept=False), 2)
        self.assertEqual(self.step(), 2)
        self.logs.save(True)
        self.logs = send.Logs([self.home], self.home + "/state.json")
        self.assertEqual(self.step(), 0)
        self.put(answer(2))
        self.assertEqual(self.step(), 2)

    def test_state_of_the_first_version_goes_on(self):
        self.put(answer(1))
        self.step()
        self.logs.pos = {p: v[:2] for p, v in self.logs.pos.items()}
        self.put(answer(2))
        self.assertEqual(self.step(), 2)
        self.assertEqual([len(v) for v in self.logs.pos.values()], [3])
        self.logs.pos = {p: v[:2] for p, v in self.logs.pos.items()}
        self.assertEqual(self.step(), 0)                # nothing new, but the entry is completed
        self.assertEqual([len(v) for v in self.logs.pos.values()], [3])
        self.logs.pos = {p: v[:2] for p, v in self.logs.pos.items()}
        self.put(answer(3) + answer(4), "w")            # another content of the same size
        self.assertEqual(self.step(), 4)
        self.assertEqual(len(self.got), 4)

    def test_each_file_is_handed_out_once_until_it_is_accepted(self):
        self.put(answer(1))
        self.step()
        self.logs.pos = {p: v[:2] for p, v in self.logs.pos.items()}
        news = self.logs.news()
        self.assertEqual(next(news)[0], [])
        self.assertIsNone(next(news, None))             # the same entry again and again would hold back every other file

    def test_replaced_and_rewritten_files(self):
        self.put("".join(answer(i) for i in range(5)))
        self.step()
        with open(self.f + ".new", "w", newline="\n") as f:
            f.write("".join(answer(i) for i in (7, 8, 0, 3, 4)))
        os.replace(self.f + ".new", self.f)
        self.step()
        self.assertEqual(len(self.got), 7)
        self.put(answer(9), "w")                       # shorter than before
        self.step()
        self.assertEqual(len(self.got), 8)

    def test_daily_reread_finds_what_was_missed(self):
        self.put("".join(answer(i) for i in range(5)))
        os.utime(self.f)
        self.step()
        with open(self.f, "r+", newline="\n") as f:     # same file, same size, same end, one row changed
            f.write(answer(6))
        self.assertEqual(self.step(), 0)
        self.logs.t_day -= 90000
        self.logs.again()
        self.logs.again()
        self.step()
        self.assertEqual(len(self.got), 6)

    def test_private_text_never_leaves(self):
        self.put(json.dumps({"type": "user", "uuid": "u1", "timestamp": "2026-12-20T10:00:00Z", "message": {"content": "secret words"}}) + "\n" + answer(1))
        rows = [r for rs, _, _ in self.logs.news() for r in rs]
        self.assertEqual(sorted(r[0] for r in rows), ["a", "t", "u"])
        self.assertNotIn("secret", json.dumps(rows))
        self.assertNotIn("s.jsonl", json.dumps(rows))


if __name__ == "__main__":
    unittest.main()
