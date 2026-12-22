"""The posters. Each function draws one poster for a theme, wide (desktop) or narrow (phone)."""
import math, random, re
import stage, studio
from studio import Poster, T, ORANGE, LIME, INK, BONE, DARK, LIGHT, n
from facts import short, day, num, mon

def pct(v, d=0):
    x = f"{v:.{d}f}"
    if studio.LANG in ("en", "tr"):
        return T(x + "%", "%" + x.replace(".", ","))
    return x.replace(".", ",") + "\u00a0%"


SOLO = dict(DARK, name="solo")


def ledger_bars(P, series, x, y, w, h, fill, best=None):
    m = max(series) or 1
    step = w / len(series)
    bw = step * .62
    d, b = "", ""
    for i, v in enumerate(series):
        bh = max(2, v / m * h)
        r = f"M{n(x + i * step)} {n(y)}v{n(-bh)}h{n(bw)}v{n(bh)}z"
        if i == best:
            b = r
        d += r
    return f'<path d="{d}" fill="{fill}"/>', b


def sweep(P, inner, x0, x1, y, h, win, dur, vx=0):
    """Shows `inner` only through a window that travels from x0 to x1."""
    c = P.clip(f'<rect x="0" y="{n(y)}" width="{n(win)}" height="{n(h)}"/>')
    a, b = x0 - win, x1
    back = P.anim(inner, [(0, {"x": -a, "y": 0}), (100, {"x": -b, "y": 0})], dur, rest=.62)
    return P.anim(f'<g clip-path="{c}">{back}</g>', [(0, {"x": a, "y": 0}), (100, {"x": b, "y": 0})], dur, rest=.62)


# ------------------------------------------------------------------ stack ticker
STACK = ["C#", "TypeScript", "Node.js", "Python", "Go", "Dart", "Unity", "PostgreSQL", "Discord API", "Telegram API", "Claude Code", "JavaScript"]


def ticker(F, th, nw):
    w, h, s = (600, 92, 46) if nw else (1200, 104, 54)
    P = Poster(w, h, th, T("Stack: ", "Teknolojiler: ") + ", ".join(STACK), bg=th["band"], radius=0)
    x, run, gap = 0, "", s * .62
    y = h / 2 + P.cap(s) / 2
    for i, t in enumerate(STACK):
        t = t.upper()
        run += P.text(t, x, y, s, "d", th["on_band"])
        x += P.width(t, s, "d") + gap
        run += f'<circle cx="{n(x)}" cy="{h / 2}" r="{n(s * .13)}" fill="{ORANGE}"/>'
        x += gap
    copies = math.ceil(w / x) + 1
    i = P.uid("m")
    P.defs.append(f'<g id="{i}">{run}</g>')
    P.add(f'<g transform="translate({30 if nw else 56} 0)">' + P.anim("".join(f'<use href="#{i}" x="{n(j * x)}"/>' for j in range(-1, copies)),
          [(0, {"x": 0, "y": 0}), (100, {"x": -x, "y": 0})], x / (46 if nw else 60)) + "</g>")
    return P


