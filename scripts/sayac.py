#!/usr/bin/env python3
"""The running counter under the hero: python3 scripts/sayac.py --out DIR [--tokens f] [--code f] [--prev sayac.json]

Writes sayac-<lang>-<theme>[-narrow].svg and sayac.json. A README cannot run scripts, so the SVG starts at
the moment it was drawn and CSS rolls the digits from there: it is behind by the age of the picture.
The server draws it for every page view (stream/collect.py) and keeps a copy on the `live` branch every
few minutes; the 3D page reads sayac.json and the real clock."""
import argparse, calendar, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import studio
from studio import Poster, DARK, LIGHT, n
import facts

UTC = dt.timezone.utc
DAYS_AHEAD = 30
# order everywhere: en, tr, de, es, fr
TEXT = dict(
    commit=("SINCE THE FIRST COMMIT", "İLK COMMIT'TEN BERİ", "SEIT DEM ERSTEN COMMIT", "DESDE EL PRIMER COMMIT", "DEPUIS LE PREMIER COMMIT"),
    account=("SINCE THE ACCOUNT OPENED", "HESAP AÇILALI", "SEIT DEM ERSTEN KONTOTAG", "DESDE QUE ABRÍ LA CUENTA", "DEPUIS L'OUVERTURE DU COMPTE"),
    ymd=("{} y  {} mo  {} d", "{} yıl  {} ay  {} gün", "{} J  {} Mon  {} T", "{} a  {} m  {} d", "{} a  {} m  {} j"),
    seconds=("seconds", "saniye", "Sekunden", "segundos", "secondes"),
    minutes=("minutes", "dakika", "Minuten", "minutos", "minutes"),
    tokens=("tokens processed", "işlenen token", "verarbeitete Token", "tokens procesados", "tokens traités"),
    lines=("lines of code added", "eklenen kod satırı", "Codezeilen hinzugefügt", "líneas de código añadidas", "lignes de code ajoutées"),
    repos=("repositories", "depo", "Repositories", "repositorios", "dépôts"),
    orders=("orders, my own count", "sipariş, kendi sayımım", "Aufträge, selbst gezählt", "pedidos, según mi cuenta", "commandes, selon mon compte"),
    foot=("Drawn {} UTC. The clock runs on from there, so it is behind by the age of this picture.",
          "Çizim anı {} UTC. Saat oradan devam eder; resmin yaşı kadar geriden gelir.",
          "Gezeichnet {} UTC. Die Uhr läuft von dort weiter und geht um das Alter des Bildes nach.",
          "Dibujado {} UTC. El reloj sigue desde ahí y va atrasado lo que tenga la imagen.",
          "Dessiné {} UTC. L'horloge repart de là et retarde de l'âge de l'image."),
)


def w(key):
    return TEXT[key][studio.LANGS.index(studio.LANG)]


def when(s):
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)


def plus_months(d, m):
    y, mo = divmod(d.month - 1 + m, 12)
    y += d.year
    return d.replace(year=y, month=mo + 1, day=min(d.day, calendar.monthrange(y, mo + 1)[1]))


def split(start, now):
    """(years, months, days, seconds into the running day) between two moments."""
    m = (now.year - start.year) * 12 + now.month - start.month
    if plus_months(start, m) > now:
        m -= 1
    rest = now - plus_months(start, m)
    return m // 12, m % 12, rest.days, rest.seconds


