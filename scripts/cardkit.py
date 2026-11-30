"""Shared building blocks for the animated SVG cards (CSS animation only, no JavaScript, no filters).

Black/graphite theme with ONE accent colour, high-contrast text (WCAG AA), layered 3D panels,
extruded numerals and a faint looping factory background that stops under prefers-reduced-motion.

Rendering rules learnt the hard way:
 * No CSS custom properties: rsvg/librsvg ignores var(), so text fell back to black. Cards are written
   with var(--x) tokens for readability and write() substitutes literal colours.
 * No SVG filters and no SMIL count-ups: they made browsers hang and tripled the file size.
 * Every animation starts from the finished look (keyframes use `from` only), so static renderers
   and reduced-motion users still see the complete card.
"""
import html, math, re

E = html.escape

DEFAULT_THEME = dict(c1="#3fd0ff")   # only c1 (the accent) is used; other keys in old configs are ignored
_cur = dict(DEFAULT_THEME)


def _mix(a, b, t):
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]; pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


def palette(theme=None):
    acc = (theme or {}).get("c1") or DEFAULT_THEME["c1"]
    return dict(bg1="#050607", bg2="#111418", fg="#f5f7fa", mut="#b4bdca", ext=_mix(acc, "#000000", .62),
                line="#2b323b", tile="#0f1216", tside="#07080a", fx="#566170",
                c1=acc, c2="#d3dae4", c3=acc, c4=_mix(acc, "#ffffff", .25), gold=_mix(acc, "#ffffff", .5))


def css():
    return """<style>
text{font-family:'Segoe UI',Inter,system-ui,-apple-system,'Helvetica Neue',Helvetica,Arial,sans-serif;font-variant-numeric:tabular-nums}
.t{fill:var(--fg)}.m{fill:var(--mut)}.a{fill:var(--c1)}.g{fill:var(--c1)}
.h{font-size:13px;letter-spacing:.14em;font-weight:700}.big{font-size:34px;font-weight:800;fill:url(#nf)}.sm{font-size:13px;font-weight:600}.lb{font-size:12px;letter-spacing:.08em;font-weight:700}.xs{font-size:12px;font-weight:600;letter-spacing:.03em}
.sweep{animation:sw 7s ease-in-out infinite}
@keyframes sw{0%{transform:translateX(-340px)}60%,100%{transform:translateX(1000px)}}
.glow{animation:gl 4s ease-in-out infinite}
@keyframes gl{0%,100%{opacity:.6}50%{opacity:1}}
.draw{animation:dr 2s .3s ease-out backwards}
@keyframes dr{from{stroke-dashoffset:1200}}
.fade{animation:fi .7s ease-out backwards}
@keyframes fi{from{opacity:0}}
.grow{animation:gw 1.1s ease-out backwards;transform-box:fill-box;transform-origin:0 50%}
@keyframes gw{from{transform:scaleX(0)}}
.dot{animation:pl 2.4s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes pl{0%,100%{transform:scale(1)}50%{transform:scale(1.6)}}
.fx *{transform-box:fill-box}
.spin{animation:spin 12s linear infinite;transform-origin:center}.spinr{animation:spin 8s linear infinite reverse;transform-origin:center}
@keyframes spin{to{transform:rotate(360deg)}}
.belt{stroke-dasharray:6 8;animation:belt 1.4s linear infinite}
@keyframes belt{to{stroke-dashoffset:-14}}
.flow{stroke-dasharray:3 9;animation:flow 2.6s linear infinite}
@keyframes flow{to{stroke-dashoffset:-24}}
.pkg{animation:pkg 12s linear infinite}
.fx .arm{animation:arm 3.6s ease-in-out infinite;transform-box:view-box;transform-origin:0 0}.fx .arm2{animation:arm2 3.6s ease-in-out infinite;transform-box:view-box;transform-origin:0 0}
@keyframes arm{0%,100%{transform:rotate(-28deg)}50%{transform:rotate(22deg)}}
@keyframes arm2{0%,100%{transform:rotate(40deg)}50%{transform:rotate(-10deg)}}
.trol{animation:trol 8s ease-in-out infinite alternate}
.blink{animation:blink 1.8s steps(2,jump-none) infinite}
@keyframes blink{0%{opacity:.25}100%{opacity:1}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>"""


