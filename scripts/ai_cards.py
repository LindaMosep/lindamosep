#!/usr/bin/env python3
"""Render the AI cards: assets/tokens.svg (from data/tokens.json) and assets/ai.svg (from data/ai.json).

Rules (same as cardkit): literal colours (no var(), librsvg ignores it), no filters, no SMIL, no JS.
Every keyframe only has a `from` step with fill `backwards`, so static renderers and reduced-motion
users see the finished card. Light/dark follow prefers-color-scheme; reduced motion keeps a short fade.

Usage: ai_cards.py [--tokens data/tokens.json] [--ai data/ai.json] [--out assets]
"""
import argparse, datetime as dt, html, json, os

E = html.escape
EASE = "cubic-bezier(.23,1,.32,1)"
W = 800

DARK = dict(bg="#0b0d10", line="#232a33", tile="#12161b", fg="#f2f5f8", mut="#9aa5b3", dim="#2a323c",
            acc="#3fd0ff", a2="#8fe3ff", a3="#5b7c8f", a4="#c7d0da", a5="#6b7684", a6="#a78bfa")
LIGHT = dict(bg="#ffffff", line="#e2e7ed", tile="#f6f8fa", fg="#0f1419", mut="#5a6472", dim="#e7ecf1",
             acc="#0a8cc4", a2="#58b6dd", a3="#7f97a6", a4="#3c4652", a5="#a3adb8", a6="#7c5cd6")
ROLES = ("bg", "line", "tile", "fg", "mut", "dim", "acc", "a2", "a3", "a4", "a5", "a6")


def fmt(n, d=1):
    n = float(n)
    for div, s in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "k")):
        if abs(n) >= div:
            v = n / div
            return f"{v:.{0 if v >= 100 else d}f}{s}"
    return f"{n:.0f}"


def pct(x):
    return f"{x * 100:.0f}%" if x >= .1 or x == 0 else f"{x * 100:.1f}%"


def style():
    def rules(p):
        out = []
        for r in ROLES:
            out.append(f".f-{r}{{fill:{p[r]}}}.s-{r}{{stroke:{p[r]}}}")
        return "".join(out)
    return (
        "<style>"
        "text{font-family:'Segoe UI',Inter,system-ui,-apple-system,'Helvetica Neue',Arial,sans-serif;"
        "font-variant-numeric:tabular-nums}"
        + rules(DARK) +
        "@media(prefers-color-scheme:light){" + rules(LIGHT) + "}"
        f".in{{animation:rise .7s {EASE} backwards}}"
        "@keyframes rise{from{opacity:0;transform:translateY(6px)}}"
        f".bar{{transform-box:fill-box;transform-origin:50% 100%;animation:grow .8s {EASE} backwards}}"
        "@keyframes grow{from{transform:scaleY(.04)}}"
        f".hbar{{transform-box:fill-box;transform-origin:0 50%;animation:grow-x .9s {EASE} backwards}}"
        "@keyframes grow-x{from{transform:scaleX(.02)}}"
        ".cell{animation:fade .5s ease-out backwards}"
        ".pulse{animation:pulse 2.4s ease-in-out 1.5s infinite}"
        "@keyframes pulse{50%{opacity:.25}}"
        "@keyframes fade{from{opacity:0}}"
        "@media(prefers-reduced-motion:reduce){.in,.bar,.hbar,.cell{animation:fade .25s ease-out backwards!important}.pulse{animation:none}}"
        "</style>"
    )


def d(ms):
    return f' style="animation-delay:{ms}ms"'


def frame(h, title, sub, label):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" '
            f'aria-label="{E(label)}">', style(),
            f'<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="14" class="f-bg s-line"/>',
            f'<g class="in"><text x="28" y="40" font-size="19" font-weight="650" class="f-fg">{E(title)}</text>',
            f'<text x="28" y="60" font-size="12" class="f-mut">{E(sub)}</text></g>',
            # hint that the card links to the interactive page (README wraps the image in a link)
            f'<g class="in"{d(900)}><rect x="{W - 150}" y="22" width="122" height="26" rx="13" class="f-tile s-line"/>'
            f'<circle cx="{W - 134}" cy="35" r="3.5" class="f-acc pulse"/>'
            f'<text x="{W - 122}" y="39.5" font-size="12" font-weight="600" class="f-fg">Explore live \u2197</text></g>']


def tile(x, y, w, h, label, value, note, delay, accent=False):
    return (f'<g class="in"{d(delay)}><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" class="f-tile s-line"/>'
            f'<text x="{x + 14}" y="{y + 21}" font-size="11" font-weight="600" letter-spacing=".04em" class="f-mut">{E(label.upper())}</text>'
            f'<text x="{x + 14}" y="{y + 53}" font-size="26" font-weight="700" class="{"f-acc" if accent else "f-fg"}">{E(value)}</text>'
            f'<text x="{x + 14}" y="{y + 73}" font-size="11" class="f-mut">{E(note)}</text></g>')


