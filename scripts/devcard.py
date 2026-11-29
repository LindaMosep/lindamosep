"""Developer cards: one command renders the Fiverr card, showcase cards, a QR code and a hire button
for any developer from a small JSON config.

    python3 scripts/devcard.py devcards/<handle>.json [--out assets] [--readme]

Config keys (see devcards/example.json):
  handle, name, fiverr_url, theme{c1..c4,gold}
  fiverr_data      optional path to a feed JSON (hub export). Its "override" object wins over the feed.
  fiverr           static values (orders_completed, rating, repeat_buyers, response_time, active_gigs, ...)
  notable_client   {"name", "line", "line2", optional "label", "headline", "ribbon"}  rendered as a highlighted strip
  categories       list of short labels
  reviews          list of {"text", "from", "rating"}; only real reviews, shown 3 at most
  showcases        list of {"slug", "kind": "uid-network", "title", "subtitle", "stats": [[label, value], ...], "label", "note"}
Precedence: feed < config "fiverr" < feed file "override".
"""
import argparse, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardkit import E, bybit_logo, fiverr_logo, bybit_mockup, counter, foot, head, qr_svg, star, tile, write

FIVERR_GREEN = "#1dbf73"


def load(cfg_path):
    cfg = json.load(open(cfg_path))
    base = os.path.dirname(os.path.abspath(cfg_path))
    feed, over = {}, {}
    if cfg.get("fiverr_data"):
        p = cfg["fiverr_data"]
        p = p if os.path.isabs(p) else os.path.normpath(os.path.join(base, "..", p))
        if os.path.exists(p):
            try:
                feed = json.load(open(p))
            except Exception:
                feed = {}
        over = feed.pop("override", {}) or {}
    fv = {**feed, **(cfg.get("fiverr") or {}), **over}
    return cfg, fv


def chips(x, y, labels, maxw, uid):
    out, cx, cy = [], x, y
    for i, lab in enumerate(labels):
        w = int(len(lab) * 7.9 + 34)
        if cx + w > x + maxw:
            cx = x; cy += 34
        out.append(f'<g class="fade" style="animation-delay:{0.9+i*0.08:.2f}s"><rect x="{cx+2}" y="{cy+3}" width="{w}" height="26" rx="13" fill="var(--tside)"/>'
                   f'<rect x="{cx}" y="{cy}" width="{w}" height="26" rx="13" fill="var(--tile)" stroke="var(--c1)" stroke-opacity=".55"/>'
                   f'<circle cx="{cx+13}" cy="{cy+13}" r="3" fill="var(--c4)"/><text x="{cx+21}" y="{cy+17.5}" class="sm t">{E(lab)}</text></g>')
        cx += w + 10
    return "".join(out), cy + 26 - y


def wrap(text, n):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n and cur:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return lines