class Clock:
    def __init__(self, P):
        self.P = P

    def strip(self, cells, period, phase, x, y, size, face, fill, anchor="start", once=False):
        """A column of texts that jumps one cell every period/len(cells) seconds."""
        P, N = self.P, len(cells)
        h = round(size * 1.25)
        key = f"s{N}x{h}"
        if key not in P.frames:
            P.frames[key] = key
            P.css.append(f"@keyframes {key}{{from{{transform:translate(0,0)}}to{{transform:translate(0,{-N * h}px)}}}}")
        at = phase % period if not once else phase
        if P.t is not None:
            at = (at + P.t) % period
        i = min(N - 1, int(at / (period / N)))
        clip = P.clip(f'<rect x="{n(x - size * 40 if anchor == "end" else x - size)}" y="{n(y - size * 1.02)}" width="{n(size * 42)}" height="{n(size * 1.2)}"/>')
        col = "".join(P.text(c, x, y + k * h, size, face, fill, anchor) for k, c in enumerate(cells))
        style = f"animation:{key} {period}s steps({N}) {-at:.0f}s {'1 forwards' if once else 'infinite'}"
        return f'<g clip-path="{clip}"><g class="a" style="{style}" transform="translate(0 {-i * h})">{col}</g></g>'

    def cell(self, size, face="d"):
        return max(self.P.width(str(d), size, face) for d in range(10))

    def digit(self, values, period, phase, x, y, size, fill):
        cw = self.cell(size)
        return self.strip([str(v) for v in values], period, phase, x + cw / 2, y, size, "d", fill, "middle")

    def hms(self, sec, x, y, size, fill):
        """HH:MM:SS of a running day, sec seconds into it."""
        P, cw = self.P, self.cell(size)
        colon = P.width(":", size, "d")
        two = P.width("00", size, "d")
        out = [self.strip([f"{h:02d}" for h in range(24)], 86400, sec, x + two / 2, y, size, "d", fill, "middle")]
        cx = x + two
        for tens, unit in ((3600, 600), (60, 10)):
            out.append(P.text(":", cx, y, size, "d", fill))
            cx += colon
            out.append(self.digit(range(6), tens, sec, cx, y, size, fill))
            out.append(self.digit(range(10), unit, sec, cx + cw, y, size, fill))
            cx += 2 * cw
        return "".join(out)

    def odometer(self, value, step, x, y, size, fill):
        """A whole number that grows by one every `step` seconds; value is the exact (float) count now."""
        P, cw = self.P, self.cell(size)
        L = len(str(int(value)))
        sep = P.width(facts.THOUSAND[studio.LANG], size, "d") or size * .18
        out, cx = [], x
        for k in range(L - 1, -1, -1):
            period = step * 10 ** (k + 1)
            out.append(self.digit(range(10), period, value * step % period, cx, y, size, fill))
            cx += cw
            if k and k % 3 == 0:
                if facts.THOUSAND[studio.LANG].strip():
                    out.append(P.text(facts.THOUSAND[studio.LANG], cx, y, size, "d", fill))
                cx += sep
        return "".join(out), cx


def figures(D):
    return [(facts.num(D["tokens"]), w("tokens")), (facts.short(D["lines"]), w("lines")),
            (facts.num(D["repos"]), w("repos")), (D["orders"], w("orders"))]