def tiles(y, items, h=86, x0=28, gap=12):
    w = (W - 2 * x0 - gap * (len(items) - 1)) / len(items)
    return [tile(round(x0 + i * (w + gap), 1), y, round(w, 1), h, *it, 80 + i * 60, accent=(i == 0))
            for i, it in enumerate(items)]


def axis(x0, x1, y0, ch, top, ticks=2):
    out = []
    for i in range(ticks + 1):
        yy = y0 - ch * i / ticks
        out.append(f'<line x1="{x0}" x2="{x1}" y1="{yy:.1f}" y2="{yy:.1f}" class="{"s-a5" if i == 0 else "s-dim"}" stroke-width="1"/>')
        out.append(f'<text x="{x0 - 8}" y="{yy + 4:.1f}" font-size="10" text-anchor="end" class="f-mut">{fmt(top * i / ticks)}</text>')
    return out


def date_label(x0, bw, yb, i, n, day):
    anchor, x = ("start", x0) if i == 0 else ("end", x0 + n * bw) if i == n - 1 else ("middle", x0 + i * bw + bw / 2)
    return (f'<text x="{x:.1f}" y="{yb + 16}" font-size="10" text-anchor="{anchor}" class="f-mut">'
            f'{dt.date.fromisoformat(day).strftime("%b %d")}</text>')


def nice_top(v):
    if v <= 0:
        return 1
    import math
    e = 10 ** math.floor(math.log10(v))
    for m in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if m * e >= v:
            return m * e
    return 10 * e


# ---------------------------------------------------------------- tokens card
SRC_ORDER = ("Claude", "OpenCode", "Antigravity", "Codex", "Gemini", "Evren")
SRC_CLASS = dict(Claude="f-acc", OpenCode="f-a2", Antigravity="f-a6", Codex="f-a3", Gemini="f-a4", Evren="f-a5")


def tokens_card(t):
    gen = t["generated"]
    end = dt.date.fromisoformat(gen)
    days = [(end - dt.timedelta(days=i)).isoformat() for i in range(29, -1, -1)]
    srcs = [s for s in SRC_ORDER if s in t["daily"]] + [s for s in t["daily"] if s not in SRC_ORDER]
    per = {s: [sum(t["daily"][s].get(dd, [0])) for dd in days] for s in srcs}
    tot_day = [sum(per[s][i] for s in srcs) for i in range(30)]
    T = t["total"]; L = t["last30"]
    total = sum(T.values()); l30 = sum(L.values())
    h = 470
    o = frame(h, "AI token usage", f"Every model and tool combined. Updated {gen} (UTC)",
              f"AI token usage: {fmt(total)} tokens processed in total, {fmt(l30)} in the last 30 days")
    ctx = T["in"] + T["cr"] + T["cw"]
    o += tiles(76, [("Total", fmt(total), "tokens processed, all time"),
                    ("Last 30 days", fmt(l30), f"{fmt(l30 / 30)} per day"),
                    ("Generated", fmt(T["out"]), "output tokens, all time"),
                    ("Cache read", pct(T["cr"] / ctx if ctx else 0), f"of {fmt(ctx)} input context")])
    # stacked bars
    x0, x1, yb, ch = 70, 772, 352, 150
    top = nice_top(max(tot_day) or 1)
    o += axis(x0, x1, yb, ch, top)
    bw = (x1 - x0) / 30
    for i, dd in enumerate(days):
        x = x0 + i * bw + 2
        y = yb
        segs = []
        for s in srcs:
            v = per[s][i]
            if v <= 0:
                continue
            hh = ch * v / top
            y -= hh
            segs.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw - 4:.1f}" height="{max(hh, .5):.1f}" class="{SRC_CLASS.get(s, "f-a5")}"/>')
        tip = f"{dd}: {fmt(tot_day[i])} tokens"
        o.append(f'<g class="bar"{d(300 + i * 28)}><title>{E(tip)}</title>{"".join(segs) or ""}'
                 f'<rect x="{x:.1f}" y="{yb - ch}" width="{bw - 4:.1f}" height="{ch}" fill="transparent"/></g>')
    for i in (0, 10, 20, 29):
        o.append(date_label(x0, bw, yb, i, len(days), days[i]))
    # legend: share of all-time tokens per source
    bs = t.get("by_source", {})
    st = sum(bs.values()) or 1
    lx = 28
    o.append(f'<g class="in"{d(1200)}>')
    for s in srcs:
        lab = f"{s} {pct(bs.get(s, 0) / st)}"
        o.append(f'<rect x="{lx}" y="{h - 64}" width="10" height="10" rx="2" class="{SRC_CLASS.get(s, "f-a5")}"/>'
                 f'<text x="{lx + 16}" y="{h - 55}" font-size="12" class="f-fg">{E(lab)}</text>')
        lx += 30 + len(lab) * 6.6
    o.append("</g>")
    # monthly totals strip
    bm = t.get("by_month", {})
    if bm:
        months = sorted(bm)[-6:]
        mx = max(bm[m] for m in months) or 1
        o.append(f'<text x="28" y="{h - 26}" font-size="11" font-weight="600" letter-spacing=".04em" class="f-mut in"{d(1300)}>MONTHLY</text>')
        cw = (W - 120 - 28) / len(months)
        for i, m in enumerate(months):
            x = 110 + i * cw
            wv = max((cw - 64) * bm[m] / mx, 2)
            o.append(f'<g{d(1350 + i * 50)} class="in"><text x="{x:.1f}" y="{h - 26}" font-size="11" class="f-mut">'
                     f'{dt.date.fromisoformat(m + "-01").strftime("%b")}</text>'
                     f'<rect x="{x + 26:.1f}" y="{h - 35}" width="{cw - 64:.1f}" height="10" rx="3" class="f-dim"/>'
                     f'<rect class="hbar f-acc" x="{x + 26:.1f}" y="{h - 35}" width="{wv:.1f}" height="10" rx="3"/>'
                     f'<text x="{x + cw - 34:.1f}" y="{h - 26}" font-size="11" class="f-fg">{fmt(bm[m])}</text></g>')
    o.append("</svg>")
    return "\n".join(o)


