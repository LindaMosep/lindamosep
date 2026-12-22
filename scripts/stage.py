"""Posters built around the 3D character, the keyboard of technologies and the product scenes.

The 3D loops are rendered once and stored in film/. Text, timing and numbers stay live SVG on top of them.
"""
import datetime, json, math, os
import studio
from studio import Poster, T, ORANGE, LIME, INK, BONE, DARK, FILM, n
from facts import short, day, num

SOLO = dict(DARK, name="solo")
STILL = 0.0


def cycle(P, words, x, y, size, width, hold=2.4, fill=ORANGE):
    """One line whose word changes; the first word is the still frame."""
    cap = P.cap(size)
    lh = cap * 1.4
    c = P.clip(f'<rect x="{n(x - 4)}" y="{n(y - cap * 1.22)}" width="{n(width)}" height="{n(cap * 1.3)}"/>')
    W = words + words[:1]
    col = "".join(P.text(w, x, y + i * lh, size, "d", fill) for i, w in enumerate(W))
    N = len(words)
    fr = [(0, {"x": 0, "y": 0})]
    for i in range(1, N + 1):
        fr += [((i - .2) / N * 100, {"x": 0, "y": -(i - 1) * lh}), (i / N * 100, {"x": 0, "y": -i * lh})]
    return f'<g clip-path="{c}">{P.anim(col, fr, hold * N, "out")}</g>'


def age(F):
    y, m = F["years"], F["months_more"]
    return T(f'{y} years' + (f' and {m} months' if m > 1 else ' and 1 month' if m else ''), f'{y} yıl' + (f' {m} ay' if m else ''))


# ------------------------------------------------------------------ hero
def hero(F, nw):
    title = T(f'Linda Mosep: games, bots, apps and AI agents. {age(F)} since the first commit. The character has 24 rods of hair, one for each hour of the day.',
              f'Linda Mosep: oyunlar, botlar, uygulamalar ve yapay zekâ ajanları. İlk commit\'ten bu yana {age(F)}. Karakterin saçında günün her saati için bir çubuk, toplam 24 çubuk var.')
    words = T(["GAMES", "BOTS", "APPS", "AI AGENTS"], ["OYUN", "BOT", "UYGULAMA", "AJAN"])
    f = FILM["hero"]
    note = T(f'The hair is a clock: 24 rods, one per hour. The longer the rod, the more I typed to my agents in that hour. Lime is the busiest, 15:00 {F["tz"]}. Set on {F["hair_day"]}.',
             f'Saç bir saat: 24 çubuk, her saate bir tane. Çubuk ne kadar uzunsa o saatte ajanlarıma o kadar çok yazmışım. Limon yeşili en yoğun saat, 15:00 {F["tz"]}. Ölçüm {F["hair_day"]}.')
    first = T(f'{age(F)} since the first commit', f'İlk commit\'ten bu yana {age(F)}')
    W, H = (600, 1236) if nw else (1200, 800)
    P = Poster(W, H, dict(SOLO, ink=INK), title, bg=ORANGE)
    g = P.radial([(0, "#ff8257", 1), (.55, "#ff5a2c", .75), (1, "#f23d10", 0)])
    if nw:
        P.add(f'<rect width="600" height="1236" fill="{P.linear([(0, "#ff4a1c", 1), (1, "#e2370c", 1)])}"/><ellipse cx="300" cy="480" rx="420" ry="420" fill="{g}"/>')
        s = P.fit("LINDA", 512)
        y = 44 + P.cap(s)
        P.add(P.text("LINDA", 44, y, s, "d", INK))
        P.add(P.film("heron", -50, 176, 700, dur=4, rest=.25))
        sh = P.linear([(0, INK, 0), (.7, INK, 1), (1, INK, 1)])
        P.add(f'<rect y="690" width="600" height="170" fill="{sh}"/><rect y="850" width="600" height="400" fill="{INK}"/>')
        s2 = P.fit("MOSEP", 512)
        y2 = 700 + P.cap(s2)
        P.add(P.text("MOSEP", 44, y2, s2, "d", BONE))
        P.add(cycle(P, words, 44, y2 + 22 + P.cap(92), 92, 540))
        t, yy = P.para(first, 44, y2 + 22 + P.cap(92) + 52, 25, 512, face="s", fill=BONE)
        P.add(t)
        t, yy = P.para(note, 44, yy + 38, 22, 512, fill="#a19d94")
        P.add(t)
        P.h = round(yy + 44)
        return P
    P.add(f'<rect width="1200" height="800" fill="{P.linear([(0, "#ff4a1c", 1), (1, "#e2370c", 1)])}"/><ellipse cx="600" cy="360" rx="620" ry="430" fill="{g}"/>')
    s = P.fit("LINDA", 452)
    k = 1.42
    y = 96 + P.cap(s) * k
    drift = [(0, {"x": 0, "y": 0}), (50, {"x": 7, "y": 0}), (100, {"x": 0, "y": 0})]
    P.add(P.anim(P.text("LINDA", 40, y, s, "d", BONE, sy=k), drift, 4, "sine"),
          P.anim(P.text("MOSEP", 1160, y, P.fit("MOSEP", 452), "d", BONE, "end", sy=k * P.cap(s) / P.cap(P.fit("MOSEP", 452))), [(p, {"x": -v["x"], "y": 0}) for p, v in drift], 4, "sine"))
    P.add(P.text(first, 44, 58, 21, "s", INK), P.text(T("Lintech Studio", "Lintech Studio"), 1156, 58, 21, "s", INK, "end"))
    P.add(P.film("hero", 200, -8, 800, dur=4, rest=.25))
    top = 640
    P.add(f'<rect y="{top - 60}" width="1200" height="61" fill="{P.linear([(0, INK, 0), (1, INK, .55)])}" opacity=".0"/><rect y="{top}" width="1200" height="160" fill="{INK}"/>')
    P.add(cycle(P, words, 44, top + 122, 104, 560))
    t, _ = P.para(note, 640, top + 48, 19, 516, 1.36, fill=BONE)
    P.add(t)
    return P


