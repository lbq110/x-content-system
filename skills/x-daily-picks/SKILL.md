---
name: x-daily-picks
description: Daily scan 14 AI video/image bloggers, score tweets, generate Top 10 picks page with date selector, save to Obsidian vault.
---

# X Daily Picks

## When to Use This Skill

- **Manual**: `/x-daily-picks` — scan bloggers and generate today's top 10
- **Scheduled**: runs daily via cron, auto-generates picks

## What It Does

1. Fetches latest tweets from 14 analyzed AI video/image bloggers
2. Scores each tweet by: prompt keywords, tutorial signals, engagement, blogger rating
3. Selects Top 10 most worth-replicating content
4. Saves daily picks JSON to `daily_picks/picks_YYYY-MM-DD.json`
5. Updates gallery HTML (with date picker)
6. Generates Obsidian vault report in `参考资料/图文每日精选/`

## Usage

```bash
# Today's picks (default)
python3 ~/.claude/skills/x-daily-picks/daily_picks.py

# Last 3 days
python3 ~/.claude/skills/x-daily-picks/daily_picks.py 3
```

## Browse Picks

```bash
open http://localhost:8089/picks.html
```

Date picker lets you browse any day's picks.

## Bloggers Scanned (14)

MrLarus, liyue_ai, aimikoda, op7418, Just_sharon7, LufzzLiz, AIWarper,
AI_GIRL_DESIGN, 0xbisc, GlitterPixely, chrisfirst, sakaguchi_ymt

## Scoring System

| Signal | Points |
|--------|--------|
| 2+ prompt keywords | +40 |
| Contains full prompt | +30 |
| Tutorial/workflow steps | +20 |
| Likes 1000+ | +30 |
| Likes 500+ | +25 |
| Likes 200+ | +20 |
| Has media | +10 |
| Blogger score × 5 | +12-23 |

## Gallery Features

Web page at `http://localhost:8089/picks.html`:

- **X Embed Widget** — each card embeds the original tweet with images/videos inline via Twitter's official widget.js
- **Date Picker** — switch between any day's Top 10 picks
- **Tags** — VIDEO / PHOTO / 教程 / 提示词 badges on each card
- **Actions** — "选这个模仿" button + "在 X 上查看原帖" link

## Optimization Log

### v1.1 — Embed & Date Picker
- Added X tweet embed (images/videos visible inline)
- Added date picker for browsing historical picks
- Auto-extract tweet_id from URL for embed
- Fallback to gallery_picks_clean.json when date has no data

### v1.0 — Initial Release
- 14 bloggers, scoring system, Top 10 selection
- Daily cron at 8:30am
- Obsidian vault report in 参考资料/图文每日精选/