def fiverr_card(cfg, fv, out):
    W, uid = 800, "f"
    handle = cfg["handle"]
    spec = [("orders_completed", "Orders completed", "var(--c2)", None), ("rating", "Rating", "var(--c4)", None),
            ("repeat_buyers", "Repeat buyers", "var(--c1)", fv.get("repeat_note")), ("response_time", "Avg. response", "var(--c3)", None),
            ("active_gigs", "Active gigs", "var(--gold)", None), ("reviews", "Reviews", "var(--c1)", None)]
    items = []
    for key, lab, col, note in spec:
        v = fv.get(key)
        if v in (None, "", 0):
            continue
        if key == "rating":
            v = f"{float(v):.1f}"
        items.append((key, lab, str(v), col, note))
    items = items[:4]
    cats = cfg.get("categories") or []
    revs = [r for r in (cfg.get("reviews") or []) if r.get("text")][:3]
    nc = cfg.get("notable_client")
    # layout
    y = 80
    tiles_h = 100 if items else 0
    cats_y = y + tiles_h + 8
    _, cats_h = chips(28, cats_y + 22, cats, 744, uid) if cats else ("", -22)
    rev_y = cats_y + cats_h + 22 + 18
    rev_h = 118 if revs else 0
    nc_y = rev_y + rev_h + (14 if revs else 0)
    H = nc_y + 150
    sub = f"@{handle}" + "".join(f" · {t}" for t in (
        f"{fv['orders_completed']} orders" if fv.get("orders_completed") else None,
        f"{float(fv['rating']):.1f} rating" if fv.get("rating") else None) if t)
    s = [head(W, H, "Fiverr", sub, uid, theme=cfg.get("theme"), logo=fiverr_logo(28, 42, 30))]
    # notable client ribbon (top right)
    if nc:
        bybit = nc["name"].lower() == "bybit"
        rib = nc.get("ribbon", "WORKED WITH")
        txt = rib.upper() if bybit else f"{rib.upper()} {nc['name'].upper()}"
        lgw = 44 if bybit else 0
        bw = int(len(txt) * 9.6 + 46 + (lgw + 8 if bybit else 0))
        bx = W - 28 - bw
        s.append(f'<g class="fade" style="animation-delay:.15s"><rect x="{bx}" y="20" width="{bw}" height="30" rx="15" fill="var(--tside)" stroke="var(--gold)" stroke-width="1.5"/>'
                 f'<rect x="{bx}" y="20" width="{bw}" height="30" rx="15" fill="var(--c1)" fill-opacity=".16"/>'
                 + star(bx + 18, 35, 7, "var(--gold)") +
                 f'<text x="{bx+32}" y="40" class="lb g">{E(txt)}</text>')
        if bybit:
            lx, ly = bx + bw - 14 - lgw, 35 - lgw * 0.3332 / 2
            s.append(f'<rect x="{lx-5:.1f}" y="25" width="{lgw+10}" height="20" rx="5" fill="#07080a"/>'
                     + bybit_logo(lx + 1, ly + 1, lgw, "#3a2a08", "#6b4a00") + bybit_logo(lx, ly, lgw))
        s.append('</g>')
    # metric tiles
    n = len(items)
    if n:
        tw = (744 - (n - 1) * 12) / n
        for i, (key, lab, val, col, note) in enumerate(items):
            x = 28 + i * (tw + 12)
            s.append(tile(round(x), y, round(tw), 90, lab, val, 0.3 + i * 0.12, col, uid, note=note))
            if key == "rating":
                for k in range(5):
                    s.append(f'<g class="fade" style="animation-delay:{1.1+k*0.1:.2f}s">{star(round(x)+98+k*17, y+58, 7, "var(--gold)")}</g>')
    # categories
    if cats:
        s.append(f'<text x="28" y="{cats_y+12}" class="lb m">WHAT I BUILD</text>')
        s.append(chips(28, cats_y + 22, cats, 744, uid)[0])
    # reviews (real ones only)
    if revs:
        s.append(f'<text x="28" y="{rev_y-6}" class="lb m">WHAT CLIENTS SAY</text>')
        cw = (744 - (len(revs) - 1) * 12) / len(revs)
        for i, r in enumerate(revs):
            x = round(28 + i * (cw + 12))
            s.append(f'<g class="fade" style="animation-delay:{1.2+i*0.15:.2f}s"><rect x="{x+3}" y="{rev_y+4}" width="{round(cw)}" height="104" rx="10" fill="var(--tside)"/>'
                     f'<rect x="{x}" y="{rev_y}" width="{round(cw)}" height="104" rx="10" fill="var(--tile)" stroke="var(--line)"/>'
                     f'<text x="{x+12}" y="{rev_y+34}" font-size="34" font-weight="700" fill="var(--c2)" opacity=".6" data-flat="1">“</text>')
            for j, line in enumerate(wrap(r["text"], int(cw / 7.1))[:3]):
                s.append(f'<text x="{x+34}" y="{rev_y+24+j*19}" class="sm t">{E(line)}</text>')
            for k in range(int(r.get("rating", 5))):
                s.append(star(x + 20 + k * 14, rev_y + 88, 5.5, "var(--gold)"))
            s.append(f'<text x="{x+round(cw)-12}" y="{rev_y+92}" text-anchor="end" class="xs m">{E(r.get("from",""))}</text></g>')
    # notable client panel + CTA
    pw = 744 - 150
    if nc:
        s.append(f'<g class="fade" style="animation-delay:1.3s"><rect x="31" y="{nc_y+4}" width="{pw}" height="128" rx="12" fill="var(--tside)"/>'
                 f'<rect x="28" y="{nc_y}" width="{pw}" height="128" rx="12" fill="var(--tile)" stroke="var(--gold)" stroke-opacity=".7"/>'
                 f'<rect x="28" y="{nc_y}" width="5" height="128" rx="2" fill="var(--gold)"/>'
                 f'<text x="48" y="{nc_y+28}" class="lb g">{E(nc.get("label", "NOTABLE CLIENT"))}</text></g>'
                 f'<text x="48" y="{nc_y+70}" class="big t">{E(nc.get("headline", "Worked with " + nc["name"]))}</text>')
        if nc.get("line"):
            s.append(f'<text x="48" y="{nc_y+100}" class="sm m">{E(nc["line"])}</text>')
        if nc.get("line2"):
            s.append(f'<text x="48" y="{nc_y+119}" class="xs m">{E(nc["line2"])}</text>')
    else:
        s.append(f'<text x="48" y="{nc_y+70}" class="big t">Hire on Fiverr</text>')
    # CTA box (QR placed unskewed after the card group)
    s.append(f'<text x="{W-28-66}" y="{nc_y+146}" text-anchor="middle" class="xs" fill="{FIVERR_GREEN}" style="fill:{FIVERR_GREEN}">SCAN · HIRE ON FIVERR</text>')
    svg = "".join(s) + foot(W, H, uid)
    q = qr_svg(cfg["fiverr_url"], size=128, accent=FIVERR_GREEN)
    if q:
        inner = q[q.index(">", q.index("<svg")) + 1:q.rindex("</svg>")]
        qx, qy = 8 + W - 28 - 130, 24 + nc_y - 6 - (W - 28 - 130) * 0.0175
        svg = svg[:svg.rindex("</svg>")] + f'<a href="{E(cfg["fiverr_url"])}"><g transform="translate({qx:.1f},{qy:.1f})">{inner}</g></a></svg>'
    write(os.path.join(out, "fiverr.svg"), svg)