# ------------------------------------------------------------------ the story
def acts(F):
    return [
        dict(film="s1", dur=3.0, tab=T("SCHOOL", "LİSE"), head=T("IT STARTED WITH GAMES", "OYUNLA BAŞLADI"),
             text=T("Still in high school, I learned C# in Unity to make games. Six months later I put the games down and went all in on the code.",
                    "Lisedeyken oyun yapmak için Unity ve C# öğrendim. Altı ay sonra oyunu bıraktım, tamamen koda yöneldim.")),
        dict(film="s2", dur=3.0, tab=T("FIRST BOTS", "İLK BOTLAR"), head=T("JUST A BOT, FOR FUN", "EĞLENCESİNE BİR BOT"),
             text=T("Friends told me I could build a Discord bot for fun. Bots taught me APIs, and by August 2022 this was my full-time job.",
                    "Arkadaşlarım eğlencesine bir Discord botu yapabileceğimi söyledi. Botlar bana API'leri öğretti, Ağustos 2022'de bu tam zamanlı işimdi.")),
        dict(film="s3", dur=2.0, tab=T("BY HAND", "ELLE"), head=T("EVERY LINE BY HAND", "HER SATIR ELLE"),
             text=T("No AI yet. Bots, APIs and automation in C#, Python and Node.js, key by key. More than 400 projects by October 2024.",
                    "Henüz yapay zekâ yok. C#, Python ve Node.js ile bot, API, otomasyon, tuş tuş. Ekim 2024'te 400'den fazla proje.")),
        dict(film="s4", dur=2.4, tab="BYBIT", head=T("BYBIT, WITH MY OWN HANDS", "BYBIT, KENDİ ELLERİMLE"),
             text=T("Bot lead, November 2022 to December 2025. I coded the official UID verification bot: 50K+ UIDs in 500+ servers and channels.",
                    "Kasım 2022 ile Aralık 2025 arası bot lideri. Resmî UID doğrulama botunu kodladım: 500+ sunucu ve kanalda 50 bin+ UID.")),
        dict(film="s5", dur=2.4, tab=T("AI", "YAPAY ZEKÂ"), head=T(f'NOW WE ARE {F["peak"]}', f'ŞİMDİ {F["peak"]} KİŞİYİZ'),
             text=T(f'Counted since {F["since"]}: {short(F["tokens"])} tokens, and {F["peak"]} AI sessions at the same moment at the peak. I still decide what ships.',
                    f'{F["since"]} tarihinden beri sayılıyor: {short(F["tokens"])} token, zirvede aynı anda {F["peak"]} yapay zekâ oturumu. Neyin yayına gireceğine hâlâ ben karar veriyorum.')),
    ]


