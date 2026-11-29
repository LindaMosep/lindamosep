"""Shared building blocks for the animated SVG cards (CSS + SMIL only, no JavaScript).

Dark high-tech theme, extruded 3D text and tiles, and an animated factory background layer
(conveyors, robot arms, gears, packages, a building under construction, blinking lights).
Everything loops, stays faint behind the content and stops under prefers-reduced-motion.
"""
import html, math, re

E = html.escape

DEFAULT_THEME = dict(c1="#00e5ff", c2="#b26bff", c3="#ff2bd6", c4="#7cff6b", gold="#ffb84d")


def css(theme=None):
    t = dict(DEFAULT_THEME, **(theme or {}))
    return f"""<style>
:root{{--bg1:#04060d;--bg2:#0a1122;--fg:#eef4ff;--mut:#cfe0ff;--ext:#0c4a66;--line:#1c2a4a;--tile:#0d162d;--tside:#050a17;--c1:{t['c1']};--c2:{t['c2']};--c3:{t['c3']};--c4:{t['c4']};--gold:{t['gold']};--fx:#3a5a9a}}
text{{font-family:'Segoe UI',Inter,system-ui,-apple-system,'Helvetica Neue',Helvetica,Arial,sans-serif;font-variant-numeric:tabular-nums}}
.t{{fill:var(--fg)}}.m{{fill:var(--mut)}}.a{{fill:var(--c1)}}.g{{fill:var(--gold)}}
.h{{font-size:13px;letter-spacing:.12em;font-weight:700}}.big{{font-size:34px;font-weight:700}}.sm{{font-size:13px;font-weight:600}}.lb{{font-size:13px;letter-spacing:.05em;font-weight:700}}.xs{{font-size:11px;font-weight:600;letter-spacing:.04em}}
.sweep{{animation:sw 5.5s ease-in-out infinite}}
@keyframes sw{{0%{{transform:translateX(-340px)}}55%,100%{{transform:translateX(1000px)}}}}
.glow{{animation:gl 3.6s ease-in-out infinite}}
@keyframes gl{{0%,100%{{opacity:.55}}50%{{opacity:1}}}}
.draw{{stroke-dasharray:1200;stroke-dashoffset:1200;animation:dr 2.2s .3s ease-out forwards}}
@keyframes dr{{to{{stroke-dashoffset:0}}}}
.fade{{opacity:0;animation:fi .9s ease-out forwards}}
@keyframes fi{{to{{opacity:1}}}}
.dot{{animation:pl 2.4s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}
@keyframes pl{{0%,100%{{transform:scale(1)}}50%{{transform:scale(1.7)}}}}
.fx *{{transform-box:fill-box}}
.spin{{animation:spin 9s linear infinite;transform-origin:center}}.spinr{{animation:spin 6s linear infinite reverse;transform-origin:center}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
.belt{{stroke-dasharray:6 8;animation:belt 1.2s linear infinite}}
@keyframes belt{{to{{stroke-dashoffset:-14}}}}
.flow{{stroke-dasharray:3 9;animation:flow 2.4s linear infinite}}
@keyframes flow{{to{{stroke-dashoffset:-24}}}}
.pkg{{animation:pkg 10s linear infinite backwards}}
.fx .arm{{animation:arm 3.2s ease-in-out infinite;transform-box:view-box;transform-origin:0 0}}.fx .arm2{{animation:arm2 3.2s ease-in-out infinite;transform-box:view-box;transform-origin:0 0}}
@keyframes arm{{0%,100%{{transform:rotate(-28deg)}}50%{{transform:rotate(22deg)}}}}
@keyframes arm2{{0%,100%{{transform:rotate(40deg)}}50%{{transform:rotate(-10deg)}}}}
.blk{{animation:blk 14s ease-out infinite backwards}}
@keyframes blk{{0%{{opacity:0;transform:translateY(-14px)}}5%{{opacity:1;transform:none}}78%{{opacity:1;transform:none}}86%,100%{{opacity:0;transform:none}}}}
.trol{{animation:trol 7s ease-in-out infinite alternate}}
.blink{{animation:blink 1.6s steps(2,jump-none) infinite}}
@keyframes blink{{0%{{opacity:.15}}100%{{opacity:1}}}}
.scan{{animation:scan 4s linear infinite}}
@keyframes scan{{0%{{transform:translateY(0)}}100%{{transform:translateY(var(--sy,200px))}}}}
.up{{animation:up 9s linear infinite}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.draw{{stroke-dashoffset:0}}.fade{{opacity:1}}.blk{{opacity:1}}}}
</style>"""


