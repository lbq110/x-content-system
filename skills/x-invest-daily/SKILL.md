---
name: x-invest-daily
description: Daily scan 6 investment bloggers, score tweets by investment value, generate Top 10 picks with Obsidian vault report.
---

# X Investment Daily

## When to Use

- **Manual**: `/x-invest-daily` — scan investment bloggers and generate today's top 10
- **Scheduled**: runs daily via cron at 9:00am

## What It Does

1. Fetches latest tweets from 6 analyzed investment bloggers
2. Scores by: investment keywords, data density, analysis depth, ticker mentions, engagement
3. Categorizes: AI供应链/半导体, 宏观/货币政策, 期权/衍生品, 实盘/交易, 基本面/估值, 市场观点
4. Selects Top 10 most valuable investment insights
5. Saves to `invest_daily_picks/invest_YYYY-MM-DD.json`
6. Generates Obsidian vault report in `参考资料/投资每日精选/`
7. Updates HTML gallery at `invest_picks.html`

## Usage

```bash
python3 ~/.claude/skills/x-invest-daily/invest_daily.py      # last 1 day
python3 ~/.claude/skills/x-invest-daily/invest_daily.py 3    # last 3 days
```

## Bloggers (6)

| Blogger | Score | Focus |
|---------|-------|-------|
| @aleabitoreddit | 4.6 | AI供应链瓶颈投资，光子学 |
| @qinbafrank | 4.4 | 科技产业+全球流动性+周期 |
| @charliebilello | 4.1 | 历史数据图表，机构级策略 |
| @maojietrading | 4.1 | 16年纽交所老兵，量化实战 |
| @xiaomustock | 4.0 | 期权实盘，半导体/光通信 |
| @morganhousel | 3.5 | 投资行为学，长线思维 |

## Scoring

| Signal | Points |
|--------|--------|
| 3+ invest keywords | +40 |
| Contains data ($, %, 亿) | +15 |
| Long analysis (300+ chars) | +15 |
| Ticker mention ($MRVL etc) | +10 |
| Likes 500+ | +25 |
| Blogger score × 5 | +17-23 |

## Categories

- AI供应链/半导体 — 芯片、光通信、HBM、CPO
- 宏观/货币政策 — Fed、CPI、利率、流动性
- 期权/衍生品 — 期权策略、Greeks、IV
- 实盘/交易 — 持仓变动、买卖操作
- 基本面/估值 — PE、EPS、Revenue
- 市场观点 — 综合观点和判断
