"""Ad panel cards (trading bots, relaymsg, gomm, Fryway) and the projects grid, from data/projects.json.
Usage: python3 scripts/panels.py [--data data/projects.json] [--out assets]
New live project or feature: edit data/projects.json, the daily workflow re-renders the cards."""
import argparse, json, os
from cardkit import E, foot, head, write

W, H = 390, 236
ACCENT = {"trading": "#ffb020", "relay": "#7c8cff", "gomm": "#3fd0ff", "game": "#ff7a45"}
STATUS = {"live": "var(--c1)", "beta": "var(--gold)", "dev": "var(--mut)"}


def chip(x, y, label, col="var(--c1)"):
    w = 14 + len(label) * 6.6
    return (f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="20" rx="10" fill="{col}" fill-opacity=".14" stroke="{col}" stroke-opacity=".7"/>'
            f'<text x="{x + w / 2:.1f}" y="{y + 14}" text-anchor="middle" class="xs t" data-flat="1">{E(label)}</text>', w)


def scene(kind, x, y, w, h):
    """Small original loop in a framed box (transform/opacity only, finished look when static)."""
    s = [f'<rect x="{x + 3}" y="{y + 4}" width="{w}" height="{h}" rx="10" fill="var(--tside)"/>'
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="var(--tile)" stroke="var(--line)"/>']
    if kind == "trading":
        hs = [(30, 18), (22, 30), (40, 14), (34, 26), (50, 20), (44, 34), (62, 22)]
        for i, (top, ln) in enumerate(hs):
            cx = x + 16 + i * 16; up = i % 3 != 1; col = "var(--c1)" if up else "var(--mut)"
            yy = y + h - 16 - top
            s.append(f'<g class="fade" style="animation-delay:{.2 + i * .12:.2f}s"><path d="M{cx} {yy - 8}V{yy + ln + 8}" stroke="{col}"/>'
                     f'<rect x="{cx - 4}" y="{yy}" width="8" height="{ln}" rx="1.5" fill="{col}" fill-opacity="{.9 if up else .4}"/></g>')
        pts = " ".join(f"{x + 16 + i * 16},{y + h - 22 - t[0] - 4}" for i, t in enumerate(hs))
        s.append(f'<polyline points="{pts}" fill="none" stroke="var(--fg)" stroke-width="1.4" stroke-dasharray="1200" class="draw"/>')
        bx, by = x + 16 + 6 * 16, y + h - 22 - 62 - 4
        s.append(f'<circle cx="{bx}" cy="{by}" r="4" fill="var(--c1)" class="dot"/>'
                 f'<rect x="{bx - 46}" y="{by - 26}" width="40" height="18" rx="5" fill="var(--c1)" fill-opacity=".2" stroke="var(--c1)" class="blink"/>'
                 f'<text x="{bx - 26}" y="{by - 13}" text-anchor="middle" class="xs a" data-flat="1">SIGNAL</text>')
    elif kind == "relay":
        a, c, b1, b2 = (x + 22, y + h / 2), (x + w / 2, y + h / 2), (x + w - 22, y + 30), (x + w - 22, y + h - 30)
        for p, q in ((a, c), (c, b1), (c, b2)):
            s.append(f'<path d="M{p[0]:.0f} {p[1]:.0f}L{q[0]:.0f} {q[1]:.0f}" stroke="var(--line)" stroke-width="2"/>'
                     f'<path d="M{p[0]:.0f} {p[1]:.0f}L{q[0]:.0f} {q[1]:.0f}" stroke="var(--c1)" stroke-width="2" class="flow"/>')
        for (px, py), lab in ((a, "IN"), (b1, "OUT"), (b2, "OUT")):
            s.append(f'<rect x="{px - 17:.0f}" y="{py - 11:.0f}" width="34" height="22" rx="6" fill="var(--bg2)" stroke="var(--c1)"/>'
                     f'<text x="{px:.0f}" y="{py + 4:.0f}" text-anchor="middle" class="xs t" data-flat="1">{lab}</text>')
        s.append(f'<circle cx="{c[0]:.0f}" cy="{c[1]:.0f}" r="18" fill="var(--bg2)" stroke="var(--c1)" stroke-width="2"/>'
                 f'<g transform="translate({c[0]:.0f},{c[1]:.0f})"><g class="spinr" style="transform-box:fill-box;transform-origin:center"><circle r="24" fill="none" stroke="var(--c1)" stroke-dasharray="10 8" stroke-opacity=".7"/></g></g>'
                 f'<text x="{c[0]:.0f}" y="{c[1] + 4:.0f}" text-anchor="middle" class="xs a" data-flat="1">BOT</text>')
        dx = c[0] - a[0] - 22
        s.append(f'<style>.rm{{animation:rm 3s ease-in-out infinite}}@keyframes rm{{0%{{transform:translateX(0);opacity:0}}15%,70%{{opacity:1}}100%{{transform:translateX({dx:.0f}px);opacity:0}}}}</style>'
                 f'<g class="rm"><rect x="{a[0] + 12:.0f}" y="{a[1] - 18:.0f}" width="14" height="10" rx="2" fill="var(--c1)"/><path d="M{a[0] + 12:.0f} {a[1] - 18:.0f}l7 5 7-5" stroke="var(--bg1)" fill="none"/></g>')
    elif kind == "gomm":
        for i in range(3):
            ry = y + 18 + i * 30
            s.append(f'<rect x="{x + 16}" y="{ry}" width="{w - 32}" height="22" rx="4" fill="var(--bg2)" stroke="var(--line)"/>'
                     f'<path d="M{x + 60} {ry + 11}H{x + w - 26}" stroke="var(--line)" stroke-width="6" stroke-dasharray="2 3"/>')
            for j in range(3):
                s.append(f'<circle cx="{x + 26 + j * 9}" cy="{ry + 11}" r="2.6" fill="var(--c1)" class="blink" style="animation-delay:-{(i * 3 + j) * .37:.2f}s"/>')
        s.append(f'<path d="M{x + 16} {y + h - 16}' + "".join(f'L{x + 16 + k * 13} {y + h - 16 - (6 if k % 4 == 2 else 0) - (k % 2) * 3}' for k in range(1, 9))
                 + f'" fill="none" stroke="var(--c1)" stroke-width="1.6" stroke-dasharray="1200" class="draw"/>'
                 f'<text x="{x + w - 16}" y="{y + h - 14}" text-anchor="end" class="xs m" data-flat="1">UP</text>')
    else:  # game: phone controller sends a tap, the pan on the screen flips a pixel egg
        px, py = x + 14, y + 22
        s.append(f'<rect x="{px}" y="{py}" width="34" height="58" rx="6" fill="var(--bg2)" stroke="var(--c1)" stroke-width="1.6"/>'
                 f'<path d="M{px + 9} {py + 24}h8M{px + 13} {py + 20}v8" stroke="var(--fg)" stroke-width="2.4"/>'
                 f'<circle cx="{px + 25}" cy="{py + 38}" r="4.5" fill="var(--c1)" class="dot"/>'
                 f'<path d="M{px + 38} {py + 30}H{x + 66}" stroke="var(--c1)" stroke-width="2" class="flow"/>')
        sx, sy, sw, sh = x + 68, y + 14, w - 82, h - 28
        s.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="4" fill="var(--bg1)" stroke="var(--line)" stroke-width="2"/>')
        for k in range(0, sw - 8, 8):
            s.append(f'<rect x="{sx + 4 + k}" y="{sy + sh - 14}" width="7" height="7" fill="var(--line)"/>')
        cx, cy = sx + sw / 2, sy + sh - 30
        s.append(f'<rect x="{cx - 20:.0f}" y="{cy:.0f}" width="40" height="6" fill="var(--fx)"/><rect x="{cx + 20:.0f}" y="{cy + 1:.0f}" width="16" height="4" fill="var(--fx)"/>'
                 f'<style>.eg{{animation:eg 2.4s ease-in-out infinite}}@keyframes eg{{0%,40%,100%{{transform:translateY(0)}}20%{{transform:translateY(-26px)}}}}</style>'
                 f'<g class="eg"><rect x="{cx - 8:.0f}" y="{cy - 8:.0f}" width="16" height="8" fill="#f5f7fa"/><rect x="{cx - 3:.0f}" y="{cy - 7:.0f}" width="6" height="6" fill="var(--c1)"/></g>'
                 f'<rect x="{sx + 8}" y="{sy + 8}" width="6" height="6" fill="var(--c1)" class="blink"/><rect x="{sx + 18}" y="{sy + 8}" width="6" height="6" fill="var(--c1)" class="blink" style="animation-delay:-.6s"/>')
    return "".join(s)


def panel(p, out):
    uid = "p" + p["slug"][:3]
    sub = p["tag"] + (" · " + p["url"].replace("https://", "") if p.get("url") else "")
    s = [head(W, H, p["title"], sub, uid, theme={"c1": ACCENT.get(p["kind"], "#3fd0ff")}, bg=False, char_kind=p.get("char"))]
    st = p.get("status", "")
    if st:
        c, cw = chip(0, 22, st.upper(), STATUS.get(st, "var(--c1)"))
        s.append(f'<g transform="translate({W - 22 - cw:.1f},0)">{c}</g>')
    for i, pt in enumerate(p["points"][:3]):
        yy = 96 + i * 30
        s.append(f'<g class="fade" style="animation-delay:{.2 + i * .15:.2f}s"><path d="M28 {yy - 4}l4 4 7-8" stroke="var(--c1)" stroke-width="2.2" fill="none" stroke-linecap="round"/>'
                 f'<text x="46" y="{yy}" class="sm t">{E(pt)}</text></g>')
    x = 28
    for lab in p.get("chips", [])[:4]:
        c, cw = chip(x, 180, lab, "var(--c2)")
        s.append(c); x += cw + 6
    # scene sits right of the text column, under the header
    s.append(f'<g transform="translate(0,0)">{scene(p["kind"], W - 134, 76, 112, 92)}</g>' if p["kind"] else "")
    write(os.path.join(out, f"panel-{p['slug']}.svg"), "".join(s) + foot(W, H, uid))


def projects(items, out):
    PW, rows = 800, (len(items) + 1) // 2
    PH = 96 + rows * 58
    uid = "pj"
    s = [head(PW, PH, "Projects", "What we are building now · updated daily", uid, bg=False)]
    for i, it in enumerate(items):
        x, y = 28 + (i % 2) * 376, 84 + (i // 2) * 58
        col = STATUS.get(it.get("status"), "var(--mut)")
        s.append(f'<g class="fade" style="animation-delay:{.1 + i * .08:.2f}s">'
                 f'<rect x="{x + 3}" y="{y + 4}" width="364" height="48" rx="9" fill="var(--tside)"/>'
                 f'<rect x="{x}" y="{y}" width="364" height="48" rx="9" fill="var(--tile)" stroke="var(--line)"/>'
                 f'<rect x="{x}" y="{y + 10}" width="3" height="28" rx="1.5" fill="{col}"/>'
                 f'<text x="{x + 14}" y="{y + 20}" class="sm t">{E(it["name"])}</text>'
                 f'<text x="{x + 14}" y="{y + 38}" class="xs m">{E(it["what"])}</text>'
                 f'<text x="{x + 352}" y="{y + 20}" text-anchor="end" class="xs" style="fill:{col}" data-flat="1">{E(it.get("status", "").upper())}</text></g>')
    write(os.path.join(out, "projects.svg"), "".join(s) + foot(PW, PH, uid))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--data", default="data/projects.json"); ap.add_argument("--out", default="assets")
    a = ap.parse_args(); d = json.load(open(a.data))
    os.makedirs(a.out, exist_ok=True)
    for p in d.get("panels", []):
        panel(p, a.out)
    projects(d.get("projects", []), a.out)


if __name__ == "__main__":
    main()
