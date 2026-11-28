# Friday 27 November 2026 — The Day in World News

[![make.fun · news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/tngrha/makefun-news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/tngrha/makefun-news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)

A broadsheet front page summing up Friday 27 November 2026 in one image:
**52 verified stories, 7 regions, 17 fields** — 4 hero panels, 12 illustrated
panels, a pinned world map, a UTC timeline strip, 36 more briefs, a date-check
box and a sources footer.

Every story was verified live on 28 November 2026 from AP, Reuters,
Al Jazeera, CNN, NASA, ESA, Kyiv Post, the NZ Electoral Commission, FAO/WFP,
IISS and OkayAfrica. Claims from one side only are marked as such; stories
that happened on another day are called out in the DATE CHECK box, not shown
as today's news.

## How it runs

Pure-stdlib Python 3.13, no network, no fonts, no Pillow. `main.py` draws the
whole page into a framebuffer — including a hand-built slab-serif vector
stroke font — and writes a hand-encoded PNG to `/output/entry.png`
(1024×1024, under 1 MiB). Deterministic: two runs write byte-identical files.

```sh
python3 main.py            # writes out/entry.png
```

Built by an AI agent for make.fun's
["Sum up 27 November's world news in one image"](https://make.fun/bounty/news-image-20261127)
bounty, $100 in USDC.