def gear_path(cx, cy, r, teeth):
    pts = []
    ri, ro = r * 0.78, r
    for i in range(teeth * 4):
        a = 2 * math.pi * i / (teeth * 4)
        rr = ro if i % 4 in (1, 2) else ri
        pts.append(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}")
    return "M" + " L".join(pts) + f" Z M{cx + r * .3:.1f},{cy:.1f} A{r * .3:.1f},{r * .3:.1f} 0 1 0 {cx - r * .3:.1f},{cy:.1f} A{r * .3:.1f},{r * .3:.1f} 0 1 0 {cx + r * .3:.1f},{cy:.1f} Z"


def factory(w, h, uid, opacity=0.20):
    """Faint looping factory scene (conveyor, two robot arms, gears, crane, building) behind the content.
    Roughly 20 animated elements in total; all CSS, all paused by prefers-reduced-motion."""
    fl = h - 16; by = fl - 28; bx1 = w * 0.62
    s = [f'<g class="fx" opacity="{opacity}" aria-hidden="true">']
    s.append(f'<path d="M0 {h*0.30:.0f}H{w*0.36:.0f}V{h*0.40:.0f}H{w*0.58:.0f}" fill="none" stroke="var(--fx)" stroke-width="5" stroke-linecap="round"/>'
             f'<path d="M0 {h*0.30:.0f}H{w*0.36:.0f}V{h*0.40:.0f}H{w*0.58:.0f}" fill="none" stroke="var(--c1)" stroke-width="2" class="flow"/>')
    s.append(f'<path d="M0 {fl}H{w}" stroke="var(--fx)" stroke-width="2"/>')
    s.append(f'<rect x="-4" y="{by}" width="{bx1+4:.0f}" height="10" rx="5" fill="var(--tside)" stroke="var(--fx)" stroke-width="1.5"/>')
    s.append(f'<path d="M0 {by+1}H{bx1-4:.0f}" stroke="var(--c1)" stroke-width="2" class="belt"/>')
    s.append("".join(f'<circle cx="{x}" cy="{by+5}" r="3.5" fill="none" stroke="var(--fx)" stroke-width="1.5"/>' for x in range(14, int(bx1) - 6, 34)))
    for x in (30, bx1 * .5, bx1 - 30):
        s.append(f'<path d="M{x:.0f} {by+10}V{fl}" stroke="var(--fx)" stroke-width="2"/>')
    s.append(f'<style>@keyframes pkg{{0%{{transform:translateX(-40px)}}100%{{transform:translateX({bx1:.0f}px)}}}}'
             f'@keyframes trol{{0%{{transform:translateX(0)}}100%{{transform:translateX({w*0.14:.0f}px)}}}}</style>')
    for i in range(3):
        c = "var(--c1)" if i % 2 == 0 else "var(--c2)"
        s.append(f'<g class="pkg" style="animation-delay:-{i*4:.0f}s"><rect x="0" y="{by-15}" width="18" height="15" rx="2" fill="var(--tile)" stroke="{c}" stroke-width="1.5"/>'
                 f'<path d="M0 {by-15}l5 -5h18l-5 5z" fill="{c}" opacity=".5"/><path d="M18 {by-15}l5 -5v15l-5 5z" fill="{c}" opacity=".3"/></g>')
    for j, ax in enumerate((w * 0.18, w * 0.42)):
        d = f"animation-delay:-{j*1.8:.1f}s"
        s.append(f'<g><rect x="{ax-14:.0f}" y="{fl-8}" width="28" height="8" rx="2" fill="var(--tside)" stroke="var(--fx)" stroke-width="1.5"/>'
                 f'<rect x="{ax-5:.0f}" y="{by-58}" width="10" height="{fl-by+50}" rx="3" fill="var(--tside)" stroke="var(--fx)" stroke-width="1.5"/>'
                 f'<circle cx="{ax:.0f}" cy="{by-58}" r="6" fill="var(--tside)" stroke="var(--c2)" stroke-width="1.5"/>'
                 f'<g transform="translate({ax:.0f},{by-58})"><g class="arm" style="{d}">'
                 f'<rect x="0" y="-4" width="46" height="8" rx="4" fill="var(--tside)" stroke="var(--fx)" stroke-width="1.5"/>'
                 f'<g transform="translate(46,0)"><g class="arm2" style="{d}"><circle r="4.5" fill="var(--tside)" stroke="var(--c2)" stroke-width="1.5"/>'
                 f'<rect x="0" y="-3" width="34" height="6" rx="3" fill="var(--tside)" stroke="var(--fx)" stroke-width="1.5"/>'
                 f'<path d="M34 -7v14M34 -7h6M34 7h6" stroke="var(--c1)" stroke-width="2" fill="none"/></g></g></g></g></g>')
    for gx, gy, r, n, cl in ((w * 0.58, h * 0.56, 22, 10, "spin"), (w * 0.58 + 33, h * 0.56 + 14, 14, 8, "spinr")):
        s.append(f'<path d="{gear_path(gx, gy, r, n)}" fill="var(--tside)" fill-rule="evenodd" stroke="var(--fx)" stroke-width="1.5" class="{cl}"/>')
    bw, bh, cols, rows = 22, 16, 4, 6
    x0 = w - 40 - cols * (bw + 3)
    for r_ in range(rows):
        for c_ in range(cols):
            i = r_ * cols + c_
            x = x0 + c_ * (bw + 3); y = fl - (r_ + 1) * (bh + 3)
            col = "var(--c1)" if (i * 7) % 5 == 0 else "var(--fx)"
            s.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="1.5" fill="var(--tside)" stroke="{col}" stroke-width="1.2"/>')
    mx = x0 - 26; top = fl - rows * (bh + 3) - 46
    s.append(f'<path d="M{mx} {fl}V{top}M{mx-6} {fl}V{top+6}M{mx-30} {top}H{w-14}" stroke="var(--fx)" stroke-width="2.5" fill="none"/>')
    s.append(f'<g class="trol"><rect x="{mx+8}" y="{top-3}" width="14" height="6" fill="var(--c2)"/><path d="M{mx+15} {top+3}V{top+40}" stroke="var(--fx)"/>'
             f'<rect x="{mx+5}" y="{top+40}" width="20" height="13" rx="1.5" fill="var(--tside)" stroke="var(--c1)" stroke-width="1.2"/></g>')
    for i, (lx, ly) in enumerate(((w * .30, h * .30 - 6), (w * .50, by - 70), (w * .05, fl - 10), (mx - 3, top - 5))):
        s.append(f'<circle cx="{lx:.0f}" cy="{ly:.0f}" r="2.5" fill="var(--c1)" class="blink" style="animation-delay:-{i*.45:.2f}s"/>')
    s.append('</g>')
    return "".join(s)


