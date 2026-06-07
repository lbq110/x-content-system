---
name: x-bookmark-sync
description: Daily sync X bookmarks from multiple accounts (your_account_1 + your_account_2), deduplicate, categorize, update Obsidian vault, generate daily report. Run manually or via scheduled routine.
---

# X Bookmark Sync

## When to Use This Skill

- **Manual run**: `/x-bookmark-sync` — sync bookmarks and generate today's report
- **Scheduled**: runs daily via routine, auto-generates report in vault

## What It Does

1. Reads Chrome cookies for each configured X account
2. Fetches recent bookmarks via X GraphQL API
3. Deduplicates against all previously synced bookmarks
4. Categorizes each bookmark (自媒体/AI工具/创业/投资/其他)
5. Generates a daily report in `参考资料/书签日报/`
6. Updates the vault index total count

## Accounts

| Account | UID | Chrome Profile |
|---------|-----|----------------|
| @your_account_1 | 1639371955366428672 | Default |
| @your_account_2 | 1611356185206358017 | Default |

Note: If both accounts use the same Chrome profile, only the currently logged-in account's bookmarks will be fetched. Switch accounts and run again to get both.

## Usage

```bash
# Sync last 1 day (default)
python3 ~/.claude/skills/x-bookmark-sync/sync_bookmarks.py

# Sync last 3 days
python3 ~/.claude/skills/x-bookmark-sync/sync_bookmarks.py 3
```

## Output

### Daily Report
```
参考资料/书签日报/书签日报-2026-06-06.md
```

Contains:
- Total new bookmarks count
- Category breakdown
- Top 5 by likes
- All bookmarks organized by category with links

### Raw Data
```
~/x-content-system/data/bookmarks_sync_2026-06-06.json
```

### Sync History
```
~/x-content-system/data/bookmark_sync_history.json
```
Persistent dedup registry — all previously synced bookmark IDs.

## Category Keywords

| Category | Keywords |
|----------|----------|
| 自媒体/视频/内容 | 视频, 剪辑, 口播, 数字人, Seedance, Skill, 写真... |
| AI工具/开源 | AI, Agent, GitHub, 开源, Claude, Codex, MCP... |
| 创业/商业/赚钱 | 赚, 副业, 变现, Fiverr, 闲鱼, 月入... |
| 投资 | 股, 投资, NVIDIA, 交易, 供应链... |

## Adding More Accounts

Edit `ACCOUNTS` dict in `sync_bookmarks.py`:

```python
ACCOUNTS = {
    "your_account_1": {"uid": "...", "profile": "Default"},
    "your_account_2": {"uid": "...", "profile": "Default"},
    "new_account": {"uid": "...", "profile": "Profile 1"},
}
```
