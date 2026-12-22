"""Draws every poster: python3 scripts/build.py [--data data] [--out assets] [--at SECONDS]

Data posters get four files (dark/light, wide/narrow), the 3D ones two (wide/narrow); the READMEs pick one
with <picture>. English goes to assets/, the other languages to assets/tr/, de/, es/ and fr/.
--at bakes one moment of the animation into the still frame (used for checks)."""
import json, argparse, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import posters, stage, studio
from facts import load
from studio import DARK, LIGHT, Poster, esc

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="data")
ap.add_argument("--out", default="assets")
ap.add_argument("--at", type=float)
ap.add_argument("--readme", action="store_true")
ap.add_argument("--light", action="store_true", help="leave the big 3D posters as they are, they would add megabytes to every commit")
ap.add_argument("--lang", default=",".join(studio.LANGS))
a = ap.parse_args()
Poster.t = a.at
alts = {}


def write(folder, name, P):
    with open(os.path.join(folder, name + ".svg"), "w", encoding="utf-8") as f:
        f.write(P.svg())


os.makedirs(a.out, exist_ok=True)
for code in studio.LANGS:  # the row of language keys, the same files for every README
    for on in (0, 1):
        write(a.out, f"lang-{code}{'-on' if on else ''}", stage.lang_key(code, on))

for lang in a.lang.split(","):
    studio.LANG = lang
    F = load(a.data)
    out = a.out if lang == "en" else os.path.join(a.out, lang)
    os.makedirs(out, exist_ok=True)
    for name, fn in posters.CARDS.items():
        for th in (DARK, LIGHT):
            for nw in (0, 1):
                P = fn(F, th, nw)
                alts[lang, name] = P.title
                write(out, f"{name}-{th['name']}{'-narrow' if nw else ''}", P)
    if not a.light:
        for name, fn in stage.CAST.items():
            for nw in (0, 1):
                P = fn(F, nw)
                alts[lang, name] = P.title
                write(out, name + ("-narrow" if nw else ""), P)
        for name, fn in stage.SOLOS.items():
            P = fn(F)
            alts[lang, name] = P.title
            write(out, name, P)
    if studio.MISSING:
        print(f"{lang}: still in English, add to words.py: {sorted(studio.MISSING)}")
        studio.MISSING.clear()
    md = "README.md" if lang == "en" else f"README.{lang}.md"
    if a.readme and os.path.exists(md):  # keep the alt texts in step with the numbers
        s = open(md, encoding="utf-8").read()
        for (l, name), t in alts.items():
            if l == lang:
                s = re.sub(rf'(<img [^>]*?/{name}(?:-dark)?\.svg"[^>]*? alt=")[^"]*', lambda m: m.group(1) + esc(t), s)
        open(md, "w", encoding="utf-8").write(s)
    print(f"{lang}: {len(os.listdir(out))} files in {out}, data up to {F['days'][-1]}")

if a.readme:  # the 3D page reads its figures from here
    J = F["J"]
    now = dict(years=F["years"], months=F["months_more"], peak=F["peak"], tokens=F["tokens"], cached=round(F["cached"] * 100), date=F["updated"],
               commits=J["code"]["commits"], added=J["code"]["added"], msgs=J["ai"]["total"]["msgs"], tools=J["ai"]["total"]["tools"], repos=J["github"]["repos"]["own"],
               rating=F["rating"], reviews=F["reviews"], five=F["five"], fvdate=J["fiverr"]["public"]["read_on"], writer=J["links"].get("writer", ""), orders=F["orders"],
               **{k: v for k, v in json.load(open(os.path.join(a.data, "dates.json"))).items() if not k.endswith("_source")})
    json.dump(now, open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "now.json"), "w", encoding="utf-8"), indent=1)