# ------------------------------------------------------------------ one message in
def exchange(F, th, nw):
    N = F["tools_per_msg"]
    title = T(f'One message in, {N} tool calls out. On average I type {F["chars_per_msg"]} characters and get {short(F["out_per_msg"])} tokens '
              f'and {F["lines_per_msg"]} lines of code back.',
              f'Bir mesaj giriyor, {N} araç çağrısı çıkıyor. Ortalama {F["chars_per_msg"]} karakter yazıyorum, karşılığında {short(F["out_per_msg"])} token '
              f've {F["lines_per_msg"]} satır kod geliyor.')
    facts = [(f'{F["chars_per_msg"]}', T("characters I type", "yazdığım karakter")), 
             (short(F["out_per_msg"]), T("tokens they write", "yazdıkları token")), (f'{F["lines_per_msg"]}', T("lines of code they write", "yazdıkları kod satırı")),
             (f'{F["J"]["ai"]["total"]["out_per_typed_token"]:.0f}', T("tokens per token typed", "token, yazdığım her token için"))]
    P = Poster(600 if nw else 1200, 1010 if nw else 730, th, title)
    lines = T([("ONE", 0), ("MESSAGE IN,", 0), (f"{N} TOOL", 1), ("CALLS OUT.", 1)], [("BİR MESAJ", 0), ("GİRER,", 0), (f"{N} ÇAĞRI", 1), ("ÇIKAR.", 1)])
    m = 44 if nw else 56
    s = min(88 if studio.LANG == "tr" else T(118, 100), *(P.fit(t, 570) for t, _ in lines)) if not nw else 118
    if nw:
        lines = T([("ONE", 0), ("MESSAGE IN,", 0), (f"{N} TOOL CALLS", 1), ("OUT.", 1)], lines)
        s = min(P.fit(t, 512) for t, _ in lines)
    cap = P.cap(s)
    y = m
    for t, h in lines:
        up, dn = stage.head_pad(t)
        dn *= 1.7
        y += cap + up * 1.9
        P.add(P.text(t, m, y, s, "d", th["hot"] if h else None))
        y += 15 + dn
    if nw:
        ox, oy, ex, y0, y1 = 60, y + 190, 556, y + 30, y + 350
        fy = y1 + 96
    else:
        ox, oy, ex, y0, y1 = 668, 300, 1144, 60, y - 18
        oy = (y0 + y1) / 2
        fy = 640
    random.seed(7)
    order = list(range(N))
    random.shuffle(order)
    dur = 4.2
    st, pul, end = "", "", ""
    for i in range(N):
        ey = y0 + (y1 - y0) * (i + .5) / N
        d = f"M{ox} {n(oy)}C{n(ox + (ex - ox) * .5)} {n(oy)} {n(ox + (ex - ox) * .42)} {n(ey)} {ex - 22} {n(ey)}"
        st += d
        dl = order[i] / N * 1.3 - dur * 2
        pul += P.anim("", [(0, {"dash": 7}), (52, {"dash": -100}), (100, {"dash": -100})], dur, delay=dl, rest=.12 + .3 * order[i] / N, tag="path",
                      attrs=f' d="{d}" pathLength="100" stroke-dasharray="7 200"')
        end += P.anim("", [(0, {"o": .28}), (48, {"o": .28}), (53, {"o": 1}), (100, {"o": .28})], dur, delay=dl, rest=.53 if order[i] % 3 else .2, tag="path",
                      attrs=f' d="M{ex - 16} {n(ey)}H{ex}"')
    P.add(f'<path d="{st}" fill="none" stroke="{th["line"]}" stroke-width="1.5"/>',
          f'<g fill="none" stroke="{th["hot"]}" stroke-width="2.6" stroke-linecap="round">{pul}</g>',
          f'<g stroke="{th["ink"]}" stroke-width="{4 if not nw else 3.6}" fill="none">{end}</g>')
    ring = P.anim(f'<circle r="16" fill="none" stroke="{th["hot"]}" stroke-width="2"/>', [(0, {"sx": .6, "sy": .6, "o": .9}), (45, {"sx": 2.6, "sy": 2.6, "o": 0}), (100, {"sx": 2.6, "sy": 2.6, "o": 0})], dur, "linear", -dur * 2, rest=.2)
    P.add(f'<g transform="translate({ox} {n(oy)})">{ring}<circle r="13" fill="{th["hot"]}"/></g>')
    if nw:
        for i, (a, b) in enumerate(facts):
            x, yy = m + (i % 2) * 262, fy + (i // 2) * 126
            P.add(f'<path d="M{x} {n(yy - 62)}h250" stroke="{th["line"]}" stroke-width="2"/>', P.text(a, x, yy, 56, "d"), P.text(b, x, yy + 32, min(21, P.fit(b, 250, "b")), "b", th["mute"]))
        P.h = round(fy + 126 + 76)
    else:
        for i, (a, b) in enumerate(facts):
            x = 56 + i * 276
            P.add(f'<path d="M{x} {fy - 68}h260" stroke="{th["line"]}" stroke-width="2"/>', P.text(a, x, fy, 58, "d"), P.text(b, x, fy + 34, min(21, P.fit(b, 256, "b")), "b", th["mute"]))
    return P


# ------------------------------------------------------------------ ledger
def ledger(F, th, nw):
    D = F["days"]
    rows = F["rows"]
    title = T(f'Last {len(D)} days and all time: ', f'Son {len(D)} gün ve toplam: ') + ", ".join(f'{short(r["total"])} {r["label"]}' for r in rows)
    m = 44 if nw else 56
    P = Poster(600 if nw else 1200, 100, th, title)
    hs = P.fit(T("THE NUMBERS", "RAKAMLAR"), 512) if nw else 104
    y = m + P.cap(hs)
    P.add(P.text(T("THE NUMBERS", "RAKAMLAR"), m, y, hs, "d"))
    rng = T(f'bars: {day(D[0])} to {day(D[-1])}, one per day', f'çubuklar: {day(D[0])} ile {day(D[-1])} arası, her gün bir çubuk')
    bars_hot = ""
    if nw:
        P.add(P.text(T("Big figure: all time.", "Büyük rakam: toplam."), m, y + 44, 23, "b", th["mute"]), P.text(rng[0].upper() + rng[1:], m, y + 78, 23, "b", th["mute"]))
        y += 112
        bx, bw, bh, rh = m, 512, 62, 212
    else:
        P.add(P.text(T("Big figure: all time.", "Büyük rakam: toplam."), 1144, y - 32, 21, "b", th["mute"], "end"), P.text(rng[0].upper() + rng[1:], 1144, y, 21, "b", th["mute"], "end"))
        y += 40
        bx, bw, bh, rh = 742, 402, 62, 112
    y0 = y
    for r in rows:
        P.add(f'<path d="M{m} {n(y)}H{P.w - m}" stroke="{th["line"]}" stroke-width="2"/>')
        big = short(r["total"], 1)
        sub = T(f'{short(r["sum"])} in {len(D)} days, {short(r["series"][r["best"]])} on {day(D[r["best"]])}', f'{len(D)} günde {short(r["sum"])}, {day(D[r["best"]])} günü {short(r["series"][r["best"]])}')
        if nw:
            bs = min(74, P.fit(big, 204))
            P.add(P.text(big, m, y + 86, bs, "d"))
            lx = m + max(200, P.width(big, bs, "d") + 20)
            P.add(P.text(r["label"], lx, y + 48, min(23, P.fit(r["label"], 556 - lx, "s")), "s"))
            a = T(f'{short(r["sum"])} in {len(D)} days', f'{len(D)} günde {short(r["sum"])}')
            b = T(f'{short(r["series"][r["best"]])} on {day(D[r["best"]])}', f'{day(D[r["best"]])}: {short(r["series"][r["best"]])}')
            fs = P.fit(a + ", " + b, 556 - lx, "b")
            if fs >= 18.5:
                P.add(P.text(a + ", " + b, lx, y + 82, min(20, fs), "b", th["mute"]))
            else:  # long figures: two lines instead of small type
                P.add(P.text(a, lx, y + 74, 19, "b", th["mute"]), P.text(b, lx, y + 98, 19, "b", th["mute"]))
            by = y + rh - 26
        else:
            P.add(P.text(big, m, y + 86, min(74, P.fit(big, 232)), "d"), P.text(r["label"], 306, y + 50, min(25, P.fit(r["label"], 420, "s")), "s"), P.text(sub, 306, y + 84, min(21, P.fit(sub, 420, "b")), "b", th["mute"]))
            by = y + 86
        g, best = ledger_bars(P, r["series"], bx, by, bw, bh, th["dim"], r["best"])
        h, _ = ledger_bars(P, r["series"], bx, by, bw, bh, th["hot"])
        P.add(g, f'<path d="{best}" fill="{th["ink"]}"/>')
        bars_hot += h
        y += rh
    P.add(sweep(P, bars_hot, bx, bx + bw, y0, y - y0, bw * .16, 7))
    P.h = round(y + (16 if nw else 22))
    return P


# ------------------------------------------------------------------ parallel sessions
def parallel(F, th, nw):
    N = F["peak"]
    title = T(f'{N} AI sessions running at the same moment, the 30-day peak. {F["avg_sessions"]} sessions a day on average, '
              f'{F["max_day"]} on the busiest day, {num(F["sub30"])} sub-agents in 30 days.',
              f'Aynı anda çalışan {N} yapay zekâ oturumu, son 30 günün zirvesi. Günde ortalama {F["avg_sessions"]} oturum, '
              f'en yoğun gün {F["max_day"]}, 30 günde {num(F["sub30"])} alt ajan.')
    facts = [(f'{F["avg_sessions"]}', T("sessions a day on average", "günlük ortalama oturum")), (f'{F["max_day"]}', T("on the busiest day", "en yoğun gün")), (num(F["sub30"]), T("sub-agents in 30 days", "30 günde alt ajan"))]
    P = Poster(600 if nw else 1200, 1000 if nw else 600, th, title)
    if nw:
        s = 400
        x0, x1, y0, y1 = 0, 600, 44 + P.cap(s) + 190, 0
        P.add(P.text(str(N), 40, 44 + P.cap(s), s, "d", th["hot"]))
        P.add(P.text(T("AT ONCE", "AYNI ANDA"), 44, 44 + P.cap(s) + 24 + P.cap(92), 92, "d"))
        t, yy = P.para(T("AI sessions running at the same moment, my peak in the last 30 days. One lane is one session.", "Aynı anda çalışan yapay zekâ oturumu, son 30 gündeki zirvem. Her şerit bir oturum."), 44, 44 + P.cap(s) + 24 + P.cap(92) + 46, 23, 512, fill=th["mute"])
        P.add(t)
        y0 = yy + 40
        y1 = y0 + N * 9
    else:
        s = 370
        P.add(P.text(str(N), 52, 56 + P.cap(s), s, "d", th["hot"]))
        yb = 56 + P.cap(s) + 26 + P.cap(92)
        P.add(P.text(T("AT ONCE", "AYNI ANDA"), 56, yb, 92, "d"))
        x0, x1, y0, y1 = 520, 1200, 56, yb
        t, yy = P.para(T("AI sessions running at the same moment, my peak in the last 30 days. One lane is one session.", "Aynı anda çalışan yapay zekâ oturumu, son 30 gündeki zirvem. Her şerit bir oturum."), 56, yb + 46, 21, 400, fill=th["mute"])
        P.add(t)
        P.h = round(yy + 56)
    random.seed(37)
    step = (y1 - y0) / N
    lanes = "".join(f"M{x0} {n(y0 + step * (i + .5))}H{x1}" for i in range(N))
    P.add(f'<path d="{lanes}" stroke="{th["line"]}" stroke-width="1.5"/>')
    L = x1 - x0
    run = ""
    for i in range(N):
        ln = random.choice([46, 70, 110, 170])
        col = th["hot"] if i % 6 == 2 else (th["second"] if i % 9 == 5 and th["name"] == "dark" else th["ink"])
        du = random.uniform(3.4, 9.5) * (.62 if nw else 1)
        ph = random.random()
        yy_ = y0 + step * (i + .5)
        run += P.anim(f'<path d="M0 {n(yy_)}h{ln}" stroke="{col}"/>', [(0, {"x": x0 - ln - 6, "y": 0}), (100, {"x": x1 + 6, "y": 0})], du, delay=-ph * du, rest=ph)
    c = P.clip(f'<rect x="{x0}" y="{n(y0)}" width="{L}" height="{n(y1 - y0)}"/>')
    P.add(f'<g clip-path="{c}" stroke-width="{n(step * .46)}" stroke-linecap="butt">{run}</g>')
    if nw:
        y = y1 + 34
        for a, b in facts:
            P.add(f'<path d="M44 {n(y)}H556" stroke="{th["line"]}" stroke-width="2"/>', P.text(a, 44, y + 66, 56, "d"), P.text(b, 220, y + 56, 23, "b", th["mute"]))
            y += 88
        P.h = round(y + 20)
    else:
        for i, (a, b) in enumerate(facts):
            x = (520, 776, 976)[i]
            P.add(P.text(a, x, y1 + 78, 58, "d"), P.text(b, x, y1 + 110, min(19, P.fit(b, (244, 188, 212)[i], "b")), "b", th["mute"]))
    return P


# ------------------------------------------------------------------ tokens by month
def tokens(F, th, nw):
    B, last = short(F["tokens"]), F["months"][-6:]
    lab = [(mon(int(k[5:])), v) for k, v in last]
    title = T(f'{B} tokens processed. ', f'{B} token işlendi. ') + ", ".join(f"{a} {short(v)}" for a, v in lab)
    P = Poster(600 if nw else 1200, 1000 if nw else 680, th, title)
    big = re.match(r"[\d.,]+", B).group()
    unit = {"B": "BILLION", "M": "MILLION", "K": "THOUSAND", "Mr": "MİLYAR", "Mn": "MİLYON", "Bin": "BİN", "Mrd.": "MILLIARDEN", "Mio.": "MILLIONEN"}
    unit.update(dict(es={"M": "MILLONES"}, fr={"Md": "MILLIARDS", "M": "MILLIONS"}).get(studio.LANG, {}))
    unit = unit.get(B[len(big):].strip(), "")
    m = 44 if nw else 56
    s = P.fit(big, 440) if not nw else P.fit(big, 512)
    y = m + P.cap(s)
    P.add(P.text(big, m, y, s, "d", th["hot"]))
    u = P.fit(unit + T(" TOKENS", " TOKEN"), 440 if not nw else 512)
    y += T(24, 74) + P.cap(u)
    P.add(P.text(unit + T(" TOKENS", " TOKEN"), m, y, u, "d"))
    txt = T(f'Circle area is the size of the month. {F["cached"] * 100:.0f}% of the total is saved context that agents read again from cache. {lab[-1][0][:1].upper() + lab[-1][0][1:]} is still running.',
            f'Dairenin alanı ayın büyüklüğü. Toplamın %{F["cached"] * 100:.0f} kadarı, ajanların önbellekten yeniden okuduğu kayıtlı bağlam. {lab[-1][0]} ayı sürüyor.')
    t, yy = P.para(txt, m, y + 52, 23 if nw else 22, 512 if nw else 430, fill=th["mute"])
    P.add(t)
    mx = max(v for _, v in lab)
    if nw:
        R, cx, base = 178, 222, yy + 56 + 356
        P.h = round(base + 48)
        lx = 556
    else:
        P.h = 680
        R, cx, base = 238, 746, 616
        lx = 1144
    order = sorted(lab, key=lambda z: -z[1])
    fills = [th["hot"], "#ff7a4f" if th["name"] == "dark" else "#ff7343", BONE if th["name"] == "dark" else "#11120f", th["bg"], th["second"], th["hot"]]
    ly = []
    for i, (a, v) in enumerate(order):
        r = max(3, R * math.sqrt(v / mx))
        P.add(f'<g transform="translate({cx} {n(base)})">' + P.anim(f'<circle cy="{n(-r)}" r="{n(r)}" fill="{fills[i % 6]}"/>',
              [(0, {"sx": 1, "sy": 1}), (12, {"sx": 1.022, "sy": 1.022}), (30, {"sx": 1, "sy": 1}), (100, {"sx": 1, "sy": 1})], 6, "sine", -6 + (len(order) - i) * .28) + "</g>")
        ly.append([base - 2 * r, a, v])
    gap = 40 if nw else 42
    pos = [max(z[0], 0) for z in ly]
    for i in range(len(pos) - 1, -1, -1):  # keep labels apart, pushing upward from the base
        lim = base - 6 - gap * (len(pos) - 1 - i)
        pos[i] = min(pos[i] + 8, lim)
    lw = 112 if nw else 116
    for (ty, a, v), py in zip(ly, pos):
        end = lx - lw - 9 - T(0, 26)
        bend = min(cx + R + 5, end - 12)
        d = f'M{cx} {n(ty)}H{n(bend)}L{n(end)} {n(py)}'
        P.add(f'<path d="{d}" fill="none" stroke="{th["bg"]}" stroke-width="5"/><path d="{d}" fill="none" stroke="{th["ink"]}" stroke-width="1.6"/>',
              f'<circle cx="{cx}" cy="{n(ty)}" r="4.5" fill="{th["ink"]}" stroke="{th["bg"]}" stroke-width="2"/>',
              P.text(a, lx - lw - T(0, 26), py + 8, 21, "b", th["mute"]), P.text(short(v), lx, py + 10, 26 if not nw else 24, "d", anchor="end"))
    return P


# ------------------------------------------------------------------ languages as wood type
def languages(F, th, nw):
    L = F["langs"]
    title = T("Languages by share of code: ", "Kod payına göre diller: ") + ", ".join(f'{l["name"]} {pct(l["pct"], 1)}' for l in L)
    big = [l for l in L if l["pct"] >= 8]
    rest = [l for l in L if l["pct"] < 8]
    W = 600 if nw else 1200
    m = 44 if nw else 56
    P = Poster(W, 100, th, title)
    H = 560 if nw else 600
    col = 118 if nw else 190
    tw = W - 2 * m - col
    gap = 12 if nw else 14
    tot = sum(l["pct"] for l in L)
    y = m
    cols = [th["hot"], th["ink"], th["ink"]]
    for i, l in enumerate(big):
        h = l["pct"] / tot * H
        s = h / P.cap(1)
        name = l["name"].upper()
        w = P.width(name, s, "d")
        b = P.text(name, m, y + h, s, "d", cols[min(i, 2)], sx=tw / w)
        P.add(b)
        ps = 34 if nw else 50
        P.add(P.text(pct(l["pct"]), W - m, y + P.cap(ps), ps, "d", cols[min(i, 2)], "end"),
              P.text(short(l["lines"], 0) + T(" lines", " satır"), W - m, y + P.cap(ps) + (26 if nw else 32), 18 if nw else 20, "b", th["mute"], "end"))
        y += h + gap
    if rest:
        h = sum(l["pct"] for l in rest) / tot * H
        name = " ".join(l["name"].upper() for l in rest)
        s = h / P.cap(1)
        w = P.width(name, s, "d")
        P.add(P.text(name, m, y + h, s, "d", "#75736a" if th["name"] == "dark" else "#8f897d", sx=tw / w))
        pc = pct(sum(l["pct"] for l in rest))
        ps = 34 if nw else 50
        P.add(P.text(pc, W - m, y + P.cap(ps), ps, "d", th["mute"], "end"),
              "")
        y += h
    y += 46
    t, yy = P.para(T("Letter height is each language's share of the code in my repositories. Lines are estimated from bytes.", "Harf yüksekliği, dilin depolarımdaki kod payı. Satırlar bayttan tahmin edildi."), m, y, 23 if nw else 21, W - 2 * m, fill=th["mute"])
    P.add(t)
    # a light passes over the letters, like a press roller
    P.h = round(yy + (44 if nw else 50))
    g = P.linear([(0, th["bg"], 0), (.5, th["bg"], .5), (1, th["bg"], 0)])
    P.add(P.anim(f'<rect x="{m - 4}" width="{n(tw + 8)}" height="150" fill="{g}"/>', [(0, {"x": 0, "y": -160}), (70, {"x": 0, "y": y - 46}), (100, {"x": 0, "y": y - 46})], 7, "linear", rest=0))
    P.add(f'<rect x="0" y="{n(y - 46)}" width="{W}" height="{n(P.h - y + 46)}" fill="{th["bg"]}"/>', t)
    P.add(f'<rect x="0" y="0" width="{W}" height="0" fill="{th["bg"]}"/>')
    P.body.pop()
    return P


# ------------------------------------------------------------------ project index
def index(F, th, nw):
    STATE = T({"live": "live", "beta": "beta", "dev": "in development", "open": "open source"},
              {"live": "yayında", "beta": "beta", "dev": "yapım aşamasında", "open": "açık kaynak"})
    pr = [p for p in F["J"]["projects"]["projects"] if "more" in p]
    g = lambda p, k: T(p[k], p.get(k + "_tr", p[k]))
    title = T("More systems: ", "Diğer sistemler: ") + "; ".join(f'{p["name"]}, {g(p, "what")} ({STATE[p["status"]]})' for p in pr)
    m = 44 if nw else 56
    P = Poster(600 if nw else 1200, 100, th, title)
    L = T("MORE SYSTEMS", "DİĞER SİSTEMLER")
    hs = min(P.fit(L, 512), 128) if nw else 104
    y = m + stage.head_pad(L)[0] + P.cap(hs) + 6
    P.add(P.text(L, m, y, hs, "d"))
    y += 40 + stage.head_pad(L)[1]
    col = {"live": th["hot"], "beta": th["second"] if th["name"] == "dark" else th["ink"], "dev": "none", "open": th["ink"]}
    for i, p in enumerate(pr):
        P.add(f'<path d="M{m} {n(y)}H{P.w - m}" stroke="{th["line"]}" stroke-width="2"/>')
        dot = f'<circle r="7" fill="{col[p["status"]]}" stroke="{th["mute"] if p["status"] == "dev" else "none"}" stroke-width="2"/>'
        if p["status"] == "live":
            dot = P.anim(f'<circle r="7" fill="{th["hot"]}"/>', [(0, {"sx": 1, "sy": 1, "o": .6}), (60, {"sx": 2.4, "sy": 2.4, "o": 0}), (100, {"sx": 2.4, "sy": 2.4, "o": 0})], 3, delay=-i * .5, rest=0) + dot
        nm = g(p, "name").upper()
        if nw:
            P.add(P.text(nm, m, y + 66, min(50, P.fit(nm, 330)), "d"), f'<g transform="translate({P.w - m - 8} {n(y + 46)})">{dot}</g>',
                  P.text(STATE[p["status"]], P.w - m - 28, y + 54, 20, "b", th["mute"], "end"))
            t, yy = P.para(g(p, "what") + ". " + g(p, "more") + ".", m, y + 104, 23, 512, 1.35, fill=th["mute"])
            P.add(t)
            y = yy + 34
        else:
            P.add(P.text(nm, m, y + 70, min(52, P.fit(nm, 330)), "d"), P.text(g(p, "what"), 430, y + 46, min(22, P.fit(g(p, "what"), 640 - P.width(STATE[p["status"]], 21), "s")), "s"), P.text(g(p, "more"), 430, y + 78, 20, "b", th["mute"]),
                  f'<g transform="translate({P.w - m - 8} {n(y + 50)})">{dot}</g>', P.text(STATE[p["status"]], P.w - m - 30, y + 57, 21, "b", None, "end"))
            y += 108
    P.h = round(y + 12)
    return P


# ------------------------------------------------------------------ every repository
def repos(F, th, nw):
    R = F["repos"]
    langs = {}
    for r in R["repos"]:
        langs[r["lang"] or ""] = langs.get(r["lang"] or "", 0) + 1
    top = sorted(((k, v) for k, v in langs.items() if k), key=lambda x: -x[1])[:5]
    top.append((T("other", "diğer"), len(R["repos"]) - sum(v for _, v in top)))
    parts = [(R["public"], T("public", "açık")), (R["private"], T("private", "özel")), (R["forks"], T("forks", "fork"))]
    head, tail = T("EVERY REPOSITORY", "BÜTÜN DEPOLAR"), T("Search and filter the whole list", "Listenin tamamında ara, süz")
    m = 44 if nw else 56
    P = Poster(600 if nw else 1200, 100, th, f'{R["all"]} ' + T("repositories", "depo") + ": " + ", ".join(f"{v} {k}" for v, k in parts) + ". " + tail)
    big = 190 if nw else 210
    y = m + P.cap(big)
    num_w = P.width(str(R["all"]), big, "d")
    P.add(P.text(str(R["all"]), m, y, big, "d", th["hot"]))
    if nw:
        x, wd, yy = m, P.w - 2 * m, y + 62 + stage.head_pad(head)[0]
    else:
        x, wd = m + num_w + 48, P.w - 2 * m - num_w - 48
        yy = m + stage.head_pad(head)[0] + 58
    hs = min(68, P.fit(head, wd))
    P.add(P.text(head, x, yy, hs, "d"))
    yy += 42 + stage.head_pad(head)[1]
    line = "  ·  ".join(f"{v} {k}" for v, k in parts)
    P.add(P.text(line, x, yy, min(26, P.fit(line, wd, "s")), "s", th["mute"]))
    yy = max(yy + 34, 0 if nw else y - 22)
    cols = [th["hot"], th["ink"], th["second"] if th["name"] == "dark" else "#7d8a10", th["mute"], ORANGE + "80", th["line"]]
    total, bx = len(R["repos"]), x
    for i, (k, v) in enumerate(top):      # one block per repository, coloured by language
        w = wd * v / total
        P.add(f'<rect x="{n(bx)}" y="{n(yy)}" width="{n(max(1, w - 4))}" height="22" fill="{cols[i]}"/>')
        bx += w
    yy += 56
    lx = x
    for i, (k, v) in enumerate(top):
        s = f"{k} {v}"
        w = P.width(s, 20, "b") + 44
        if lx + w > x + wd + 20:
            lx, yy = x, yy + 34
        P.add(f'<rect x="{n(lx)}" y="{n(yy - 13)}" width="13" height="13" fill="{cols[i]}"/>', P.text(s, lx + 21, yy, 20, "b"))
        lx += w
    yy += 44
    P.add(P.text(tail, x, yy, min(24, P.fit(tail, wd, "s")), "s", th["hot"]))
    P.h = round(yy + m - 8)
    return P


# ------------------------------------------------------------------ Bybit
def bybit(F, th, nw):
    title = T("Bot lead for Bybit, November 2022 to December 2025. The official UID Verification Bot on Telegram and Discord, coded by hand: 50K+ UIDs registered across 500+ servers and channels", "Bybit bot lideri, Kasım 2022 ile Aralık 2025 arası. Telegram ve Discord'daki resmî UID doğrulama botu, elle kodlandı: 500+ sunucu ve kanalda 50 bin+ UID kaydı")
    P = Poster(600 if nw else 1200, 100, th, title)
    m = 44 if nw else 56
    L1, L2 = T(("BOT LEAD", "FOR BYBIT"), ("BYBIT", "BOT LİDERİ"))
    s = P.fit(L1, 512) if nw else min(150, P.fit(L1, 490))
    y = m + P.cap(s)
    P.add(P.text(L1, m, y, s, "d"))
    y += T(18, 64 if nw else 44) + P.cap(s)
    P.add(P.text(L2, m, y, s, "d", th["hot"], sx=P.width(L1, s, "d") / P.width(L2, s, "d")))
    t, yy = P.para(T("Coded by hand, with my own two hands. The official Bybit UID Verification Bot on Telegram and Discord, November 2022 to December 2025. It registered 50K+ UIDs across 500+ servers and channels.", "Kendi ellerimle, elle kodladım. Bybit'in Telegram ve Discord'daki resmî UID doğrulama botu, Kasım 2022 ile Aralık 2025 arası. 500+ sunucu ve kanalda 50 bin+ UID kaydetti."),
                   m, y + 54, 23 if nw else 22, 512 if nw else 470, fill=th["mute"])
    P.add(t)
    nx, ny = 25, 20
    if nw:
        x0, y0, st = m, yy + 46, 512 / nx
        P.h = round(y0 + st * ny + 82)
        cy = y0 + st * ny + 34
    else:
        P.h = round(yy + 60)
        st = min((P.h - 112 - 34) / ny, 540 / nx)
        x0, y0 = 1144 - st * nx, 56
        cy = y0 + st * ny + 28
    r = st * .27
    dots = "".join(f"M{n(x0 + (i + .5) * st - r)} {n(y0 + (j + .5) * st)}a{n(r)} {n(r)} 0 1 0 {n(2 * r)} 0a{n(r)} {n(r)} 0 1 0 {n(-2 * r)} 0" for j in range(ny) for i in range(nx))
    i = P.uid("d")
    P.defs.append(f'<path id="{i}" d="{dots}"/>')
    P.add(f'<use href="#{i}" fill="{th["dim"]}"/>')
    P.add(sweep(P, f'<use href="#{i}" fill="{th["hot"]}"/>', x0, x0 + st * nx, y0, st * ny, st * 6, 5.5))
    P.add(P.text(T("500 dots, one for each server or channel", "500 nokta, her biri bir sunucu veya kanal"), x0 + st * .2, cy, 21 if nw else 19, "b", th["mute"]))
    return P


# ------------------------------------------------------------------ hire
def hire(F, th, nw):
    k, five = F["reviews"], F["five"]
    facts = T(f'{F["rating"]:.1f} from {k} reviews, {five} of them five stars', f'{k} yorumdan {F["rating"]:.1f}'.replace(".", ",") + f', {five} tanesi beş yıldız')
    title = T("Hire me on Fiverr: ", "Fiverr'da benimle çalış: ") + facts + "." + (T(" More than 400 orders by my own count.", " Kendi sayımıma göre 400'den fazla sipariş.") if F["orders"] == "400+" else "")
    P = Poster(600 if nw else 1200, 100, dict(th, ink=INK, hot=ORANGE), title, bg=ORANGE)
    m = 44 if nw else 56
    lines = T(["HIRE ME", "ON FIVERR"], ["FIVERR'DA", "ÇALIŞALIM"])
    lines = lines if nw else [" ".join(lines)]
    s = min(P.fit(lines[0], T(512, 416)), P.fit(lines[1], 512)) if nw else P.fit(lines[0], 880)
    y = m
    for l in lines:
        y += P.cap(s)
        P.add(P.text(l, m, y, s, "d", INK))
        y += 16
    y += stage.head_pad(l)[1] * 1.3 - 16
    a = 66 if nw else 110
    ax, ay = (P.w - m - a, m + P.cap(s) - a) if nw else (P.w - m - a, m + (P.cap(s) - a) / 2)
    arrow = f'<path d="M4 {a - 4}L{a - 6} 6M{a * .28:.0f} 6H{a - 6}V{a * .72:.0f}" fill="none" stroke="{INK}" stroke-width="{15 if not nw else 12}"/>'
    P.add(f'<g transform="translate({n(ax)} {n(ay)})">' + P.anim(arrow, [(0, {"x": 0, "y": 0}), (18, {"x": 12, "y": -12}), (40, {"x": 0, "y": 0}), (100, {"x": 0, "y": 0})], 3.2, "sine") + "</g>")
    y += 58
    t, y = P.para(facts, m, y, 28 if nw else 30, P.w - 2 * m, face="s", fill=INK)
    P.add(t)
    y += 34
    G = math.ceil(k / 5)
    per = 12 if nw else 30
    gw = (P.w - 2 * m) / per
    th_ = 30 if nw else 38
    d, rest = "", ""  # one stroke per review; the few below five stars are drawn in bone
    for v in range(k):
        g, j = divmod(v, 5)
        gx, gy, u = m + (g % per) * gw, y + (g // per) * (th_ + 18), gw * .17
        c = f"M{n(gx + u * (j + .5))} {n(gy)}v{th_}" if j < 4 else f"M{n(gx - u * .1)} {n(gy + th_ * .82)}L{n(gx + u * 4.1)} {n(gy + th_ * .18)}"
        if v < five:
            d += c
        else:
            rest += c
    i = P.uid("t")
    sw = 3.4 if nw else 3.6
    P.defs.append(f'<path id="{i}" d="{d}" fill="none" stroke-width="{sw}"/>')
    H = math.ceil(G / per) * (th_ + 18)
    P.add(f'<use href="#{i}" stroke="{INK}"/>', sweep(P, f'<use href="#{i}" stroke="{BONE}"/>', m - 10, P.w - m + 10, y - 6, H, (P.w - 2 * m) * .2, 6),
          f'<path d="{rest}" fill="none" stroke="{BONE}" stroke-width="{sw}"/>')
    t, yy = P.para(T(f'One stroke per review on my public Fiverr page, read {F["fv_day"]}. Orders ({F["orders"]}) are my own count. Client work outside Fiverr comes on top and is not counted here.',
                     f'Her çizgi açık Fiverr sayfamdaki bir yorum, okunma tarihi {F["fv_day"]}. Sipariş sayısı ({F["orders"]}) kendi sayımım. Fiverr dışındaki işler ayrı, burada sayılmadı.'),
                   m, y + H + 24, 21 if nw else 20, 512 if nw else 1000, fill=INK)
    P.add(t)
    y = yy - H
    P.h = round(y + H + (28 if nw else 40))
    return P


CARDS = dict(stack=ticker, exchange=exchange, numbers=ledger, parallel=parallel, tokens=tokens, languages=languages, index=index, repos=repos, bybit=bybit, hire=hire, keyboard=stage.keyboard)
