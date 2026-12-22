"""Drawing kit for the profile posters. Standard library only, nothing to install.

Text is drawn as outlines from type.json (Anton and Inter Tight, both SIL OFL), so every viewer
sees the same letters: an SVG shown through <img> cannot load web fonts.

Motion is CSS only. Every animated group also carries a plain `transform` / `opacity` attribute
that describes one good still frame, so the poster is complete when a viewer has reduced motion on
or when the renderer ignores CSS. Setting `Poster.t` to a number of seconds bakes that moment of the
animation into the still frame; the GIF logo and the checks use this.
"""
import base64, json, math, os, re

from words import WORDS

HERE = os.path.dirname(os.path.abspath(__file__))
FILM = json.load(open(os.path.join(HERE, "film", "index.json")))
TYPE = json.load(open(os.path.join(HERE, "type.json"), encoding="utf-8"))

ORANGE, LIME, INK, BONE = "#ff4a1c", "#d4e04b", "#11120f", "#ece7de"
DARK = dict(name="dark", bg="#11120f", ink="#ece7de", mute="#a19d94", line="#2c2d29", dim="#4a4a44",
            hot="#ff4a1c", second="#d4e04b", band="#ece7de", on_band="#11120f", glow=.62)
LIGHT = dict(name="light", bg="#ece7de", ink="#11120f", mute="#5d5a53", line="#d2ccc0", dim="#b4aea2",
             hot="#ee3c0c", second="#11120f", band="#11120f", on_band="#ece7de", glow=.5)

LANGS = ["en", "tr", "de", "es", "fr"]
LANG = "en"
MISSING = set()  # English texts that words.py does not have
RULES = [(re.compile("(.+?)".join(map(re.escape, k.split("{}"))), re.S), v) for k, v in WORDS.items() if "{}" in k]


def _say(s):
    i = LANGS.index(LANG) - 2
    if s in WORDS:
        return WORDS[s][i]
    for rx, v in RULES:
        m = rx.fullmatch(s)
        if m and max(map(len, m.groups())) < 30:
            return v[i].format(*(re.sub(r"^(\d+)\.(\d)$", r"\1,\2", g) for g in m.groups()))
    MISSING.add(s)
    return s


def T(en, tr):
    """The poster text in the language being drawn. Texts are written here in English and Turkish, the other
    languages come from words.py. Numbers are spacing; Turkish leaves room for accents, so the others share it."""
    if LANG == "en":
        return en
    if LANG == "tr":
        return tr
    if isinstance(en, str):
        return _say(en)
    if isinstance(en, dict):
        return {k: T(v, v) for k, v in en.items()}
    if isinstance(en, (list, tuple)):
        return type(en)(T(v, v) for v in en)
    return tr