def story(F, nw):
    A = acts(F)
    N, D = len(A), 5.0
    L = N * D
    title = T("How it started, in five scenes. ", "Nasıl başladı, beş sahnede. ") + " ".join(f'{a["head"]}: {a["text"]}' for a in A)
    W, sh = (600, 500) if nw else (1200, 750)
    m = 44 if nw else 56
    P = Poster(W, 1000, SOLO, title, bg=INK)
    rest = 4
    low = 0
    for i, a in enumerate(A):
        t0, t1 = i / N * 100, (i + 1) / N * 100
        fr = [(0, {"o": 1 if i == 0 else 0})]
        if i:
            fr += [(t0, {"o": 1})]
        if i < N - 1:
            fr += [(t1, {"o": 0})]
        fr += [(100, dict(fr[-1][1]))]
        pic = P.film(a["film"] + ("n" if nw else ""), 0, 0, W, sh, dur=a["dur"], rest=.3, crop=(.125, 0, .75, 1) if nw else None)
        P.add(P.anim(pic, fr, L, "step", rest=(rest + .5) / N))
        # words slide in after the cut
        hs = min(P.fit(a["head"], W - 2 * m), 84 if nw else 112)
        y = sh + (78 if nw else 74) + P.cap(hs)
        if nw:
            tx, ye = P.para(a["text"], m, y + 48 + head_pad(a["head"])[1] * .7, 24, W - 2 * m, 1.4, fill=BONE)
        else:
            y = sh + 66 + P.cap(112)
            tx, ye = P.para(a["text"], 700, sh + 80, 22, 444, 1.42, fill=BONE)
            hs = min(P.fit(a["head"], 590), 112)
        low = max(low, ye, y)
        g = P.text(a["head"], m, y, hs, "d", ORANGE) + tx
        q = .7 / L * 100
        fr = [(0, {"x": 0, "y": 22, "o": 0})]
        if i:
            fr += [(t0, {"x": 0, "y": 22, "o": 0})]
        fr += [(t0 + q, {"x": 0, "y": 0, "o": 1}), (t1 - q * .35, {"x": 0, "y": 0, "o": 1}), (t1, {"x": 0, "y": -10, "o": 0})]
        if i < N - 1:
            fr += [(100, {"x": 0, "y": -10, "o": 0})]
        P.add(P.anim(g, fr, L, "out", rest=(rest + .5) / N))
    # shutter: an ink and a lime blade cross the picture on every cut
    c = P.clip(f'<rect width="{W}" height="{sh}"/>')
    for col, lag, wd in ((LIME, 0, .2), (INK, .07, 1.0)):
        w = W * wd
        blade = f'<rect x="{n(-w)}" width="{n(w)}" height="{sh}" fill="{col}"/>'
        half = .30 / D * 100
        fr = [(0, {"x": 0, "y": 0}), (half, {"x": (W + w) / 2, "y": 0}), (half * 2, {"x": W + w, "y": 0}), (100, {"x": W + w, "y": 0})]
        P.add(f'<g clip-path="{c}">{P.anim(blade, fr, D, "linear", delay=-.30 + lag * .5 - .0, rest=1)}</g>')
    # timeline
    gap = 6
    seg = (W - 2 * m - gap * (N - 1)) / N
    ty = sh + 26 if nw else sh + 28
    for i, a in enumerate(A):
        x = m + i * (seg + gap)
        P.add(f'<rect x="{n(x)}" y="{ty}" width="{n(seg)}" height="6" fill="#3a3b35"/>')
        t0, t1 = i / N * 100, (i + 1) / N * 100
        fr = [(0, {"sx": 0.0001, "sy": 1})] + ([(t0, {"sx": 0.0001, "sy": 1})] if i else []) + [(t1, {"sx": 1, "sy": 1})] + ([(100, {"sx": 1, "sy": 1})] if i < N - 1 else [])
        P.add(f'<g transform="translate({n(x)} {ty})">' + P.anim(f'<rect width="{n(seg)}" height="6" fill="{LIME}"/>', fr, L, rest=(rest + .5) / N) + "</g>")
    P.h = round(low + 46)
    return P