def uid_network(sc, cfg, out):
    W, H, uid = 800, 400, "s"
    s = [head(W, H, sc["title"], sc.get("subtitle", ""), uid, theme=cfg.get("theme"), bg=False)]
    # network (left)
    cx, cy = 168, 228
    nodes = []
    for i in range(10):
        a = -1.9 + i * (6.283 / 10)
        import math
        nodes.append((cx + 124 * math.cos(a), cy + 108 * math.sin(a), "TG" if i % 2 else "DC"))
    s.append('<text x="28" y="96" class="lb m">SERVER &amp; CHANNEL NETWORK</text>')
    for i, (x, y, p) in enumerate(nodes):
        col = "var(--c1)" if p == "TG" else "var(--c2)"
        s.append(f'<path d="M{x:.1f} {y:.1f}L{cx} {cy}" stroke="var(--line)" stroke-width="1.5"/>'
                 f'<path d="M{x:.1f} {y:.1f}L{cx} {cy}" stroke="{col}" stroke-width="2" class="flow" style="animation-delay:-{i*0.23:.2f}s"/>')
    for i, (x, y, p) in enumerate(nodes):
        col = "var(--c1)" if p == "TG" else "var(--c2)"
        s.append(f'<rect x="{x-15:.1f}" y="{y-11:.1f}" width="30" height="22" rx="6" fill="var(--tile)" stroke="{col}" stroke-width="1.5"/>'
                 f'<text x="{x:.1f}" y="{y+4.5:.1f}" text-anchor="middle" class="xs" style="fill:{col}" data-flat="1">{p}</text>'
                 f'<circle cx="{x+13:.1f}" cy="{y-9:.1f}" r="2.6" fill="var(--c4)" class="blink" style="animation-delay:-{i*0.31:.2f}s"/>')
    s.append(f'<circle cx="{cx}" cy="{cy}" r="44" fill="var(--c1)" opacity=".10" class="dot"/>'
             f'<circle cx="{cx}" cy="{cy}" r="32" fill="var(--tile)" stroke="url(#ac{uid})" stroke-width="2.5"/>'
             f'<text x="{cx}" y="{cy-1}" text-anchor="middle" class="lb a" data-flat="1">UID</text><text x="{cx}" y="{cy+14}" text-anchor="middle" class="xs m" data-flat="1">VERIFY</text>')
    s.append(f'<text x="28" y="{H-34}" class="xs m">DC = Discord server · TG = Telegram group or channel</text>')
    # live verification feed (middle)
    fx, fy, fw, fh = 322, 82, 220, 268
    rnd = random.Random(sc.get("slug", "x"))
    rows = []
    for i in range(10):
        u = f"{rnd.randint(1,4)}{rnd.randint(0,9)}" + "•" * 5 + f"{rnd.randint(100,999)}"
        rows.append((u, "TG" if rnd.random() < .5 else "DC"))
    rh = 30; L = len(rows) * rh
    s.append(f'<defs><clipPath id="fc{uid}"><rect x="{fx}" y="{fy+30}" width="{fw}" height="{fh-30}" rx="8"/></clipPath></defs>')
    s.append(f'<rect x="{fx+3}" y="{fy+4}" width="{fw}" height="{fh}" rx="10" fill="var(--tside)"/><rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="10" fill="var(--tile)" stroke="var(--line)"/>'
             f'<text x="{fx+14}" y="{fy+21}" class="lb m">LIVE VERIFICATION</text><circle cx="{fx+fw-16}" cy="{fy+16}" r="4" fill="var(--c4)" class="dot"/>')
    s.append(f'<style>@keyframes feed{{0%{{transform:translateY(0)}}100%{{transform:translateY(-{L}px)}}}}.feed{{animation:feed 12s linear infinite}}'
             f'@keyframes chk{{0%,30%{{opacity:0}}45%,100%{{opacity:1}}}}.chk{{animation:chk 12s linear infinite}}</style>')
    s.append(f'<g clip-path="url(#fc{uid})"><g class="feed">')
    for rep in range(2):
        for i, (u, p) in enumerate(rows):
            y = fy + 38 + rep * L + i * rh
            col = "var(--c1)" if p == "TG" else "var(--c2)"
            s.append(f'<rect x="{fx+10}" y="{y}" width="{fw-20}" height="{rh-6}" rx="6" fill="var(--bg2)" stroke="var(--line)"/>'
                     f'<text x="{fx+20}" y="{y+16.5}" class="sm t" data-flat="1">UID {u}</text>'
                     f'<text x="{fx+fw-70}" y="{y+16.5}" class="xs" style="fill:{col}" data-flat="1">{p}</text>'
                     f'<circle cx="{fx+fw-30}" cy="{y+12}" r="8" fill="var(--c4)" opacity=".18"/><path d="M{fx+fw-34} {y+12}l3 3 6-6" stroke="var(--c4)" stroke-width="2.2" fill="none" stroke-linecap="round"/>')
    s.append('</g></g>')
    s.append(f'<rect x="{fx}" y="{fy+30}" width="{fw}" height="26" fill="var(--tile)" opacity=".55"/><rect x="{fx}" y="{fy+fh-26}" width="{fw}" height="26" fill="var(--tile)" opacity=".7"/>')
    s.append(f'<path d="M{fx+8} {fy+fh/2+14}H{fx+fw-8}" stroke="var(--c4)" stroke-opacity=".5" stroke-dasharray="4 4"/>')
    # Bybit logo mockup (header, right) with an honest label
    s.append(bybit_mockup(552, 24, 150, 46, uid))
    if sc.get("label"):
        s.append(f'<text x="{W-28}" y="{H-32}" text-anchor="end" class="xs m">{E(sc["label"])}</text>')
    # stats (right)
    cols = ["var(--c4)", "var(--c1)", "var(--c2)"]
    for i, (lab, val) in enumerate(sc.get("stats", [])[:3]):
        s.append(tile(560, 82 + i * 92, 212, 82, lab, val, 0.4 + i * 0.25, cols[i], uid))
    if sc.get("note"):
        s.append(f'<text x="{W-28}" y="{H-14}" text-anchor="end" class="xs m">{E(sc["note"])}</text>')
    write(os.path.join(out, f"showcase-{sc['slug']}.svg"), "".join(s) + foot(W, H, uid))