# ---------------------------------------------------------------- how-I-work card
def ai_card(a, code=None):
    T, L, M, Y = a["total"], a["last30"], a["month"], a["yesterday"]
    h = 552
    o = frame(h, "How I work with AI",
              f"{a['source']} sessions, messages I typed by hand. Counts only, no content. Updated {a['generated']}",
              f"How I work with AI: {T['msgs']} hand-typed messages, {pct(L['cache_hit'])} cache hit rate, "
              f"{fmt(L['out_per_msg'])} output tokens per message in the last 30 days")
    o += tiles(76, [("Messages typed", f"{T['msgs']:,}", f"{M['msgs']:,} this month"),
                    ("Chars typed", fmt(T["chars"]), f"{T['chars_per_msg']} per message"),
                    ("AI output / message", fmt(L["out_per_msg"]), f"{fmt(L['out_per_typed_token'], 0)}x my input, 30 d"),
                    ("Cache hit", pct(L["cache_hit"]), "of context, 30 d")])
    # left: messages per day, 30 days
    days = list(a["daily"])
    vals = [a["daily"][k][0] for k in days]
    x0, x1, yb, ch = 64, 478, 340, 130
    o.append(f'<text x="28" y="186" font-size="11" font-weight="600" letter-spacing=".04em" class="f-mut in"{d(300)}>MESSAGES PER DAY, 30 DAYS</text>')
    top = nice_top(max(vals or [1]))
    o += axis(x0, x1, yb, ch, top)
    bw = (x1 - x0) / max(len(vals), 1)
    for i, (k, v) in enumerate(zip(days, vals)):
        hh = ch * v / top
        o.append(f'<rect class="bar f-acc" x="{x0 + i * bw + 1.5:.1f}" y="{yb - max(hh, .5):.1f}" width="{bw - 3:.1f}" height="{max(hh, .5):.1f}" rx="1.5"'
                 f'{d(350 + i * 25)}><title>{E(k)}: {v} messages</title></rect>')
    for i in sorted({0, len(days) // 2, len(days) - 1}):
        if days:
            o.append(date_label(x0, bw, yb, i, len(days), days[i]))
    # right: 24 hour heat strip (30 days, local time)
    hx, hy = 510, 186
    hrs = a["hours30"] if sum(a["hours30"]) else a["hours"]
    mx = max(hrs) or 1
    peak = max(range(24), key=lambda i: hrs[i])
    o.append(f'<text x="{hx}" y="{hy}" font-size="11" font-weight="600" letter-spacing=".04em" class="f-mut in"{d(300)}>WHEN I TYPE, BY HOUR ({E(a["tz"])})</text>')
    cw, cy = 10.5, hy + 20
    for i, v in enumerate(hrs):
        op = .08 + .92 * (v / mx) if v else .05
        o.append(f'<rect class="cell f-acc" x="{hx + i * cw:.1f}" y="{cy}" width="{cw - 2:.1f}" height="44" rx="2.5" fill-opacity="{op:.2f}"'
                 f'{d(400 + i * 30)}><title>{i:02d}:00 {v} messages</title></rect>')
    for i in (0, 6, 12, 18, 23):
        o.append(f'<text x="{hx + i * cw + cw / 2 - 1:.1f}" y="{cy + 60}" font-size="10" text-anchor="middle" class="f-mut">{i:02d}</text>')
    o.append(f'<g class="in"{d(1100)}><text x="{hx}" y="{cy + 90}" font-size="12" class="f-mut">Busiest hour</text>'
             f'<text x="{hx + 260}" y="{cy + 90}" font-size="12" text-anchor="end" class="f-fg">{peak:02d}:00, {pct(hrs[peak] / (sum(hrs) or 1))} of messages</text>'
             f'<text x="{hx}" y="{cy + 112}" font-size="12" class="f-mut">Active days</text>'
             f'<text x="{hx + 260}" y="{cy + 112}" font-size="12" text-anchor="end" class="f-fg">{a["streak"]["active_days"]}{" since " + E(a["first_day"]) if a.get("first_day") else ""}</text>'
             f'<text x="{hx}" y="{cy + 134}" font-size="12" class="f-mut">Tool calls / message</text>'
             f'<text x="{hx + 260}" y="{cy + 134}" font-size="12" text-anchor="end" class="f-fg">{L["tools_per_msg"]} (30 d)</text></g>')
    # bottom row
    P, S, MM = a["parallel"], a["streak"], a["models30"]
    o += tiles(372, [("Parallel sessions", f"{P['peak_concurrent30']}", f"peak at once, {P['avg_sessions_per_day30']}/day avg"),
                     ("Subagents, 30 d", fmt(P["subagents30"]), f"{fmt(P['subagents_total'])} all time"),
                     ("Day streak", f"{S['best']}", f"days longest, now {S['current']}")]
                + ([("Lines by AI", fmt(code["ai_written"]["total"]),
                     f"written by {len(code['ai_written']['by_source'])} AI tools")]
                   if code and (code.get("ai_written") or {}).get("total") else []), h=86)
    # model mix bar
    y = 482
    o.append(f'<text x="28" y="{y}" font-size="11" font-weight="600" letter-spacing=".04em" class="f-mut in"{d(900)}>MODEL MIX, OUTPUT TOKENS, 30 D</text>'
             f'<text x="{W - 28}" y="{y}" font-size="11" text-anchor="end" class="f-mut in"{d(900)}>lighter models (Sonnet, Haiku): {pct(MM["cheap"])}</text>')
    segs = [("Opus", MM["opus"], "f-acc"), ("Fable", MM["fable"], "f-a4"), ("Sonnet", MM["sonnet"], "f-a2"),
            ("Haiku", MM["haiku"], "f-a3"), ("Other", MM["other"], "f-a5")]
    bx, bwid = 28, W - 56
    x = bx
    o.append(f'<g class="hbar"{d(950)}>')
    for name, v, cls in segs:
        if v <= 0:
            continue
        ww = bwid * v
        o.append(f'<rect x="{x:.1f}" y="{y + 10}" width="{max(ww - 2, 1):.1f}" height="12" rx="3" class="{cls}"><title>{name} {pct(v)}</title></rect>')
        x += ww
    o.append("</g>")
    lx = 28
    o.append(f'<g class="in"{d(1200)}>')
    for name, v, cls in segs:
        if v < .005:
            continue
        lab = f"{name} {pct(v)}"
        o.append(f'<rect x="{lx}" y="{y + 36}" width="10" height="10" rx="2" class="{cls}"/>'
                 f'<text x="{lx + 16}" y="{y + 45}" font-size="12" class="f-fg">{lab}</text>')
        lx += 30 + len(lab) * 6.6
    o.append("</g></svg>")
    return "\n".join(o)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tokens", default="data/tokens.json")
    ap.add_argument("--ai", default="data/ai.json")
    ap.add_argument("--code", default="data/code.json")
    ap.add_argument("--out", default="assets")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    out = {}                       # render everything first, then write atomically
    if os.path.exists(a.tokens):
        with open(a.tokens, encoding="utf-8") as f:
            out["tokens.svg"] = tokens_card(json.load(f))
    if os.path.exists(a.ai):
        with open(a.ai, encoding="utf-8") as f:
            ai = json.load(f)
        code = None
        try:
            with open(a.code, encoding="utf-8") as f:
                code = json.load(f)
        except (OSError, ValueError):
            pass
        out["ai.svg"] = ai_card(ai, code)
    for name, svg in out.items():
        path = os.path.join(a.out, name)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            f.write(svg)
        os.replace(path + ".tmp", path)


if __name__ == "__main__":
    main()