# ------------------------------------------------------------------ keyboard of technologies
def even_rows(items, width, gap):
    """Breaks the keys into the fewest rows that fit, with rows as equal as possible."""
    size = lambda r: sum(w for _, w in r) + gap * (len(r) - 1)
    best = None
    for cut in range(2 ** (len(items) - 1)):
        rows, cur = [], [items[0]]
        for i, it in enumerate(items[1:]):
            if cut >> i & 1:
                rows.append(cur)
                cur = []
            cur.append(it)
        rows.append(cur)
        ws = [size(r) for r in rows]
        if max(ws) <= width and (best is None or (len(rows), max(ws) - min(ws)) < best[0]):
            best = ((len(rows), max(ws) - min(ws)), [(r, size(r)) for r in rows])
    return best[1]


def head_pad(s):
    """Extra room above and below a headline for accents and cedillas."""
    return (14 if any(c in "ĞİÖÜÂÄÉÈÊÀÁÍÓÚÑ" for c in s) else 0), (16 if any(c in "ŞÇ" for c in s) else 0)


def keyboard(F, th, nw):
    G = F["J"]["skills"]["groups"]
    k = studio.LANGS.index(studio.LANG)
    N = len({x for g in G for x in g["keys"]})
    title = T("Technologies: ", "Teknolojiler: ") + "; ".join(f'{g["title"][k]}: {", ".join(g["keys"])}' for g in G)
    W, m = (600, 44) if nw else (1200, 56)
    P = Poster(W, 100, th, title)
    dark = th["name"] == "dark"
    L = T(f"{N} KEYS, ALL WORN", f"{N} TUŞ, HEPSİ AŞINMIŞ")
    hs = P.fit(L, 512) if nw else min(104, P.fit(L, 1088))
    up, dn = head_pad(L)
    y = m + up + P.cap(hs) + 6
    P.add(P.text(L, m, y, hs, "d"))
    y += 36 + dn
    pal = dict(hot=(ORANGE, "#a42a08", INK), second=(LIME, "#8a930f", INK), ink=((BONE, "#8d887c", INK) if dark else (INK, "#4d4e47", BONE)))
    fs, kh, dep, gp = (23, 56, 11, 9) if nw else (22, 58, 12, 10)
    seq = 0
    for g in G:
        P.add(f'<path d="M{m} {n(y)}H{W - m}" stroke="{th["line"]}" stroke-width="2"/>')
        top = y
        if nw:
            P.add(P.text(g["title"][k], m, y + 56, 46, "d"))
            t, yy = P.para(g["text"][k], m, y + 92, 22, 512, 1.38, fill=th["mute"])
            P.add(t)
            kx0, ky, kw_ = m, yy + 28, 512
        else:
            P.add(P.text(g["title"][k], m, y + 62, min(48, P.fit(g["title"][k], 430)), "d"))
            t, yy = P.para(g["text"][k], m, y + 98, 20, 400, 1.38, fill=th["mute"])
            P.add(t)
            kx0, ky, kw_ = 520, y + 30, 624
        face, side, ink = pal[g["color"]]
        rows = even_rows([(key, max(kh, P.width(key, fs, "s") + 40)) for key in g["keys"]], kw_, gp)
        for r, (row, rw) in enumerate(rows):
            grow = (kw_ - rw) / len(row)
            x = kx0
            for key, w in row:
                w += grow
                yk = ky + r * (kh + dep + 8)
                P.add(f'<rect x="{n(x)}" y="{n(yk + dep)}" width="{n(w)}" height="{kh}" rx="10" fill="{side}"/>')
                cap = (f'<rect x="{n(x)}" y="{n(yk)}" width="{n(w)}" height="{kh}" rx="10" fill="{face}"/>'
                       f'<rect x="{n(x + 6)}" y="{n(yk + 3)}" width="{n(w - 12)}" height="{kh - 11}" rx="7" fill="#fff" opacity=".13"/>'
                       + P.text(key, x + w / 2, yk + kh / 2 - 2 + P.cap(fs, "s") / 2, fs, "s", ink, "middle"))
                P.add(P.anim(cap, [(0, {"x": 0, "y": 0}), (2.2, {"x": 0, "y": dep - 2}), (6, {"x": 0, "y": 0}), (100, {"x": 0, "y": 0})], 9, "sine",
                             delay=-9 + ((seq * 23) % 53) * .165, rest=.022 if seq % 11 == 4 else .5))
                seq += 1
                x += w + gp
        ky += len(rows) * (kh + dep + 8)
        y = max(yy + 34, ky + 20)
    P.h = round(y + 18)
    return P


