"""collect.py output -> data/github.json: python3 scripts/repo_facts.py raw.json [data/github.json]

Only totals leave this script. Repository names, descriptions and per-repo numbers are never written."""
import collections, json, sys

BYTES_PER_LINE = 38
raw = json.load(open(sys.argv[1], encoding="utf-8"))
out = sys.argv[2] if len(sys.argv) > 2 else "data/github.json"
own = [r for r in raw["repos"] if not r.get("fork")]
lang = collections.Counter()
for r in own:
    lang.update(r.get("langs") or {})
total = sum(lang.values())
if not own or not total:
    sys.exit("no repositories or languages in the input, keeping the last data")
private = sum(1 for r in own if r["private"])
if not private:
    sys.exit("no private repositories visible (is GH_TOKEN set?), keeping the last data")
d = dict(
    generated=raw["generated"][:10],
    repos=dict(own=len(own), public=len(own) - private, private=private),
    languages=[dict(name=k, pct=round(100 * v / total, 1), lines=round(v / BYTES_PER_LINE, -2)) for k, v in lang.most_common(8)],
)
for l in d["languages"]:
    l["lines"] = int(l["lines"])
with open(out, "w", encoding="utf-8") as f:
    json.dump(d, f, indent=1)
print(f"{len(own)} repositories, {len(d['languages'])} languages")