def gear_path(cx, cy, r, teeth):
    pts = []
    ri, ro = r * 0.78, r
    for i in range(teeth * 4):
        a = 2 * math.pi * i / (teeth * 4)
        rr = ro if i % 4 in (1, 2) else ri
        pts.append(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}")
    return "M" + " L".join(pts) + f" Z M{cx + r * .3:.1f},{cy:.1f} A{r * .3:.1f},{r * .3:.1f} 0 1 0 {cx - r * .3:.1f},{cy:.1f} A{r * .3:.1f},{r * .3:.1f} 0 1 0 {cx + r * .3:.1f},{cy:.1f} Z"


def factory(w, h, uid, opacity=0.30):
    """Faint looping factory scene drawn behind the card content."""
    fl = h - 18                     # floor
    by = fl - 30                    # belt top
    bx1 = w * 0.64                  # belt end
    s = [f'<g class="fx" opacity="{opacity}" aria-hidden="true">']
    # ceiling pipes with flowing dashes
    s.append(f'<path d="M0 {h*0.30:.0f}H{w*0.36:.0f}V{h*0.40:.0f}H{w*0.58:.0f}" fill="none" stroke="var(--fx)" stroke-width="5" stroke-linecap="round"/>'
             f'<path d="M0 {h*0.30:.0f}H{w*0.36:.0f}V{h*0.40:.0f}H{w*0.58:.0f}" fill="none" stroke="var(--c1)" stroke-width="2" class="flow"/>')
    # floor
    s.append(f'<path d="M0 {fl}H{w}" stroke="var(--fx)" stroke-width="2"/>')
    for x in range(0, w, 40):
        s.append(f'<path d="M{x} {fl}l-10 12" stroke="var(--fx)" stroke-width="1"/>')
    # conveyor belt: frame, rollers, moving tread
    s.append(f'<rect x="-4" y="{by}" width="{bx1+4:.0f}" height="10" rx="5" fill="var(--tside)" stroke="var(--fx)" stroke-width="1.5"/>')
    s.append(f'<path d="M0 {by+1}H{bx1-4:.0f}" stroke="var(--c1)" stroke-width="2" class="belt"/>')
    for x in range(14, int(bx1) - 6, 34):
        s.append(f'<g class="spinr"><circle cx="{x}" cy="{by+5}" r="3.5" fill="none" stroke="var(--fx)" stroke-width="1.5"/><path d="M{x-3} {by+5}h6" stroke="var(--fx)"/></g>')
    for x in (30, bx1 * .5, bx1 - 30):
        s.append(f'<path d="M{x:.0f} {by+10}V{fl}" stroke="var(--fx)" stroke-width="2"/>')
    # packages riding the belt (staggered, same 10 s loop)
    s.append(f'<style>@keyframes pkg{{0%{{transform:translateX(-40px)}}100%{{transform:translateX({bx1:.0f}px)}}}}'
             f'@keyframes trol{{0%{{transform:translateX(0)}}100%{{transform:translateX({w*0.16:.0f}px)}}}}'
             f'@keyframes up{{0%{{transform:translateY(0)}}100%{{transform:translateY(-{h:.0f}px)}}}}</style>')
    for i in range(5):
        c = ["var(--c1)", "var(--c2)", "var(--c4)", "var(--c3)", "var(--gold)"][i]
        s.append(f'<g class="pkg" style="animation-delay:-{i*2:.1f}s"><rect x="0" y="{by-15}" width="18" height="15" rx="2" fill="var(--tile)" stroke="{c}" stroke-width="1.5"/>'
                 f'<path d="M0 {by-15}l5 -5h18l-5 5z" fill="{c}" opacity=".5"/><path d="M18 {by-15}l5 -5v15l-5 5z" fill="{c}" opacity=".3"/><path d="M9 {by-15}v6" stroke="{c}"/></g>')
    # robot arms over the belt
    for j, ax in enumerate((w * 0.18, w * 0.42)):
        d = f"animation-delay:-{j*1.6:.1f}s"
        s.append(f'<g><rect x="{ax-14:.0f}" y="{fl-8}" width="28" height="8" rx="2" fill="var(--tside)" stroke="var(--fx)" stroke-width="1.5"/>'
                 f'<rect x="{ax-5:.0f}" y="{by-58}" width="10" height="{fl-by+50}" rx="3" fill="var(--tside)" stroke="var(--fx)" stroke-width="1.5"/>'
                 f'<circle cx="{ax:.0f}" cy="{by-58}" r="6" fill="var(--tside)" stroke="var(--c2)" stroke-width="1.5"/>'
                 f'<g transform="translate({ax:.0f},{by-58})"><g class="arm" style="{d}">'
                 f'<rect x="0" y="-4" width="46" height="8" rx="4" fill="var(--tside)" stroke="var(--fx)" stroke-width="1.5"/>'
                 f'<g transform="translate(46,0)"><g class="arm2" style="{d}"><circle r="4.5" fill="var(--tside)" stroke="var(--c2)" stroke-width="1.5"/>'
                 f'<rect x="0" y="-3" width="34" height="6" rx="3" fill="var(--tside)" stroke="var(--fx)" stroke-width="1.5"/>'
                 f'<path d="M34 -7v14M34 -7h6M34 7h6" stroke="var(--c1)" stroke-width="2" fill="none"/></g></g></g></g>'
                 f'<circle cx="{ax+9:.0f}" cy="{fl-4}" r="2" fill="var(--c4)" class="blink" style="animation-delay:-{j*.7:.1f}s"/></g>')
    # gears
    for gx, gy, r, n, cl in ((w * 0.58, h * 0.56, 22, 10, "spin"), (w * 0.58 + 33, h * 0.56 + 14, 14, 8, "spinr"), (w * 0.08, h * 0.52, 16, 9, "spinr")):
        s.append(f'<path d="{gear_path(gx, gy, r, n)}" fill="var(--tside)" fill-rule="evenodd" stroke="var(--fx)" stroke-width="1.5" class="{cl}"/>')
    # building under construction + crane
    bw, bh, cols, rows = 22, 16, 4, 6
    x0 = w - 40 - cols * (bw + 3)
    for r_ in range(rows):
        for c_ in range(cols):
            i = r_ * cols + c_
            x = x0 + c_ * (bw + 3); y = fl - (r_ + 1) * (bh + 3)
            col = "var(--c1)" if (i * 7) % 5 == 0 else "var(--fx)"
            s.append(f'<rect class="blk" style="animation-delay:{i*0.35:.2f}s" x="{x}" y="{y}" width="{bw}" height="{bh}" rx="1.5" fill="var(--tside)" stroke="{col}" stroke-width="1.2"/>')
            if i % 3 == 1:
                s.append(f'<rect class="blk" style="animation-delay:{i*0.35:.2f}s" x="{x+6}" y="{y+5}" width="10" height="5" fill="var(--gold)" opacity=".7"/>')
    mx = x0 - 26; top = fl - rows * (bh + 3) - 46
    s.append(f'<path d="M{mx} {fl}V{top}M{mx-6} {fl}V{top+6}" stroke="var(--fx)" stroke-width="2"/>')
    for yy in range(int(top) + 8, fl, 14):
        s.append(f'<path d="M{mx-6} {yy}l6 7" stroke="var(--fx)"/>')
    s.append(f'<path d="M{mx-30} {top}H{w-14}" stroke="var(--fx)" stroke-width="3"/>')
    s.append(f'<g class="trol"><rect x="{mx+8}" y="{top-3}" width="14" height="6" fill="var(--c2)"/><path d="M{mx+15} {top+3}V{top+40}" stroke="var(--fx)"/>'
             f'<rect x="{mx+5}" y="{top+40}" width="20" height="13" rx="1.5" fill="var(--tside)" stroke="var(--c1)" stroke-width="1.2"/></g>')
    s.append(f'<circle cx="{mx-3}" cy="{top-5}" r="2.5" fill="var(--c3)" class="blink"/>')
    # status lights scattered
    for i, (lx, ly) in enumerate(((w * .30, h * .30 - 6), (w * .36, h * .40 + 7), (w * .50, by - 70), (w * .05, fl - 10), (w * .70, top - 4))):
        s.append(f'<circle cx="{lx:.0f}" cy="{ly:.0f}" r="2.5" fill="{["var(--c4)","var(--c1)","var(--gold)","var(--c3)","var(--c4)"][i]}" class="blink" style="animation-delay:-{i*.37:.2f}s"/>')
    s.append('</g>')
    return "".join(s)