def hire_button(cfg, out):
    url = cfg["fiverr_url"]; label = url.replace("https://", "").replace("www.", "")
    W, H = 420, 72
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Hire me on Fiverr"><title>Hire me on Fiverr: {E(url)}</title>'
           '<style>text{font-family:\'Segoe UI\',Inter,system-ui,-apple-system,Arial,sans-serif}.p{animation:p 2.8s ease-in-out infinite}@keyframes p{0%,100%{opacity:.25}50%{opacity:.7}}'
           '.ar{animation:ar 1.4s ease-in-out infinite}@keyframes ar{0%,100%{transform:translateX(0)}50%{transform:translateX(5px)}}@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>'
           f'<defs><linearGradient id="hb" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#050607"/><stop offset="1" stop-color="#111418"/></linearGradient></defs>'
           f'<rect x="4" y="8" width="{W-8}" height="{H-12}" rx="16" fill="{FIVERR_GREEN}" opacity=".25"/>'
           f'<rect x="2" y="2" width="{W-8}" height="{H-12}" rx="16" fill="url(#hb)" stroke="{FIVERR_GREEN}" stroke-width="2"/>'
           f'<rect x="2" y="2" width="{W-8}" height="{H-12}" rx="16" fill="{FIVERR_GREEN}" class="p" opacity=".25"/>'
           f'<circle cx="34" cy="{(H-8)/2}" r="15" fill="{FIVERR_GREEN}"/><text x="34" y="{(H-8)/2+6}" text-anchor="middle" font-size="17" font-weight="800" fill="#04130b">fi</text>'
           f'<text x="62" y="{(H-8)/2-3}" font-size="18" font-weight="800" fill="#eef4ff">Hire me on</text>' + fiverr_logo(170, (H-8)/2-2, 21, depth=2) +
           f'<text x="62" y="{(H-8)/2+15}" font-size="12.5" font-weight="600" fill="#cfe9dc">{E(label)}</text>'
           f'<g class="ar"><path d="M{W-48} {(H-8)/2}h18m-7-7l7 7-7 7" stroke="{FIVERR_GREEN}" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g></svg>')
    open(os.path.join(out, "hire.svg"), "w").write(svg)


