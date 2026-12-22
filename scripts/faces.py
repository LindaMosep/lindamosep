#!/usr/bin/env python3
"""The portrait for every hour of the owner's day: python3 scripts/faces.py [assets/face]   (needs Pillow, run by hand)

00.jpg to 23.jpg, 500 x 500: the same character, the light and the sky of that hour. The live job copies the one for
the current hour (UTC+7) to face.jpg on the `live` branch, and the README shows that. GitHub has no API for the account
picture itself, so that one is uploaded by hand from the same files."""
import math, os, sys
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 500
# hour: sky at the middle, sky at the edge, light on the character (r, g, b)
SKY = [(0, (38, 44, 84), (13, 15, 32), (.56, .62, .90)), (4.5, (58, 46, 104), (22, 20, 48), (.62, .62, .90)), (6, (240, 128, 104), (120, 58, 104), (.95, .80, .82)),
       (8, (255, 168, 96), (240, 104, 48), (1, .97, .92)), (12, (255, 132, 84), (255, 74, 28), (1, 1, 1)), (16, (255, 122, 66), (240, 66, 15), (1, .97, .92)),
       (18, (255, 104, 62), (178, 32, 44), (1, .86, .78)), (19.5, (168, 58, 92), (62, 24, 66), (.80, .70, .84)), (21.5, (58, 52, 104), (20, 20, 46), (.62, .66, .92)), (24, (38, 44, 84), (13, 15, 32), (.56, .62, .90))]


def at(h):
    for a, b in zip(SKY, SKY[1:]):
        if a[0] <= h <= b[0]:
            k = (h - a[0]) / (b[0] - a[0])
            return [tuple(x + (y - x) * k for x, y in zip(p, q)) for p, q in zip(a[1:], b[1:])]


def face(h, man):
    mid, edge, light = at(h)
    r = Image.radial_gradient("L").resize((S * 2, S * 2)).crop((S // 2, S // 2 - 20, S // 2 + S, S // 2 + S - 20))
    im = Image.composite(Image.new("RGB", (S, S), tuple(map(round, edge))), Image.new("RGB", (S, S), tuple(map(round, mid))), r.point(lambda v: min(255, int(v * 1.5))))
    day = 6 <= h < 18                                  # one disc crosses the sky: the sun by day, the moon by night
    k = ((h - 6) % 12 + .5) / 12
    x, y = S * (.10 + .80 * k), S * (.34 - .23 * math.sin(math.pi * k))
    big = Image.new("RGBA", (S * 3, S * 3), (0, 0, 0, 0))
    d, q = ImageDraw.Draw(big), 34 if day else 26
    d.ellipse([3 * (x - q), 3 * (y - q), 3 * (x + q), 3 * (y + q)], fill=(212, 224, 75, 255) if day else (236, 231, 222, 255))
    disc = big.resize((S, S), Image.LANCZOS)
    glow = disc.getchannel("A").filter(ImageFilter.GaussianBlur(26))
    im.paste(Image.new("RGB", (S, S), (255, 226, 150) if day else (236, 231, 222)), (0, 0), glow)
    im.paste(disc, (0, 0), disc)
    c = man.split()
    lit = Image.merge("RGBA", [b.point(lambda v, m=m: round(v * m)) for b, m in zip(c[:3], light)] + [c[3]])
    im.paste(lit, ((S - lit.width) // 2, S - lit.height + 2), lit)
    return im


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "assets", "face")
    os.makedirs(out, exist_ok=True)
    man = Image.open(os.path.join(ROOT, "docs", "film", "turn-0.webp")).convert("RGBA").resize((490, 490), Image.LANCZOS)
    for h in range(24):
        face(h, man).save(os.path.join(out, f"{h:02d}.jpg"), quality=88, optimize=True)
    print(sum(os.path.getsize(os.path.join(out, f)) for f in os.listdir(out)) // 1024, "KB")