def card(D, now, th, nw):
    W = 600 if nw else 1200
    blocks = [("commit", when(D["first_commit"])), ("account", when(D["account_created"]))]
    stamp = f"{facts.day(now.date().isoformat(), True)} {now:%H:%M}"
    y_, m_, d_, _ = split(blocks[0][1], now)
    title = (f"{w('commit')}: {w('ymd').format(y_, m_, d_)}. " + ", ".join(f"{a} {b}" for a, b in figures(D))
             + ". " + w("foot").format(stamp))
    P = Poster(W, 100, th, title)
    C = Clock(P)
    pad = 36 if nw else 48
    colw = W - 2 * pad if nw else (W - 3 * pad) / 2
    y = pad
    bottom = y
    for i, (key, start) in enumerate(blocks):
        x = pad if nw else pad + i * (colw + pad)
        yy = y if nw else pad
        years, months, days, sec = split(start, now)
        label = f"{w(key)}  ·  {facts.day(start.date().isoformat(), True)}"
        ls = min(24, P.fit(label, colw, "s"))
        P.add(P.text(label, x, yy + 22, ls, "s", th["mute"]))
        cells = []
        for k in range(DAYS_AHEAD):
            a = split(start, now + dt.timedelta(days=k))
            cells.append(w("ymd").format(*a[:3]))
        ys = min(58 if i == 0 else 44, P.fit(max(cells, key=len), colw, "d"))
        yy += 22 + 24 + P.cap(58)
        P.add(C.strip(cells, DAYS_AHEAD * 86400, sec, x, yy, ys, "d", th["ink"], once=True))
        yy += 20 + P.cap(84)
        P.add(C.hms(sec, x, yy, 84 if i == 0 else 66, th["hot"] if i == 0 else th["second"]))
        total = (now - start).total_seconds()
        for unit, step in (("seconds", 1), ("minutes", 60)):
            yy += 54
            svg, end = C.odometer(total / step, step, x, yy, 34, th["ink"])
            P.add(svg, P.text(w(unit), end + 12, yy, 19, "b", th["mute"]))
        yy += 30
        P.add(f'<path d="M{n(x)} {n(yy)}h{n(colw)}" stroke="{th["line"]}" stroke-width="2"/>')
        bottom = max(bottom, yy)
        y = yy + 26
    y = bottom + 24
    per = 2 if nw else 4
    fw = (W - 2 * pad) / per
    for i, (a, b) in enumerate(figures(D)):
        x = pad + (i % per) * fw
        yy = y + (i // per) * 104 + P.cap(54)
        P.add(P.text(a, x, yy, min(54, P.fit(a, fw - 20, "d")), "d", th["hot"] if i == 0 else th["ink"]),
              P.text(b, x, yy + 28, min(19, P.fit(b, fw - 16, "b")), "b", th["mute"]))
    y += (len(figures(D)) // per) * 104 + 16
    t, yy = P.para(w("foot").format(stamp), pad, y + 14, 17, W - 2 * pad, fill=th["mute"])
    P.add(t)
    P.h = round(yy + 30)
    return P


def read(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError, TypeError):
        return default


def main():
    root = os.path.dirname(HERE)
    d = lambda f: os.path.join(root, "data", f)
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--tokens", default=d("tokens.json"))
    ap.add_argument("--code", default=d("code.json"))
    ap.add_argument("--prev", default="", help="the sayac.json that is live now, for the token rate")
    ap.add_argument("--measured", type=float, help="epoch second at which the tokens file arrived")
    a = ap.parse_args()
    now = dt.datetime.now(UTC).replace(microsecond=0)
    total = sum(read(a.tokens)["total"].values())
    at = int(a.measured or now.timestamp())
    D = dict(read(d("dates.json")))
    D.pop("account_source"), D.pop("first_commit_source")
    D.update(tokens=total, lines=read(a.code)["added"], repos=read(d("github.json"))["repos"]["own"],
             orders=str(read(d("fiverr.json"))["override"]["orders_completed"]), rendered=int(now.timestamp()))
    # the last two real measurements of the token total; nothing else is ever extrapolated
    marks = (read(a.prev, {}) or {}).get("marks", [])
    if not marks or (total > marks[-1][1] and at > marks[-1][0]):
        marks = (marks + [[at, total]])[-2:]
    D["marks"] = marks
    os.makedirs(a.out, exist_ok=True)
    for lang in studio.LANGS:
        studio.LANG = lang
        for th in (DARK, LIGHT):
            for nw in (0, 1):
                name = f"sayac-{lang}-{th['name']}{'-narrow' if nw else ''}.svg"
                with open(os.path.join(a.out, name), "w", encoding="utf-8") as f:
                    f.write(card(D, now, th, nw).svg())
    with open(os.path.join(a.out, "sayac.json"), "w", encoding="utf-8") as f:
        json.dump(D, f, separators=(",", ":"))
    print(f"sayac: {len(studio.LANGS) * 4} files in {a.out}")


if __name__ == "__main__":
    main()