# ------------------------------------------------------------------ products
def _product(film, title, name, line, tag):
    P = Poster(600, 520, SOLO, title, bg=INK)
    P.add(P.film(film, 0, 0, 600, 340, dur=3.0 if FILM[film]["n"] > 24 else 2.4, rest=.2))
    s = min(112, P.fit(name, 330))
    P.add(P.text(name, 40, 362 + P.cap(112), s, "d", BONE), P.text(line, 41, 494, min(27, P.fit(line, 519, "s")), "s", "#b9b4a9"))
    if tag:
        w = P.width(tag, 22, "s") + 36
        P.add(f'<rect x="{n(560 - w)}" y="374" width="{n(w)}" height="42" rx="21" fill="{ORANGE}"/>', P.text(tag, 560 - w / 2, 403, 22, "s", INK, "middle"))
    return P


def fryway(F):
    return _product("fryway", T("Fryway: party kitchen game for 1 to 8 players, phones are the controllers. Play at fryway.gomm.bot", "Fryway: 1 ile 8 kişilik mutfak partisi oyunu, kumanda telefonlar. fryway.gomm.bot adresinde oynanır"),
                    "FRYWAY", T("Kitchen party game, played by phone.", "Telefonla oynanan mutfak partisi."), T("Play now", "Oyna"))


def vantis(F):
    return _product("vantis", T("Vantis: hero shooter stats tracker and companion site. Open rivals.gomm.bot", "Vantis: Marvel Rivals istatistik ve yardımcı sitesi. rivals.gomm.bot"),
                    "VANTIS", T("Marvel Rivals stats and companion.", "Marvel Rivals istatistik ve yardımcı."), T("Live", "Yayında"))


def adpilot(F):
    return _product("adpilot", T("AdPilot: ads and SEO control panel where every spend waits for approval. Open adpilot.gomm.bot", "AdPilot: her harcamanın onay beklediği reklam ve SEO paneli. adpilot.gomm.bot"),
                    "ADPILOT", T("No ad spends without your approval.", "Onayın olmadan reklam harcamaz."), T("Live", "Yayında"))


def lintech(F):
    return _product("lintech", T("Lintech Studio: apps, sites, bots and playable demos. Open lintechdev.com", "Lintech Studio: uygulama, site, bot ve oynanabilir demolar. lintechdev.com"),
                    "LINTECH", T("My studio, with demos you can play.", "Stüdyom, oynanabilir demolarla."), T("Studio", "Stüdyo"))