def mask_uid(u, keep=3):
    """Short masked Bybit UID: 12345678 -> '123•••678' (first and last `keep` digits)."""
    u = re.sub(r"\D", "", str(u))
    return u if len(u) <= keep * 2 else u[:keep] + "•••" + u[-keep:]


def city_bg(w, h, uid, opacity=0.22):
    """Transparent thin-line city: buildings rise one after another (scaleY), hold, then all collapse
    (fall and fade); 12 s loop. An original rotating AI core (abstract ring and nodes, no company logo)
    sits in the middle. Static / reduced-motion view = finished city. Only transform and opacity animate."""
    base = h - 8
    n = max(10, int(w / 58))
    seq = [38, 70, 52, 96, 60, 84, 44, 76, 56, 104, 48, 80, 64, 90, 42, 72, 58, 86]
    bw = w / n
    b = []
    for i in range(n):
        bh = seq[i % len(seq)] * (h / 300) ** .5
        x = i * bw + 3
        d = (i * 0.17) % 2.4
        cls = f'class="cb{uid}" style="animation-delay:{d:.2f}s"'
        b.append(f'<g {cls}><rect x="{x:.1f}" y="{base-bh:.1f}" width="{bw-8:.1f}" height="{bh:.1f}" fill="none" stroke="var(--c1)" stroke-width="1"/>'
                 f'<path d="M{x+(bw-8)/2:.1f} {base-bh+8:.1f}V{base-3:.1f}" stroke="var(--c1)" stroke-opacity=".7" stroke-width="{max(4, (bw-8)*.5):.1f}" stroke-dasharray="1.5 6" fill="none"/></g>')
    cx, cy = w / 2, h / 2
    core = (f'<g transform="translate({cx:.0f},{cy:.0f})"><g class="spin{uid}" style="transform-box:fill-box;transform-origin:center">'
            '<circle r="46" fill="none" stroke="var(--c1)" stroke-width="1.2" stroke-dasharray="70 30 12 30"/>'
            '<circle r="32" fill="none" stroke="var(--c1)" stroke-width="1" stroke-opacity=".7"/>'
            '<polygon points="0,-20 17.3,-10 17.3,10 0,20 -17.3,10 -17.3,-10" fill="none" stroke="var(--c1)" stroke-width="1.6"/>'
            '<circle r="6" fill="var(--c1)"/>'
            '<path d="M0 -6V-20M5.2 3L17.3 10M-5.2 3L-17.3 10" stroke="var(--c1)" stroke-width="1.2"/>'
            '<circle cx="0" cy="-46" r="3" fill="var(--c1)"/><circle cx="39.8" cy="23" r="3" fill="var(--c1)"/><circle cx="-39.8" cy="23" r="3" fill="var(--c1)"/>'
            '</g></g>')
    st = (f'<style>.cb{uid}{{animation:cb{uid} 12s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 100%}}'
          f'@keyframes cb{uid}{{0%{{transform:translateY(0) scaleY(0);opacity:1}}30%,68%{{transform:translateY(0) scaleY(1);opacity:1}}'
          f'80%{{transform:translateY(26px) scaleY(.7);opacity:0}}100%{{transform:translateY(0) scaleY(0);opacity:0}}}}'
          f'.spin{uid}{{animation:spin 30s linear infinite}}</style>')
    return (f'<g opacity="{opacity}" aria-hidden="true">{st}<path d="M0 {base}H{w}" stroke="var(--c1)" stroke-opacity=".6"/>'
            + "".join(b) + core + '</g>')


