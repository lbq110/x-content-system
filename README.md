# X Content System

An automated research and content creation system for AI video/image creators on X (Twitter).

**Every morning, this system scans 14 AI video bloggers across 3 languages, scores their latest posts, and recommends the Top 10 worth replicating.**

It also maintains a knowledge graph of 29 reusable knowledge atoms extracted from 3000+ tweets, organized by the CON/OPI/QST/SOL/CAS framework.

## What It Does

```
14 bloggers scanned daily → 3000+ tweets analyzed → 29 knowledge atoms extracted
                                                          ↓
    Daily Top 10 picks ← Scoring algorithm              Knowledge Graph
         ↓                                            (CON/OPI/QST/SOL/CAS)
    Gallery + HTML viewer                                   ↓
         ↓                                          Problem → Solution lookup
    Content creation workflow
         ↓
    Hook optimization → Publish to X
```

## Skills (5 automated tools)

| Skill | What it does | Trigger |
|-------|-------------|---------|
| `x-prompt-extractor` | Analyze any blogger's prompt methodology | Manual |
| `x-viral-creator` | Full workflow: Find → Extract → Create → Hook → Publish | Manual |
| `x-bookmark-sync` | Sync bookmarks from multiple X accounts, deduplicate, generate daily report | Daily 08:00 |
| `x-daily-picks` | Scan 14 bloggers → score → Top 10 picks with web gallery | Daily 08:30 |
| `x-invest-daily` | Scan 6 investment bloggers → Top 10 insights | Daily 09:00 |

## Knowledge Graph (29 nodes)

Built using dontbesilent's content structuring methodology:

| Type | Count | Meaning |
|------|-------|---------|
| **CON** Concept | 5 | Core definitions, frameworks |
| **OPI** Opinion | 5 | Methodology judgments |
| **QST** Question | 6 | Practical problems you'll face |
| **SOL** Solution | 8 | Verified solutions with templates |
| **CAS** Case | 4 | Full case study walkthroughs |

Example: **"How to maintain character consistency?"** → 4 solutions from 4 different bloggers:
1. Character Sheet anchoring (@aimikoda)
2. Four-step editing workflow (@AI_GIRL_DESIGN)
3. LoRA style transfer (@AIWarper)
4. LOCKED CONSISTENCY keywords (@Just_sharon7)

## Bloggers Analyzed (14 video/image creators)

| Rank | Blogger | Score | Language | Focus |
|------|---------|-------|----------|-------|
| 1 | @MrLarus | 4.6 | Chinese | Prompt templates, commercial |
| 1 | @liyue_ai | 4.6 | Chinese | Skill framework, beginner-friendly |
| 3 | @aimikoda | 4.5 | English | Storyboard + FACS expression control |
| 4 | @op7418 | 4.3 | Chinese | PPT Skill + video pipeline |
| 5 | @Just_sharon7 | 4.0 | English | Commercial ad videos |
| 6 | @LufzzLiz | 3.9 | Chinese | Open-source prompt library |
| 6 | @AIWarper | 3.9 | English | Multi-tool pipeline + LoRA |
| 8 | @AI_GIRL_DESIGN | 3.8 | Japanese | Realistic portraits |

## 8-Dimension Scoring System

Each blogger and each daily tweet is scored across:

1. **Prompt Transparency** — Do they share full copy-paste prompts?
2. **Technique Depth** — Do they explain WHY, share failures, AB tests?
3. **Style Diversity** — How many visual styles covered?
4. **Commercial Viability** — Can techniques directly make money?
5. **Tool Mastery** — Deep understanding of specific tools?
6. **Content Density** — Valuable posts per day?
7. **Influence** — Followers and engagement level?
8. **Reproducibility** — Can a beginner follow and get results?

## Setup

### Prerequisites

- macOS (uses Keychain for Chrome cookie decryption)
- Google Chrome with active X.com login
- Python 3.10+ with `cryptography` package
- Claude Code (for Skill integration)

### Install

```bash
# Clone
git clone https://github.com/YOUR_USERNAME/x-content-system.git
cd x-content-system

# Install dependency
pip install cryptography

# Copy skills to Claude Code
cp -r skills/* ~/.claude/skills/

# Configure your X accounts
# Edit skills/x-bookmark-sync/sync_bookmarks.py
# Replace YOUR_UID_1, YOUR_UID_2 with your X account user IDs

# Set up cron jobs
crontab -e
# Add:
# 0 8 * * * python3 ~/.claude/skills/x-bookmark-sync/sync_bookmarks.py 1
# 30 8 * * * python3 ~/.claude/skills/x-daily-picks/daily_picks.py 1
# 0 9 * * * python3 ~/.claude/skills/x-invest-daily/invest_daily.py 1
```

### Browse Picks

```bash
cd web && python3 -m http.server 8089
open http://localhost:8089/picks.html
```

## How It Works

### Chrome Cookie Extraction

The system reads your Chrome cookies to authenticate with X's GraphQL API. It handles Chrome 130+ encryption format (SHA256 host_key prefix).

### X GraphQL API

| Endpoint | QueryID | Use |
|----------|---------|-----|
| UserByScreenName | `pLsOiyHJ1eFwPJlNmLp4Bg` | Profile info |
| UserTweets | `V7H0Ap3_Hh2FyS75OCDO3Q` | Timeline |
| Bookmarks | `Fy0QMy4q_aZCpkO0PnyLYw` | Bookmarks |

QueryIDs may rotate — update if you get 404 errors.

## Project Structure

```
x-content-system/
├── README.md
├── skills/
│   ├── x-prompt-extractor/    # Analyze new bloggers
│   ├── x-viral-creator/       # Content creation workflow
│   ├── x-bookmark-sync/       # Bookmark sync + daily report
│   ├── x-daily-picks/         # AI blogger Top 10
│   └── x-invest-daily/        # Investment blogger Top 10
├── web/
│   ├── gallery.html           # Full tweet gallery (filterable)
│   ├── picks.html             # Daily Top 10 with X embeds
│   └── project-overview.html  # System architecture overview
└── docs/
    └── knowledge-graph.md     # CON/OPI/QST/SOL/CAS guide
```

## License

MIT
