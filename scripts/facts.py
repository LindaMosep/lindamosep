"""Reads the data files once and returns every number the posters show.

data/ai.json      hand-typed messages, tool calls, sessions (counts only, written by ai_usage.py on the PC)
data/tokens.json  token counts per tool and day (PC)
data/code.json    commits and lines from the git history of all machines (code_lines.py on the PC)
data/github.json  repositories and languages (repo_facts.py, from collect.py in GitHub Actions)
data/fiverr.json  owner-stated Fiverr figures (`override`) and what the public page shows (`public`)
"""
import datetime, json, os
import studio
from studio import T

HAIR_SET = "2026-12-21"  # the 3D hair was modelled from the 30 days that end here

MONTHS = dict(en="Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
              tr="Oca Şub Mar Nis May Haz Tem Ağu Eyl Eki Kas Ara".split(),
              de="Jan Feb Mär Apr Mai Jun Jul Aug Sep Okt Nov Dez".split(),
              es="ene feb mar abr may jun jul ago sep oct nov dic".split(),
              fr="janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.".split())
THOUSAND = dict(en=",", tr=".", de=".", es=".", fr="\u00a0")
SIZES = dict(tr=(" Mr", " Mn", " Bin"), de=(" Mrd.", " Mio.", " Tsd."), es=(None, " M", " mil"), fr=(" Md", " M", " k"))


HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def mon(i):
    return MONTHS[studio.LANG][i - 1]


def num(v):
    return f"{v:,.0f}".replace(",", THOUSAND[studio.LANG])


def short(v, d=1):
    v = float(v)
    if studio.LANG != "en":
        for lim, div, suf in zip((999.5e6, 999.5e3, 9999.5), (1e9, 1e6, 1e3), SIZES[studio.LANG]):
            if v >= lim:
                if suf is None:  # Spanish counts in millions here: 36.100 M
                    return num(round(v / 1e8) * 100) + " M"
                x = v / div
                return (f"{x:.0f}" if x >= 100 else f"{x:.{d}f}").replace(".", ",") + suf
        return num(v)
    for lim, div, suf in ((999.5e6, 1e9, "B"), (999.5e3, 1e6, "M"), (9999.5, 1e3, "K")):
        if v >= lim:
            x = v / div
            return (f"{x:.0f}" if x >= 100 else f"{x:.{d}f}") + suf
    return f"{v:,.0f}"


def day(iso, year=False):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day}{'.' if studio.LANG == 'de' else ''} {mon(d.month)}" + (f" {d.year}" if year else "")


def load(folder):
    J = {k: json.load(open(os.path.join(folder, k + ".json"), encoding="utf-8"))
         for k in ("ai", "tokens", "code", "github", "fiverr", "projects", "skills", "links")}
    ai, tk, code = J["ai"], J["tokens"], J["code"]
    F = dict(J=J)
    F["repos"] = json.load(open(os.path.join(HERE, "docs", "projects.json"), encoding="utf-8"))   # from repo_list.py
    tot = ai["total"]
    F["hours"] = ai["hours30"]
    F["peak_hour"] = max(range(24), key=lambda h: ai["hours30"][h])
    F["low_hour"] = min(range(24), key=lambda h: ai["hours30"][h])
    F["tz"] = ai["tz"]
    F["hair_day"] = day(HAIR_SET, True)
    F["tools_per_msg"] = round(tot["tools_per_msg"])
    F["lines_per_msg"] = round(tot["ai_lines"] / tot["msgs"])
    F["out_per_msg"] = tot["out_per_msg"]
    F["chars_per_msg"] = tot["chars_per_msg"]
    F["since"] = day(ai["first_day"], True)
    par = ai["parallel"]
    F["peak"], F["avg_sessions"] = par["peak_concurrent30"], round(par["avg_sessions_per_day30"])
    F["max_day"], F["sub30"], F["sub"] = par["max_sessions_day30"], par["subagents30"], par["subagents_total"]
    F["ai_streak"], F["code_streak"] = ai["streak"]["best"], code["longest_streak"]

    t = tk["total"]
    F["tokens"] = sum(t.values())
    F["tokens30"] = sum(tk["last30"].values())
    F["cached"] = t["cr"] / F["tokens"]
    F["months"] = [(k, v) for k, v in sorted(tk["by_month"].items())]
    td = {}
    for src in tk["daily"].values():
        for d, v in src.items():
            td[d] = td.get(d, 0) + sum(v)

    # One shared 30-day window that ends on the last day every source covers.
    end = min(max(ai["daily"]), max(code["daily"]), max(td))
    e = datetime.date.fromisoformat(end)
    first = max(min(ai["daily"]), min(code["daily"]), (e - datetime.timedelta(days=29)).isoformat())
    s = datetime.date.fromisoformat(first)
    D = [(s + datetime.timedelta(days=i)).isoformat() for i in range((e - s).days + 1)]
    F["days"] = D
    a = lambda i: [ai["daily"].get(d, [0] * 5)[i] for d in D]
    c = lambda i: [code["daily"].get(d, [0] * 3)[i] for d in D]
    F["rows"] = [
        dict(label=T("commits", "commit"), total=code["commits"], series=c(0)),
        dict(label=T("lines of code added", "eklenen kod satırı"), total=code["added"], series=c(1)),
        dict(label=T("messages typed to AI", "yapay zekâya yazılan mesaj"), total=tot["msgs"], series=a(0)),
        dict(label=T("tool calls by agents", "ajanların araç çağrısı"), total=tot["tools"], series=a(3)),
        dict(label=T("lines written by Claude Code", "Claude Code'un yazdığı satır"), total=tot["ai_lines"], series=a(4)),
        dict(label=T("tokens processed", "işlenen token"), total=F["tokens"], series=[td.get(d, 0) for d in D]),
    ]
    for r in F["rows"]:
        r["sum"] = sum(r["series"])
        r["best"] = max(range(len(D)), key=lambda i: r["series"][i])
    F["langs"] = J["github"]["languages"]
    F["code_first"] = day(code["first"], True)
    f0, f1 = datetime.date.fromisoformat(code["first"]), datetime.date.fromisoformat(code["last"])
    F["years"], F["months_more"] = divmod((f1.year - f0.year) * 12 + f1.month - f0.month - (f1.day < f0.day), 12)
    o = J["fiverr"].get("override") or {}
    pub = J["fiverr"]["public"]
    F["orders"] = str(o["orders_completed"])
    F["rating"], F["reviews"], F["five"], F["fv_day"] = pub["rating"], pub["reviews"], pub["stars"]["5"], day(pub["read_on"], True)
    F["updated"] = max(ai["generated"], tk["generated"], code["generated"])
    return F