_CHARS = ("stick", "bot", "poly")


def chars_defs(uid, kind=None):
    """Three original characters as <symbol>s (20x28 box): stickman, boxy AI bot, low-poly triangle figure.
    Legs swing via CSS (rotate around the hip, origin 0 0 of a translated group)."""
    lg = f'style="transform-box:view-box;transform-origin:0 0"'
    stick = ('<symbol id="ch-stick%s" viewBox="0 0 20 28"><g fill="none" stroke="var(--fg)" stroke-width="1.8" stroke-linecap="round">'
             '<circle cx="10" cy="5" r="3.6"/><path d="M10 9V18M10 11L5.5 15M10 11L14.5 15"/>'
             '<g transform="translate(10,18)"><path class="lgA%s" %s d="M0 0L-3 9"/><path class="lgB%s" %s d="M0 0L3 9"/></g></g></symbol>') % (uid, uid, lg, uid, lg)
    bot = ('<symbol id="ch-bot%s" viewBox="0 0 20 28"><g stroke="var(--c1)" stroke-width="1.4" fill="var(--tile)">'
           '<path d="M10 1V4" fill="none"/><circle cx="10" cy="1" r="1" fill="var(--c1)"/><rect x="4" y="4" width="12" height="9" rx="2"/>'
           '<rect x="5" y="14" width="10" height="7" rx="1.5"/><path d="M5 16L2 20M15 16L18 20" fill="none"/>'
           '<g transform="translate(7,21)"><rect class="lgA%s" %s x="-1.5" y="0" width="3" height="6" rx="1"/></g><g transform="translate(13,21)"><rect class="lgB%s" %s x="-1.5" y="0" width="3" height="6" rx="1"/></g></g>'
           '<circle cx="7.5" cy="8.5" r="1.3" fill="var(--c1)"/><circle cx="12.5" cy="8.5" r="1.3" fill="var(--c1)"/></symbol>') % (uid, uid, lg, uid, lg)
    poly = ('<symbol id="ch-poly%s" viewBox="0 0 20 28"><g stroke="var(--c1)" stroke-width=".8" stroke-linejoin="round">'
            '<polygon points="10,1 14,8 6,8" fill="var(--c1)" fill-opacity=".85"/><polygon points="6,8 14,8 10,19" fill="var(--c1)" fill-opacity=".45"/>'
            '<polygon points="6,8 10,19 2,14" fill="var(--c1)" fill-opacity=".25"/><polygon points="14,8 18,14 10,19" fill="var(--c1)" fill-opacity=".6"/>'
            '<g transform="translate(10,19)"><polygon class="lgA%s" %s points="0,0 -1,9 -5,9" fill="var(--c1)" fill-opacity=".5"/><polygon class="lgB%s" %s points="0,0 5,9 1,9" fill="var(--c1)" fill-opacity=".7"/></g></g></symbol>') % (uid, uid, lg, uid, lg)
    kind = kind or _CHARS[sum(map(ord, uid)) % 3]
    return f'<defs>{ {"stick": stick, "bot": bot, "poly": poly}[kind] }</defs>'