def head(w, h, title, sub, uid, stamp="", theme=None, bg=True):
    live = (f'<circle cx="{w-30}" cy="32" r="4" fill="var(--c4)" class="dot"/><text x="{w-42}" y="36" text-anchor="end" class="sm m">live · {E(stamp)}</text>' if stamp else "")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w+28}" height="{h+50}" viewBox="0 0 {w+28} {h+50}" role="img" aria-label="{E(title)}">
<title>{E(title)}</title>{css(theme)}
<defs>
<linearGradient id="bg{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="var(--bg1)"/><stop offset="1" stop-color="var(--bg2)"/></linearGradient>
<linearGradient id="ac{uid}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="var(--c1)"/><stop offset=".55" stop-color="var(--c2)"/><stop offset="1" stop-color="var(--c3)"/></linearGradient>
<linearGradient id="sw{uid}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#9fe9ff" stop-opacity=".12"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="ar{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--c1)" stop-opacity=".45"/><stop offset="1" stop-color="var(--c1)" stop-opacity="0"/></linearGradient>
<linearGradient id="sc{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--bg1)" stop-opacity=".85"/><stop offset=".35" stop-color="var(--bg1)" stop-opacity=".35"/><stop offset="1" stop-color="var(--bg1)" stop-opacity="0"/></linearGradient>
<filter id="gf{uid}" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3.5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="cp{uid}"><rect width="{w}" height="{h}" rx="16"/></clipPath>
<pattern id="gr{uid}" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="var(--line)" stroke-width=".5" opacity=".5"/></pattern>
<filter id="sh{uid}" x="-10%" y="-10%" width="120%" height="130%"><feGaussianBlur stdDeviation="9"/></filter>
<linearGradient id="gl{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".14"/><stop offset=".35" stop-color="#fff" stop-opacity=".03"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
</defs>
<g transform="translate(8,24) skewY(-1)">
<rect x="10" y="30" width="{w}" height="{h}" rx="16" fill="#000" opacity=".5" filter="url(#sh{uid})"/>
<rect x="8" y="14" width="{w}" height="{h}" rx="16" fill="var(--c2)" opacity=".22"/>
<rect x="4" y="7" width="{w}" height="{h}" rx="16" fill="var(--bg2)" stroke="var(--line)"/>
<g clip-path="url(#cp{uid})">
<rect width="{w}" height="{h}" fill="url(#bg{uid})"/><rect width="{w}" height="{h}" fill="url(#gr{uid})"/>
{factory(w, h, uid) if bg else ""}
<rect width="{w}" height="{h}" fill="url(#sc{uid})"/>
<circle cx="{w-60}" cy="-20" r="140" fill="var(--c2)" opacity=".13" class="glow"/><circle cx="40" cy="{h+10}" r="120" fill="var(--c1)" opacity=".10" class="glow"/>
<rect x="0" y="0" width="3" height="{h}" fill="url(#ac{uid})"/>
<text x="28" y="38" class="h a">{E(title.upper())}</text>
<text x="28" y="60" class="sm m">{E(sub)}</text>
{live}
<rect class="sweep" x="0" y="0" width="300" height="{h}" fill="url(#sw{uid})"/>'''


def foot(w, h, uid):
    return (f'<rect width="{w}" height="{h*0.42:.0f}" fill="url(#gl{uid})"/></g><rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" rx="16" fill="none" stroke="url(#ac{uid})" stroke-width="1.5" stroke-opacity=".8"/>'
            f'<path d="M18 1.2H{w-18}" stroke="#fff" stroke-opacity=".5" stroke-width="1"/></g></svg>')


def counter(x, y, final, delay, cls="big t", anchor=None):
    """Count-up with SMIL discrete frames; final is a string like '1,232', '+680.0K', '400+' or '50K+'."""
    m = re.match(r'^([^\d]*)([\d,]*\.?\d+)(.*)$', final)
    ta = f' text-anchor="{anchor}"' if anchor else ""
    if not m:
        return f'<text x="{x}" y="{y}" class="{cls}"{ta}>{E(final)}</text>'
    pre, num, suf = m.groups(); dec = len(num.split('.')[1]) if '.' in num else 0
    v = float(num.replace(',', '')); N = 14; frames = []
    for i in range(1, N + 1):
        f = v * (1 - (1 - i / N) ** 3)
        s = f"{f:,.{dec}f}" if ',' in num else f"{f:.{dec}f}"
        frames.append(pre + s + suf)
    frames[-1] = final
    out = []
    for i, t in enumerate(frames):
        t0 = delay + i * 0.07; last = i == N - 1
        a = f'<set attributeName="opacity" to="1" begin="{t0:.2f}s" fill="freeze"/>'
        b = f'<set attributeName="opacity" to="0" begin="{t0+0.07:.2f}s" fill="freeze"/>' if not last else ''
        base = '' if last else ' opacity="0"'
        pre0 = '<set attributeName="opacity" to="0" begin="0s" fill="freeze"/>' if last else ''
        out.append(f'<text x="{x}" y="{y}" class="{cls}"{ta}{base}>{E(t)}{pre0}{a}{b}</text>')
    return "".join(out)


def tile(x, y, w, h, label, value, delay, color, uid, note=None):
    return (f'<g class="fade" style="animation-delay:{delay:.2f}s">'
            f'<rect x="{x+5}" y="{y+6}" width="{w}" height="{h}" rx="10" fill="#000" opacity=".35" filter="url(#gf{uid})"/>'
            f'<rect x="{x+4}" y="{y+5}" width="{w}" height="{h}" rx="10" fill="var(--tside)" stroke="var(--line)"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="var(--tile)" stroke="var(--line)"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h*0.45:.0f}" rx="10" fill="url(#gl{uid})"/>'
            f'<path d="M{x+10} {y+.8}H{x+w-10}" stroke="#fff" stroke-opacity=".6"/>'
            f'<rect x="{x}" y="{y+h-4}" width="{w*0.45:.0f}" height="4" rx="2" fill="{color}"/>'
            f'<ellipse cx="{x+60}" cy="{y+h-30}" rx="70" ry="16" fill="{color}" opacity=".16" filter="url(#gf{uid})"/>'
            f'<text x="{x+16}" y="{y+27}" class="lb m">{E(label.upper())}</text>'
            + (f'<text x="{x+w-14}" y="{y+h-22}" text-anchor="end" class="xs m">{E(note)}</text>' if note else "")
            + '</g>' + counter(x + 16, y + h - 20, value, delay + 0.2, "big t"))


def t3d(svg):
    """Extrude large text (stacked offset layers) and drop-shadow small text."""
    def rep(m):
        attrs, inner = m.group(1), m.group(2)
        if 'data-flat' in attrs:
            return m.group(0)
        big = ('class="big' in attrs) or ('class="h ' in attrs)
        def lay(dx, dy, style):
            a = re.sub(r' style="[^"]*"', '', attrs)
            return f'<text{a} transform="translate({dx},{dy})" style="{style}">{inner}</text>'
        if big:
            return (lay(3, 3, "fill:var(--ext)") + lay(2, 2, "fill:var(--ext)") + lay(1, 1, "fill:var(--ext)") + lay(-0.6, -0.8, "fill:#fff;fill-opacity:.45") + m.group(0))
        return lay(1, 1, "fill:#000;fill-opacity:.75") + m.group(0)
    return re.sub(r'<text((?:(?!<text)[^>])*)>((?:(?!</text>).)*)</text>', lambda m: rep(m) if 'aria' not in m.group(1) else m.group(0), svg, flags=re.S)


def write(path, svg):
    open(path, "w").write(t3d(svg))


def star(cx, cy, r, fill):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{fill}"/>'


def qr_svg(url, size=164, fg="#e8fff3", bg="#0a1122", accent="#1dbf73", label=None):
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
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size+lab_h}" viewBox="0 0 {size} {size+lab_h}" role="img" aria-label="QR code: {E(url)}"><title>{E(url)}</title>',
           f'<rect width="{size}" height="{size+lab_h}" rx="16" fill="{bg}"/><rect x="1" y="1" width="{size-2}" height="{size+lab_h-2}" rx="15" fill="none" stroke="{accent}" stroke-opacity=".8"/>',
           f'<g transform="translate({pad},{pad}) scale({(size-2*pad)/size:.4f})"><rect width="{size}" height="{size}" rx="12" fill="{fg}"/>',
           f'<path d="{"".join(p)}" fill="{bg}" shape-rendering="crispEdges"/></g>']
    if label:
        out.append(f'<text x="{size/2}" y="{size+lab_h/2+1}" text-anchor="middle" font-family="Segoe UI,Inter,system-ui,Arial,sans-serif" font-size="13" font-weight="700" letter-spacing=".06em" fill="{accent}">{E(label)}</text>')
    out.append('</svg>')
    return "".join(out)