# ------------------------------------------------------------------ the writer
def writer(F, nw):
    link = F["J"]["links"].get("writer")
    head = T(["ONE WRITES CODE", "ONE WRITES POEMS"], ["BİRİ KOD YAZAR", "BİRİ ŞİİR"])
    txt = T("Same head, different hair. The developer has keys for hair, the writer has pens. ", "Kafa aynı, saç farklı. Yazılımcının saçı tuş, yazarınki kalem. ") + (
        T("The poems and stories are one click away.", "Şiirler ve hikâyeler bir tık uzakta.") if link else
        T("The writer's site is being built, and this picture will open it.", "Yazarın sitesi hazırlanıyor, bu resim o siteyi açacak."))
    W, sh, m = (600, 424, 44) if nw else (1200, 660, 56)
    P = Poster(W, 1000, SOLO, " / ".join(head) + ". " + txt, bg=INK)
    P.add(P.film("meet", 0, 0, W, sh, dur=4, rest=.1, crop=(.11, .07, .78, .88) if nw else (0, .07, 1, .88)))
    if nw:
        y = sh + 40
        for i, l in enumerate(head):
            s = min(P.fit(l, 512), 96)
            y += P.cap(s) + head_pad(l)[0] * 1.4
            P.add(P.text(l, m, y, s, "d", (ORANGE, BONE)[i]))
            y += 16
        t, y = P.para(txt, m, y + 34 + T(0, 14), 24, 512, 1.4, fill=BONE)
        P.add(t)
        P.h = round(y + 44)
    else:
        s = min(P.fit(l, 560) for l in head)
        s = min(s, 92)
        y = sh + T(44, 60) + P.cap(s)
        P.add(P.text(head[0], m, y, s, "d", ORANGE), P.text(head[1], m, y + T(16, 36) + P.cap(s), s, "d", BONE))
        t, _ = P.para(txt, 700, sh + 66, 22, 444, 1.42, fill=BONE)
        P.add(t)
        P.h = round(y + T(16, 50) + P.cap(s) + 48)
    return P


# ------------------------------------------------------------------ language keys
NAMES = dict(en=("ENGLISH", "English"), tr=("TÜRKÇE", "Türkçe"), de=("DEUTSCH", "Deutsch"), es=("ESPAÑOL", "Español"), fr=("FRANÇAIS", "Français"))


def lang_key(code, on):
    """One key of the language row at the top of the README. The language being read is orange and held down."""
    word, title = NAMES[code]
    P = Poster(200, 84, SOLO, title, bg="none", radius=0)
    i = list(NAMES).index(code)
    face, side, ink = (ORANGE, "#a42a08", INK) if on else (BONE, "#8d887c", INK)
    s = 32
    cap = (f'<rect x="5" y="6" width="190" height="58" rx="11" fill="{face}"/><rect x="11" y="9" width="178" height="46" rx="8" fill="#fff" opacity=".16"/>'
           + P.text(word, 100 + (9 if on else 0), 32 + P.cap(s) / 2, s, "d", ink, "middle", track=.6))
    P.add(f'<rect x="5" y="20" width="190" height="58" rx="11" fill="{side}"/>')
    if on:
        x = 100 + 9 - P.width(word, s, "d", .6) / 2 - 17
        dot = P.anim(f'<circle r="6.5" fill="{INK}"/>', [(0, {"sx": 1, "sy": 1, "o": .55}), (60, {"sx": 2.3, "sy": 2.3, "o": 0}), (100, {"sx": 2.3, "sy": 2.3, "o": 0})], 2.4)
        P.add(f'<g transform="translate(0 9)">{cap}<g transform="translate({n(x)} 32)">{dot}<circle r="6.5" fill="{INK}"/></g></g>')
    else:  # the other keys go down one after another, so they read as something to press
        P.add(P.anim(cap, [(0, {"x": 0, "y": 0}), (4, {"x": 0, "y": 10}), (10, {"x": 0, "y": 0}), (100, {"x": 0, "y": 0})], 6, "sine", delay=-6 + i * .45))
    return P


CAST = dict(hero=hero, story=story, writer=writer)
SOLOS = {"work-fryway": fryway, "work-vantis": vantis, "work-adpilot": adpilot, "work-lintech": lintech}