def walker(w, h, uid, kind=None, rev=False, opacity=0.6):
    """One character walking in from the card edge along the bottom, crossing and leaving (24 s loop, mostly
    off-card). Static view: character off-screen. kind: stick | bot | poly (default picked from uid)."""
    kind = kind or _CHARS[sum(map(ord, uid)) % 3]
    a, b = (w + 30, -40) if rev else (-40, w + 30)
    st = (f'<style>.wk{uid}{{animation:wk{uid} 24s linear infinite}}@keyframes wk{uid}{{0%{{transform:translateX({a}px)}}46%,100%{{transform:translateX({b}px)}}}}'
          f'.lgA{uid}{{animation:lg{uid} .7s ease-in-out infinite alternate}}.lgB{uid}{{animation:lg{uid} .7s ease-in-out infinite alternate-reverse}}'
          f'@keyframes lg{uid}{{from{{transform:rotate(-26deg)}}to{{transform:rotate(26deg)}}}}</style>')
    flip = f'translate(20,0) scale(-1,1)' if rev else ''
    return (f'{st}<g opacity="{opacity}" aria-hidden="true"><g transform="translate(0,{h-31})"><g class="wk{uid}" style="transform:translateX({a}px)">'
            f'<g transform="{flip}"><use href="#ch-{kind}{uid}" width="20" height="28"/></g></g></g></g>')



def head(w, h, title, sub, uid, stamp="", theme=None, bg=True, logo=None, city=True, char=True, char_kind=None):
    global _cur
    _cur = dict(DEFAULT_THEME, **(theme or {}))
    live = (f'<circle cx="{w-30}" cy="32" r="4" fill="var(--c1)" class="dot"/><text x="{w-42}" y="36" text-anchor="end" class="sm m">live · {E(stamp)}</text>' if stamp else "")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w+28}" height="{h+50}" viewBox="0 0 {w+28} {h+50}" role="img" aria-label="{E(title)}">
