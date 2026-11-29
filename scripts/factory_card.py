"""Hero card: the animated automation factory, fully visible (the other cards only show it faintly).
Usage: python3 scripts/factory_card.py [--out assets]"""
import argparse, os
from cardkit import E, factory, foot, head, write

W, H = 800, 300
STAGES = [("PLAN", "briefs, specs"), ("BUILD", "AI agent bureaus"), ("TEST", "playtests, audits"), ("SHIP", "live releases")]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="assets"); a = ap.parse_args()
    uid = "fc"
    s = [head(W, H, "Automation factory", "AI agent teams plan, build, test and ship real products every day", uid, bg=False)]
    s.append(factory(W, H, uid, opacity=0.95))
    for i, (name, note) in enumerate(STAGES):
        x = 28 + i * 150
        s.append(f'<g class="fade" style="animation-delay:{0.2 + i * 0.15:.2f}s">'
                 f'<rect x="{x}" y="82" width="140" height="44" rx="8" fill="var(--tile)" stroke="var(--c1)" stroke-opacity=".55"/>'
                 f'<text x="{x + 12}" y="101" class="lb a">{E(name)}</text><text x="{x + 12}" y="118" class="xs m">{E(note)}</text></g>')
        if i < len(STAGES) - 1:
            s.append(f'<path d="M{x + 142} 104h6" stroke="var(--c1)" stroke-width="2"/>')
    write(os.path.join(a.out, "factory.svg"), "".join(s) + foot(W, H, uid))


if __name__ == "__main__":
    main()
