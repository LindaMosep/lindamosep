#!/usr/bin/env python3
"""Every repository of the account as a public list: python3 scripts/repo_list.py raw.json docs/projects.json

raw.json: gh repo list LindaMosep --limit 400 --json name,isPrivate,isFork,isArchived,primaryLanguage,description,createdAt,pushedAt,url

Same rule as data/projects.json: no customer names, no revenue, no names of private repositories. A private one
leaves this script as kind + language + year and month, nothing else. Public ones keep their name and link, except
those named after the person they were made for (handle-Title), which get the neutral title too."""
import json, re, sys, time

NAMED = re.compile(r"^-?[a-z][a-z0-9_]{4,}-[A-Z]")      # zed123-ShopBot: a customer's handle, then the title
KINDS = (      # first match wins; the page has the words for each kind in five languages
    ("mod", r"mods?\b|modlol|mods$"),
    ("discord", r"discord|dcbot|guild"),
    ("telegram", r"telegram|tg-?bot|tgshop|\btg\b"),
    ("ai", r"\bai\b|\bllm|gpt|claude|lintech-chat|voice|speech"),
    ("trading", r"copytrad|liquidation|hyblock|bybit|crypto|\bnft"),
    ("api", r"api\b|api$|backend"),
    ("game", r"game|unity|blox|rivals|fryway|apexion"),
    ("bot", r"bot\b|bot$|relay"),
    ("app", r"\bapp\b|app$|tracker|flutter|android"),
    ("site", r"site|website|html|shop|store"),
    ("tool", r"tool|generator|search|translat|desktop"),
)
BY_LANG = {"HTML": "site", "CSS": "site", "Svelte": "site", "TypeScript": "app", "JavaScript": "app", "Dart": "app", "Kotlin": "app", "Shell": "tool"}


def words(name):
    """BybitGlobalDiscordBot -> bybit global discord bot"""
    return re.sub(r"[-_.\s]+", " ", re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name)).lower().strip()


def kind(r, lang):
    for text in (words(r["name"]) + " " + r["name"].lower(), (r.get("description") or "").lower()):
        for k, rx in KINDS:
            if re.search(rx, text):
                return k
    return BY_LANG.get(lang, "code")


def public_list(raw):
    out = []
    for r in raw:
        lang = (r.get("primaryLanguage") or {}).get("name")
        d = {"kind": kind(r, lang), "lang": lang, "since": r["createdAt"][:7], "push": r["pushedAt"][:7]}
        if r["isPrivate"]:
            d["private"] = 1
        elif not NAMED.match(r["name"]):
            d.update(name=r["name"], url=r["url"], push=r["pushedAt"][:10])
        if r.get("isFork"):
            d["fork"] = 1
        if r.get("isArchived"):
            d["archived"] = 1
        out.append(d)
    # newest first; inside one month the open ones lead, and private ones follow in an order that says nothing
    out.sort(key=lambda d: (d["kind"], d["lang"] or "", d["since"]))
    out.sort(key=lambda d: (d["push"][:7], "name" in d, d["push"]), reverse=True)
    return out


def leaks(items, raw):
    """Names that must not appear in the output but do."""
    text = json.dumps([{k: v for k, v in d.items() if k not in ("lang", "kind")} for d in items]).lower()
    shown = {d["name"].lower() for d in items if "name" in d}
    hidden = {r["name"].lower() for r in raw if r["isPrivate"] or NAMED.match(r["name"])}
    return sorted(h for h in hidden if '"%s"' % h in text or "/%s\"" % h in text or h in shown)


def main():
    raw = json.load(open(sys.argv[1], encoding="utf-8"))
    if not any(r["isPrivate"] for r in raw):
        sys.exit("no private repositories visible (is the token set?), keeping the last list")
    items = public_list(raw)
    if leaks(items, raw):
        sys.exit("a private name got into the list, not written")
    stat = {"at": int(time.time()), "all": len(raw), "public": sum(not r["isPrivate"] for r in raw), "private": sum(r["isPrivate"] for r in raw),
            "forks": sum(bool(r["isFork"]) for r in raw)}
    old = {}
    try:
        old = json.load(open(sys.argv[2], encoding="utf-8"))
    except (OSError, ValueError):
        pass
    if old.get("all", 0) > 1.3 * len(raw):
        sys.exit("the list shrank by a third, keeping the last one")
    with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({**stat, "repos": items}, ensure_ascii=False, separators=(",", ":")).replace('{"kind"', '\n{"kind"') + "\n")
    print(f'{stat["all"]} repositories, {stat["public"]} public, {stat["private"]} private, {stat["forks"]} forks')


if __name__ == "__main__":
    main()
