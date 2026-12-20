<div align="center">

# Linda Mosep

**Game developer · AI agent systems · SaaS**

I build games, autonomous AI agent pipelines and small SaaS products that actually run in production.
5+ years at Lintech, 400+ completed Fiverr orders at a 5.0 rating, and Bot Lead of the official Bybit UID Verification Bot: bots, automation, API integrations, mobile and desktop apps.

<img src="assets/factory.svg" alt="Animated automation factory: plan, build, test, ship" width="800"/>
<img src="assets/overview.svg" alt="GitHub overview" width="800"/>
<img src="assets/activity.svg" alt="Activity, last 30 days" width="800"/>
<img src="assets/languages.svg" alt="Languages" width="800"/>
<a href="https://lindamosep.github.io/lindamosep/"><!-- tokens:start -->
<img src="https://raw.githubusercontent.com/LindaMosep/lindamosep/live/tokens.svg" alt="AI token usage: 34.4B tokens processed in total, 31.2B in the last 30 days" width="800"/>
<!-- tokens:end --></a>
<a href="https://lindamosep.github.io/lindamosep/"><img src="https://raw.githubusercontent.com/LindaMosep/lindamosep/live/ai.svg" alt="How I work with AI: hand-typed messages, hourly rhythm, cache hit rate, tools per message, parallel sessions and model mix (counts only)" width="800"/></a>

</div>

## Work with us

<div align="center">

<a href="https://www.fiverr.com/lindamosep"><img src="assets/fiverr.svg" alt="Fiverr profile" width="800"/></a>
<a href="https://www.fiverr.com/lindamosep"><img src="assets/showcase-bybit-uid-bot.svg" alt="Bybit UID Verification Bot" width="800"/></a>

<a href="https://www.fiverr.com/lindamosep"><img src="assets/fiverr-qr.svg" alt="QR code to the Fiverr profile" width="164"/></a>
&nbsp;&nbsp;
<a href="https://www.fiverr.com/lindamosep"><img src="assets/hire.svg" alt="Hire me on Fiverr" width="420"/></a>

**Contact: Fiverr only.** Orders, questions and quotes go through [www.fiverr.com/lindamosep](https://www.fiverr.com/lindamosep).

</div>

## What we build

<div align="center">

<a href="https://fryway.gomm.bot"><img src="assets/panel-fryway.svg" alt="Fryway: multiplayer pixel kitchen game, phones are the controllers" width="400"/></a>
<a href="https://gomm.bot"><img src="assets/panel-gomm.svg" alt="gomm.bot: home of our live products" width="400"/></a>
<a href="https://www.fiverr.com/lindamosep"><img src="assets/panel-trading.svg" alt="Trading bots: crypto exchange automation" width="400"/></a>
<a href="https://www.fiverr.com/lindamosep"><img src="assets/panel-relaymsg.svg" alt="relaymsg: Discord message relay bot" width="400"/></a>

<img src="assets/projects.svg" alt="Current projects and their status" width="800"/>

</div>

## Featured projects

| Project | What it is |
|---|---|
| **[Fryway](https://fryway.gomm.bot)** (private) | Multiplayer pixel-art kitchen game where phones are the controllers, built with its own playtest engine and an AI "bureau" workflow. A tycoon build mode (one kitchen to a chain) is in development. |
| **Lintech OS** (private) | Operations layer that runs a team of AI agents: task splitting, audit gates, usage tracking. |
| **[Vantis / Rivals](https://rivals.gomm.bot)** (private) | Marvel Rivals stats tracker and companion site. |
| **Chaoly** (private) | Rental platform for motorbikes, scooters and monitors: live map, verification queue, delivery to a pin. |
| **[AdPilot](https://adpilot.gomm.bot)** (private) | Ads and SEO control panel; every spend or publish waits in an approval queue. |
| **Fryway Ops** (private) | AI operations system for freelance gig management. |
| **Seyir / Akis** (private) | Home media hub for movies, series, YouTube and music. |
| **relaymsg** (private) | Discord message relay: listener, delivery bot, API, admin panel, watchdog. |
| [Discord bot collection](https://github.com/LindaMosep?tab=repositories&q=Discord) | Many C# Discord and Telegram bots (open source). |
| [VoiceProcessingProject-public](https://github.com/LindaMosep/VoiceProcessingProject-public) | Voice processing in Python. |
| [QR-Code-Generator](https://github.com/LindaMosep/QR-Code-Generator) | QR code generator in C#. |

## Stack

![C#](https://img.shields.io/badge/C%23-239120?logo=csharp&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black)
![Node.js](https://img.shields.io/badge/Node.js-339933?logo=nodedotjs&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Go](https://img.shields.io/badge/Go-00ADD8?logo=go&logoColor=white)
![Dart](https://img.shields.io/badge/Dart-0175C2?logo=dart&logoColor=white)
![Unity](https://img.shields.io/badge/Unity-000000?logo=unity&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![Claude](https://img.shields.io/badge/Claude_Code-D97757?logo=anthropic&logoColor=white)
![Discord](https://img.shields.io/badge/Discord_API-5865F2?logo=discord&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram_API-26A5E4?logo=telegram&logoColor=white)

## Developer cards

The same card set (Fiverr card, animated showcase cards, QR code, hire button) can be generated for any developer on the team from one JSON file:

```bash
pip install segno                      # QR codes
cp devcards/example.json devcards/<handle>.json   # edit: handle, Fiverr link, numbers, highlights, colors
python3 scripts/devcard.py devcards/<handle>.json --out cards/<handle> --readme
```

`--readme` prints a ready "Work with us" block for that developer's profile README. Config fields: `handle`, `fiverr_url`, `theme` (accent colors), `fiverr` (orders, rating, response time, active gigs, repeat buyers), `notable_client`, `categories`, `reviews` (real reviews only, shortened, country instead of name) and `showcases`. An optional `fiverr_data` feed file can supply live numbers; its `override` object always wins, so owner-stated values are never replaced by a partial feed.

## About the cards

The cards are generated by [`scripts/`](scripts) and refreshed daily by [GitHub Actions](.github/workflows/stats.yml); project panels come from [`data/projects.json`](data/projects.json). They are pure SVG (CSS and SMIL animation, no JavaScript) in a fixed dark theme. A faint factory scene (conveyors, robot arms, gears, a building going up) loops behind the content and stops when the viewer prefers reduced motion.
Private repositories contribute to totals only; no names, content or customer details are published. Line counts come from git history (lockfiles, dist, node_modules, images and JSON excluded; bulk vendored imports ignored); language lines are estimated from bytes.
The Fiverr card shows public profile metrics only (no customer names, order details or earnings). The Bybit UID Verification Bot is an official Bybit community bot; Linda Mosep was its Bot Lead.

<sub>Maintainer setup: add a `GH_TOKEN` secret (classic PAT with `repo` and `read:user`) so private repos are counted, and optionally `FIVERR_STATS_URL` (+ `FIVERR_STATS_TOKEN`) pointing at a read-only JSON summary. Fallback option: [github-readme-stats](https://github.com/anuraghazra/github-readme-stats).</sub>