<title>{E(title)}</title>{css()}
<defs>
<linearGradient id="bg{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#14181d"/><stop offset=".5" stop-color="var(--bg2)"/><stop offset="1" stop-color="var(--bg1)"/></linearGradient>
<linearGradient id="ac{uid}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="var(--c1)" stop-opacity="0"/><stop offset=".2" stop-color="var(--c1)"/><stop offset=".8" stop-color="var(--c1)"/><stop offset="1" stop-color="var(--c1)" stop-opacity="0"/></linearGradient>
<linearGradient id="sw{uid}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".05"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="ar{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--c1)" stop-opacity=".35"/><stop offset="1" stop-color="var(--c1)" stop-opacity="0"/></linearGradient>
<linearGradient id="sc{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--bg1)" stop-opacity=".8"/><stop offset=".4" stop-color="var(--bg1)" stop-opacity=".4"/><stop offset="1" stop-color="var(--bg1)" stop-opacity=".15"/></linearGradient>
<linearGradient id="gl{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".10"/><stop offset=".5" stop-color="#fff" stop-opacity=".02"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="tf{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a1f26"/><stop offset="1" stop-color="#0c0f13"/></linearGradient>
<linearGradient id="ed{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".5"/><stop offset=".4" stop-color="#fff" stop-opacity=".12"/><stop offset="1" stop-color="var(--c1)" stop-opacity=".45"/></linearGradient>
<linearGradient id="nf" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#cfd6e0"/></linearGradient>
<radialGradient id="rg{uid}" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="var(--c1)" stop-opacity=".30"/><stop offset="1" stop-color="var(--c1)" stop-opacity="0"/></radialGradient>
<clipPath id="cp{uid}"><rect width="{w}" height="{h}" rx="16"/></clipPath>
<pattern id="gr{uid}" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="#fff" stroke-width=".5" opacity=".05"/><circle cx="12" cy="12" r=".6" fill="#fff" opacity=".10"/></pattern>
</defs>
<g transform="translate(8,24) skewY(-1)">
<rect x="-6" y="14" width="{w+22}" height="{h+14}" rx="22" fill="#000" opacity=".16"/><rect x="-2" y="10" width="{w+14}" height="{h+10}" rx="19" fill="#000" opacity=".24"/><rect x="2" y="9" width="{w+8}" height="{h+3}" rx="17" fill="#000" opacity=".4"/>
<rect x="6" y="9" width="{w}" height="{h}" rx="16" fill="#08090b" stroke="#1d232a"/>
<rect x="3" y="4.5" width="{w}" height="{h}" rx="16" fill="#0d1014" stroke="var(--c1)" stroke-opacity=".30"/>
<g clip-path="url(#cp{uid})">
<rect width="{w}" height="{h}" fill="url(#bg{uid})"/><rect width="{w}" height="{h}" fill="url(#gr{uid})"/>
{factory(w, h, uid) if bg else ""}
{city_bg(w, h, uid) if city else ""}{chars_defs(uid, char_kind) + walker(w, h, uid, char_kind, rev=bool(sum(map(ord, uid)) % 2)) if char else ""}
<rect width="{w}" height="{h}" fill="url(#sc{uid})"/>
<ellipse cx="{w-40}" cy="-10" rx="260" ry="120" fill="url(#rg{uid})" class="glow"/><ellipse cx="30" cy="{h+10}" rx="220" ry="90" fill="url(#rg{uid})" opacity=".6"/>
<rect x="0" y="0" width="{w}" height="2.5" fill="url(#ac{uid})"/>
{logo if logo else f'<text x="28" y="38" class="h a">{E(title.upper())}</text>'}
<text x="28" y="60" class="sm m">{E(sub)}</text>
{live}
<rect class="sweep" x="0" y="0" width="260" height="{h}" fill="url(#sw{uid})"/>'''


def foot(w, h, uid):
    return (f'<rect width="{w}" height="{h*0.38:.0f}" fill="url(#gl{uid})"/></g>'
            f'<rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" rx="16" fill="none" stroke="url(#ed{uid})" stroke-width="1.5"/>'
            f'<path d="M20 1.6H{w-20}" stroke="#fff" stroke-opacity=".55" stroke-width="1"/></g></svg>')


def counter(x, y, final, delay, cls="big t", anchor=None):
    """Static value (a SMIL count-up tripled file size and stalled browsers)."""
    ta = f' text-anchor="{anchor}"' if anchor else ""
    return f'<text x="{x}" y="{y}" class="{cls}"{ta}>{E(final)}</text>'


def tile(x, y, w, h, label, value, delay, color, uid, note=None):
    return (f'<g class="fade" style="animation-delay:{delay:.2f}s">'
            f'<rect x="{x+4}" y="{y+6}" width="{w}" height="{h}" rx="10" fill="#000" opacity=".5"/>'
            f'<rect x="{x+3}" y="{y+4}" width="{w}" height="{h}" rx="10" fill="var(--tside)" stroke="#1d232a"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="url(#tf{uid})" stroke="#2f3741"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h*0.5:.0f}" rx="10" fill="url(#gl{uid})"/>'
            f'<path d="M{x+10} {y+.8}H{x+w-10}" stroke="#fff" stroke-opacity=".5"/>'
            f'<rect x="{x}" y="{y+h-3}" width="{w*0.4:.0f}" height="3" rx="1.5" fill="var(--c1)"/>'
            f'<ellipse cx="{x+60}" cy="{y+h-22}" rx="80" ry="22" fill="url(#rg{uid})" opacity=".7"/>'
            f'<text x="{x+16}" y="{y+27}" class="lb m">{E(label.upper())}</text>'
            + (f'<text x="{x+w-14}" y="{y+h-22}" text-anchor="end" class="xs m">{E(note)}</text>' if note else "")
            + f'<text x="{x+16}" y="{y+h-20}" class="big t">{E(value)}</text></g>')


# ---- Fiverr wordmark: lowercase "fiverr" + green dot (brand green #1DBF73), drawn as text so it stays crisp.
def fiverr_logo(x, y, size=30, word="#f5f7fa", dot="#1dbf73", depth=3):
    """Fiverr wordmark, baseline at (x, y). The dot is a tspan so it always sits right after the word.
    A few dark copies give it the same extruded 3D look as the titles."""
    f = (f'font-family="Arial Black,Arial,Helvetica,sans-serif" font-size="{size}" font-weight="900" '
         f'letter-spacing="{-size*0.03:.2f}" data-flat="1"')
    o = [f'<text x="{x+i*.6:.1f}" y="{y+i*.8:.1f}" {f} fill="#0a3d25">fiverr.</text>' for i in range(depth, 0, -1)]
    o.append(f'<text x="{x}" y="{y}" {f} fill="{word}">fiverr<tspan fill="{dot}">.</tspan></text>')
    return f'<g role="img" aria-label="Fiverr">{"".join(o)}</g>'


# ---- Bybit wordmark (official SVG from Wikimedia Commons "File:Bybit Logo.svg", viewBox 13547x4513; paths unchanged).
# Letters were #15182A for light backgrounds; they are drawn white here because every card is black.
BYBIT_ORANGE = "#F7A600"
_BYBIT_LETTERS = ('<path d="M1500 4514l-1500 0 0 -3481 1440 0c700,0 1107,381 1107,978 0,386 -262,636 -443,719 216,98 493,318 493,782 0,650 -458,1002 -1097,1002zm-116 -2875l0 0 -685 0 0 802 685 0c297,0 463,-161 463,-401 0,-239 -166,-401 -463,-401zm45 1413l0 0 -730 0 0 856 730 0c317,0 468,-195 468,-430 0,-235 -151,-425 -468,-425z"/>'
                  '<polygon points="4732,3086 4732,4514 4037,4514 4037,3086 2960,1033 3720,1033 4389,2436 5049,1033 5809,1033 "/>'
                  '<path d="M7793 4514l-1500 0 0 -3481 1440 0c700,0 1107,381 1107,978 0,386 -262,636 -443,719 216,98 493,318 493,782 0,650 -458,1002 -1097,1002zm-116 -2875l0 0 -685 0 0 802 685 0c297,0 463,-161 463,-401 0,-239 -166,-401 -463,-401zm45 1413l0 0 -730 0 0 856 730 0c317,0 468,-195 468,-430 0,-235 -151,-425 -468,-425z"/>'
                  '<polygon points="12610,1639 12610,4514 11911,4514 11911,1639 10974,1639 10974,1033 13547,1033 13547,1639 "/>')
_BYBIT_I = '<polygon points="9655,3480 9655,-1 10355,-1 10355,3480 "/>'
BYBIT_RATIO = 4514 / 13547


def bybit_logo(x, y, w, letters="#f5f7fa", i_col=BYBIT_ORANGE, extra=""):
    """Inline Bybit wordmark with its top-left corner at (x, y), width w."""
    k = w / 13547
    return (f'<g transform="translate({x:.2f},{y:.2f}) scale({k:.5f}){extra}"><g fill="{letters}">{_BYBIT_LETTERS}</g>'
            f'<g fill="{i_col}">{_BYBIT_I}</g></g>')


def bybit_mockup(x, y, w, h, uid, logo_w=None):
    """Tilted 3D slab with the Bybit wordmark: floor shadow, extruded edge, dark face, moving shine strip.
    (x, y) is the top-left of the slab before tilt; the tilt leans the slab right and up. No filters, no SMIL.
    The shine strip rests outside the slab (invisible) and only crosses it while animating, so reduced-motion
    users never see it. uid must be unique per card: it namespaces the keyframes, class and gradient/clip ids."""
    lw = logo_w or w * .62
    lh = lw * BYBIT_RATIO
    lx, ly = (w - lw) / 2, (h - lh) / 2
    tilt = "matrix(1,-.16,-.30,.96,0,0)"
    cid = f"bm{uid}"
    o = [f'<g aria-hidden="true"><style>@keyframes shn{uid}{{0%{{transform:translateX(0)}}60%,100%{{transform:translateX({w*1.7:.0f}px)}}}}.shn{uid}{{animation:shn{uid} 6s ease-in-out infinite}}</style>',
         f'<g transform="translate({x+w*.3:.1f},{y:.1f})">']
    for dx, dy, op in ((9, 11, .20), (6, 8, .30), (3, 5, .35)):
        o.append(f'<g transform="translate({dx},{dy}) {tilt}"><rect width="{w}" height="{h}" rx="7" fill="#000" opacity="{op}"/></g>')
    for i in range(7, 0, -1):
        o.append(f'<g transform="translate({i*.75:.2f},{i*.95:.2f}) {tilt}"><rect width="{w}" height="{h}" rx="7" fill="{"#241a05" if i > 3 else "#3a2a08"}"/></g>')
    o.append(f'<g transform="{tilt}"><defs><linearGradient id="bf{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1c2027"/><stop offset="1" stop-color="#07080a"/></linearGradient>'
             f'<linearGradient id="bs{uid}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".16"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
             f'<clipPath id="{cid}"><rect width="{w}" height="{h}" rx="7"/></clipPath></defs>'
             f'<rect width="{w}" height="{h}" rx="7" fill="url(#bf{uid})" stroke="{BYBIT_ORANGE}" stroke-opacity=".55" stroke-width="1"/>'
             f'<g clip-path="url(#{cid})"><polygon class="shn{uid}" points="{-w*.5:.1f},0 {-w*.32:.1f},0 {-w*.48:.1f},{h} {-w*.66:.1f},{h}" fill="url(#bs{uid})"/></g>'
             f'<path d="M7 1.2H{w-7}" stroke="#fff" stroke-opacity=".45"/>')
    for i in range(4, 0, -1):
        o.append(bybit_logo(lx + i * .5, ly + i * .7, lw, "#2a2f38", "#6b4a00"))
    o.append(bybit_logo(lx, ly, lw))
    o.append('</g></g></g>')
    return "".join(o)


def t3d(svg):
    """Layered extrusion: big numerals get 3 dark offset copies, a bright top edge and the gradient face;
    headings (class "h a") get 2 dark copies. Copies are plain <text> (no filters)."""
    def rep(m):
        attrs, inner = m.group(1), m.group(2)
        def put(a, dx, dy, style):
            if 'transform=' in a:   # keep the text's own transform, shift via a wrapper (no duplicate attribute)
                return f'<g transform="translate({dx},{dy})"><text{a} style="{style}">{inner}</text></g>'
            return f'<text{a} transform="translate({dx},{dy})" style="{style}">{inner}</text>'
        if 'data-flat' in attrs:
            return m.group(0)
        if 'class="big' in attrs:
            def lay(dx, dy, style):
                a = re.sub(r' style="[^"]*"', '', attrs).replace('class="big t"', 'class="big"')
                return put(a, dx, dy, style)
            return (lay(2.4, 3, "fill:#000;fill-opacity:.6") + lay(1.6, 2, "fill:var(--ext)") + lay(0.8, 1, "fill:var(--ext)")
                    + lay(0, -0.8, "fill:#fff;fill-opacity:.8") + m.group(0))
        if 'class="h a"' in attrs:
            def lay(dx, dy, style):
                a = re.sub(r' style="[^"]*"', '', attrs).replace('class="h a"', 'class="h"')
                return put(a, dx, dy, style)
            return lay(1.5, 1.8, "fill:#000;fill-opacity:.55") + lay(.8, 1, "fill:var(--ext)") + m.group(0)
        return m.group(0)
    return re.sub(r'<text((?:(?!<text)[^>])*)>((?:(?!</text>).)*)</text>', lambda m: rep(m) if 'aria' not in m.group(1) else m.group(0), svg, flags=re.S)


def write(path, svg):
    p = palette(_cur)
    out = re.sub(r'var\(--(\w+)\)', lambda m: p[m.group(1)], t3d(svg))
    open(path, "w").write(out)


def star(cx, cy, r, fill):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{fill}"/>'


def qr_svg(url, size=164, fg="#f2fff8", bg="#0b0d10", accent="#1dbf73", label=None, depth=True):
    """Dark-framed QR code (dark modules on a light inset for reliable scanning). Needs 'segno'; returns None without it."""
    try:
        import segno
    except ImportError:
        return None
    q = segno.make(url, error="m", micro=False)
    mat = [list(r) for r in q.matrix]
    n = len(mat); quiet = 3; cell = size / (n + quiet * 2)
    lab_h = 30 if label else 0
    p = []
    for y, row in enumerate(mat):
        for x, v in enumerate(row):
            if v:
                p.append(f"M{(x+quiet)*cell:.2f} {(y+quiet)*cell:.2f}h{cell:.2f}v{cell:.2f}h-{cell:.2f}z")
    pad = 10
    ex = []
    for k, col in (((.16, "#46534c"), (.08, "#2a332e")) if depth else ()):   # two extrusion layers under the top face, down-right
        ex.append(f'<path transform="translate({cell*k:.2f},{cell*k:.2f})" d="{"".join(p)}" fill="{col}" shape-rendering="crispEdges"/>')
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size+lab_h}" viewBox="0 0 {size} {size+lab_h}" role="img" aria-label="QR code: {E(url)}"><title>{E(url)}</title>',
           f'<rect width="{size}" height="{size+lab_h}" rx="16" fill="{bg}"/><rect x="1" y="1" width="{size-2}" height="{size+lab_h-2}" rx="15" fill="none" stroke="{accent}" stroke-opacity=".8"/>',
           f'<g transform="translate({pad},{pad}) scale({(size-2*pad)/size:.4f})"><rect width="{size}" height="{size}" rx="12" fill="{fg}"/>',
           "".join(ex) + f'<path d="{"".join(p)}" fill="{bg}" shape-rendering="crispEdges"/></g>']
    if label:
        out.append(f'<text x="{size/2}" y="{size+lab_h/2+1}" text-anchor="middle" font-family="Segoe UI,Inter,system-ui,Arial,sans-serif" font-size="13" font-weight="700" letter-spacing=".06em" fill="{accent}">{E(label)}</text>')
    out.append('</svg>')
    return "".join(out)