EASE = {"linear": "linear", "sine": "cubic-bezier(.3642,0,.6358,1)", "out": "cubic-bezier(.16,1,.3,1)",
        "step": "step-end"}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def n(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _ease(kind, p):
    if kind == "linear":
        return p
    if kind == "step":
        return 0.0 if p < 1 else 1.0
    if kind == "sine":
        return (1 - math.cos(math.pi * p)) / 2
    x1, y1, x2, y2 = .16, 1, .3, 1
    lo, hi = 0.0, 1.0
    for _ in range(30):
        m = (lo + hi) / 2
        x = 3 * (1 - m) ** 2 * m * x1 + 3 * (1 - m) * m * m * x2 + m ** 3
        lo, hi = (m, hi) if x < p else (lo, m)
    return 3 * (1 - lo) ** 2 * lo * y1 + 3 * (1 - lo) * lo * lo * y2 + lo ** 3


KEYS = ("x", "y", "r", "sx", "sy")


def _css(st):
    t = []
    if "x" in st or "y" in st:
        t.append(f"translate({n(st.get('x', 0))}px,{n(st.get('y', 0))}px)")
    if "r" in st:
        t.append(f"rotate({n(st['r'])}deg)")
    if "sx" in st or "sy" in st:
        t.append(f"scale({st.get('sx', 1):.4g},{st.get('sy', 1):.4g})")
    o = []
    if t:
        o.append("transform:" + " ".join(t))
    if "o" in st:
        o.append(f"opacity:{n(st['o'])}")
    if "dash" in st:
        o.append(f"stroke-dashoffset:{n(st['dash'])}")
    return ";".join(o)


def _attr(st):
    t = []
    if "x" in st or "y" in st:
        t.append(f"translate({n(st.get('x', 0))} {n(st.get('y', 0))})")
    if "r" in st:
        t.append(f"rotate({n(st['r'])})")
    if "sx" in st or "sy" in st:
        t.append(f"scale({st.get('sx', 1):.4g} {st.get('sy', 1):.4g})")
    o = ""
    if t:
        o += f' transform="{" ".join(t)}"'
    if "o" in st:
        o += f' opacity="{n(st["o"])}"'
    if "dash" in st:
        o += f' stroke-dashoffset="{n(st["dash"])}"'
    return o


class Poster:
    t = None  # seconds; None keeps each group's own still frame

    def __init__(self, w, h, theme, title, bg=None, radius=16):
        self.w, self.h, self.c, self.title = w, h, theme, title
        self.bg, self.radius = bg or theme["bg"], radius
        self.body, self.defs, self.css = [], [], []
        self.glyphs, self.frames = {}, {}
        self.k = 0
        self.films = {}

    # ---- drawing
    def add(self, *s):
        self.body.extend(s)

    def uid(self, p="i"):
        self.k += 1
        return f"{p}{self.k}"

    def width(self, s, size, face="b", track=0):
        f = TYPE[face]
        u = sum(f["glyphs"].get(ch, f["glyphs"]["-"])[0] for ch in s)
        u += sum(f["kern"].get(a + b, 0) for a, b in zip(s, s[1:]))
        return u * size / f["upm"] + track * max(0, len(s) - 1)

    def cap(self, size, face="d"):
        return TYPE[face]["cap"] * size / TYPE[face]["upm"]

    def fit(self, s, width, face="d"):
        """Size at which `s` is exactly `width` wide."""
        return width / self.width(s, 1, face)

    def text(self, s, x, y, size, face="b", fill=None, anchor="start", track=0, sx=1.0, sy=None, op=None):
        """One line of outlined text with its baseline at y."""
        f = TYPE[face]
        k = size / f["upm"]
        w = self.width(s, size, face, track) * sx
        x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
        pos, out = 0.0, []
        for i, ch in enumerate(s):
            g = f["glyphs"].get(ch)
            if g is None:
                raise ValueError(f"no outline for {ch!r} in {s!r}")
            if g[1]:
                gid = f"{face}{ord(ch):x}"
                self.glyphs[gid] = g[1]
                out.append(f'<use href="#{gid}" x="{round(pos)}"/>')
            pos += g[0] + (f["kern"].get(s[i:i + 2], 0) if i + 1 < len(s) else 0) + track / k
        o = f' opacity="{op}"' if op is not None else ""
        return (f'<g transform="translate({n(x)} {n(y)}) scale({k * sx:.5f} {-k * (sy or 1):.5f})" '
                f'fill="{fill or self.c["ink"]}"{o}>{"".join(out)}</g>')

    def wrap(self, s, width, size, face="b"):
        lines, cur = [], ""
        for w in s.split(" "):
            t = (cur + " " + w).strip()
            if cur and self.width(t, size, face) > width:
                lines.append(cur)
                cur = w
            else:
                cur = t
        return lines + [cur]

    def para(self, s, x, y, size, width, lead=1.42, face="b", fill=None, anchor="start"):
        L = self.wrap(s, width, size, face)
        return "".join(self.text(l, x, y + i * size * lead, size, face, fill, anchor) for i, l in enumerate(L)), y + (len(L) - 1) * size * lead

    def radial(self, stops, **kw):
        i = self.uid("g")
        a = "".join(f' {k}="{v}"' for k, v in kw.items())
        self.defs.append(f'<radialGradient id="{i}"{a}>' + "".join(
            f'<stop offset="{o}" stop-color="{c}" stop-opacity="{p}"/>' for o, c, p in stops) + "</radialGradient>")
        return f"url(#{i})"

    def linear(self, stops, x1=0, y1=0, x2=0, y2=1):
        i = self.uid("g")
        self.defs.append(f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">' + "".join(
            f'<stop offset="{o}" stop-color="{c}" stop-opacity="{p}"/>' for o, c, p in stops) + "</linearGradient>")
        return f"url(#{i})"

    def clip(self, inner):
        i = self.uid("c")
        self.defs.append(f'<clipPath id="{i}">{inner}</clipPath>')
        return f"url(#{i})"

    # ---- motion
    def anim(self, inner, frames, dur, ease="linear", delay=0.0, alt=False, rest=0.0, tag="g", attrs=""):
        """Loop `inner` through frames [(percent, state)]. rest: position (0..1 of the loop) of the still frame."""
        key = json.dumps([frames, ease])
        if key not in self.frames:
            self.frames[key] = f"k{len(self.frames)}"
            self.css.append(f"@keyframes {self.frames[key]}{{" + "".join(
                f"{n(p)}%{{{_css(s)}}}" for p, s in frames) + "}")
        name = self.frames[key]
        if self.t is None:
            pos = rest
        else:
            cyc = (self.t - delay) / dur
            pos = cyc % 1
            if alt and int(math.floor(cyc)) % 2:
                pos = 1 - pos
        st = self._at(frames, ease, pos)
        style = f"animation:{name} {n(dur)}s {EASE[ease]} {n(delay)}s infinite{' alternate' if alt else ''}"
        return f'<{tag} class="a" style="{style}"{_attr(st)}{attrs}>{inner}</{tag}>'

    @staticmethod
    def _at(frames, ease, pos):
        p = pos * 100
        for (p0, a), (p1, b) in zip(frames, frames[1:]):
            if p <= p1:
                q = _ease(ease, (p - p0) / (p1 - p0)) if p1 > p0 else 1
                return {k: a[k] + (b[k] - a[k]) * q for k in a}
        return dict(frames[-1][1])

    # ---- baked 3D
    def film(self, name, x, y, w, h=None, dur=2.0, rest=0.0, crop=None):
        """A 3D loop from film/<name>.webp, a sheet of frames that is moved one frame at a time behind a window.
        crop: (x, y, w, h) inside one frame, as fractions."""
        m = FILM[name]
        fw, fh, cols, N = m["w"], m["h"], m["cols"], m["n"]
        cx, cy, cw, ch = crop or (0, 0, 1, 1)
        h = h or w * (fh * ch) / (fw * cw)
        i = f"film-{name}"
        if i not in self.films:
            self.films[i] = 1
            b = base64.b64encode(open(os.path.join(HERE, "film", name + ".webp"), "rb").read()).decode()
            self.defs.append(f'<image id="{i}" width="{cols * fw}" height="{-(-N // cols) * fh}" href="data:image/webp;base64,{b}"/>')
        fr = [(k / N * 100, {"x": -(k % cols) * fw, "y": -(k // cols) * fh}) for k in range(N)]
        fr.append((100, fr[-1][1]))
        use = self.anim(f'<use href="#{i}"/>', fr, dur, "step", rest=rest)
        return (f'<svg x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" viewBox="{n(cx * fw)} {n(cy * fh)} {n(cw * fw)} {n(ch * fh)}" '
                f'preserveAspectRatio="xMidYMid slice"><svg width="{fw}" height="{fh}">{use}</svg></svg>')

    # ---- output
    def svg(self):
        defs = "".join(f'<path id="{i}" d="{d}"/>' for i, d in self.glyphs.items()) + "".join(self.defs)
        css = "".join(self.css) + "@media (prefers-reduced-motion:reduce){.a{animation:none!important}}"
        r = self.clip(f'<rect width="{self.w}" height="{self.h}" rx="{self.radius}"/>') if self.radius else None
        defs = "".join(f'<path id="{i}" d="{d}"/>' for i, d in self.glyphs.items()) + "".join(self.defs)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" '
                f'role="img" aria-label="{esc(self.title)}"><title>{esc(self.title)}</title><style>{css}</style><defs>{defs}</defs>'
                + (f'<g clip-path="{r}">' if r else "<g>")
                + f'<rect width="{self.w}" height="{self.h}" fill="{self.bg}"/>' + "".join(self.body) + "</g></svg>\n")