def readme(cfg):
    u = cfg["fiverr_url"]
    sc = "".join(f'<a href="{u}"><img src="assets/showcase-{s["slug"]}.svg" alt="{E(s["title"])}" width="800"/></a>\n' for s in cfg.get("showcases", []))
    return f'''## Work with us

<div align="center">

<a href="{u}"><img src="assets/fiverr.svg" alt="Fiverr profile" width="800"/></a>
{sc}
<a href="{u}"><img src="assets/fiverr-qr.svg" alt="QR code to the Fiverr profile" width="164"/></a>
&nbsp;&nbsp;
<a href="{u}"><img src="assets/hire.svg" alt="Hire me on Fiverr" width="420"/></a>

**Contact: Fiverr only.** Orders, questions and quotes go through [{u.replace("https://", "")}]({u}).

</div>
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("config"); ap.add_argument("--out", default="assets"); ap.add_argument("--readme", action="store_true")
    a = ap.parse_args()
    cfg, fv = load(a.config)
    os.makedirs(a.out, exist_ok=True)
    fiverr_card(cfg, fv, a.out)
    for sc in cfg.get("showcases", []):
        if sc.get("kind", "uid-network") == "uid-network":
            uid_network(sc, cfg, a.out)
    q = qr_svg(cfg["fiverr_url"], size=164, accent=FIVERR_GREEN, label="SCAN · FIVERR")
    if q:
        open(os.path.join(a.out, "fiverr-qr.svg"), "w").write(q)
    else:
        print("segno not installed: QR not regenerated (pip install segno)", file=sys.stderr)
    hire_button(cfg, a.out)
    if a.readme:
        print(readme(cfg))
    print(json.dumps({"handle": cfg["handle"], "out": a.out, "fiverr": {k: fv.get(k) for k in ("orders_completed", "rating", "repeat_buyers", "active_gigs")}}))


if __name__ == "__main__":
    main()
