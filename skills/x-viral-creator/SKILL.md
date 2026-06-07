---
name: x-viral-creator
description: End-to-end workflow for creating viral AI video/image posts on X. From finding trending content → replicating techniques → testing → crafting hooks → publishing.
---

# X Viral Creator

## When to Use This Skill

Use `/x-viral-creator` when you want to:
- Find trending AI video/image content worth replicating
- Replicate a specific technique from a blogger's post
- Create a complete X post with hook, prompts, and media
- Generate a thread-format post optimized for engagement

## Complete Workflow (6 Steps)

### Step 1: Find — 发现热门内容

Open the local gallery to browse trending content:

```bash
# Start local server (if not running)
cd ~/x-content-system/data && python3 -m http.server 8089 &

# Open gallery
open http://localhost:8089/gallery.html
```

Gallery filters to use:
- **"教程+提示词"** — highest learning value
- **Sort by likes** — proven engagement
- **Filter by video/photo** — match your target format

Alternatively, fetch fresh tweets from a specific blogger:

```bash
python3 ~/.claude/skills/x-prompt-extractor/fetch_prompts.py <handle> 30 ~/x-content-system/data
```

**Output of this step:** A specific tweet/technique you want to replicate. Save the tweet URL.

---

### Step 2: Extract — 提取提示词和工作流

For the selected tweet, extract:

1. **Complete prompts** — copy the full prompt text from the tweet/thread
2. **Workflow steps** — identify the tool chain (e.g., GPT Image 2 → Seedance 2.0)
3. **Reference images** — character sheets, storyboards, style references
4. **Key parameters** — model version, aspect ratio, duration, style settings

If the tweet thread has replies with prompts, search the saved JSON data:

```python
# Search tweet data for related content
import json
d = json.load(open(f'~/x-content-system/data/{handle}_tweets.json'))
for t in d['all_tweets']:
    if 'keyword' in t.get('text', ''):
        print(t['text'])
```

**Output of this step:** Complete prompt(s) and step-by-step workflow.

---

### Step 3: Create — 生成内容

Execute the workflow. The most common patterns:

#### Pattern A: Storyboard → Video (aimikoda style)

```
1. GPT Image 2: Generate storyboard (12-panel, 16:9, 3x4 grid)
   - Use the storyboard prompt template from the extracted tweet
   - Include: PROJECT, SEQUENCE, DURATION, PANELS, TONE, PANEL FLOW

2. Seedance 2.0 (jimeng.ai): Generate video
   - Upload storyboard as reference image
   - Use the video prompt with beat-by-beat instructions
   - Settings: 15s, 16:9, Seedance 2.0 model
```

#### Pattern B: Character → Variations (liyue_ai style)

```
1. Define character anchor prompt (fixed identity description)
2. GPT Image 2: Generate base image with style parameters
3. Iterate variations: change scene/outfit/lighting while keeping character
```

#### Pattern C: Brand KV / Product Shot (MrLarus style)

```
1. GPT Image 2: Generate using brand template prompt
   - Include: brand name, product, color system, layout
2. Optionally: Seedance 2.0 for animated version
```

#### Pattern D: Creative Concept Video (0xbisc / AIWarper style)

```
1. GPT Image 2: Generate PREVIS board with artistic concept
2. Seedance 2.0: Reference PREVIS board for video generation
3. Optional: Flux LoRA for unique style transfer
```

**Tips:**
- Always save the storyboard/reference images — you'll need them for the post
- Generate 2-3 versions, pick the best
- If jimeng.ai result is not satisfactory, tweak the prompt and regenerate

**Output of this step:** Final video/image + storyboard/reference images.

---

### Step 4: Hook — 用 dbs-hook 生成钩子

Run `/dbs-hook` with your content description to generate 10 hook options.

Hook priority for AI video/image posts:

| Hook Type | Priority | Example |
|-----------|----------|---------|
| Visual contrast | ⭐⭐⭐⭐⭐ | "一张黑白草稿能变成什么？" |
| Pain point + suspense | ⭐⭐⭐⭐ | "90% 的 AI 视频一眼看出是 AI 做的。因为他们跳过了这一步。" |
| Counter-intuition | ⭐⭐⭐⭐ | "这条视频的每个镜头，在生成之前就定死了。" |
| Result + method | ⭐⭐⭐ | "我的第一条 AI 短片，2 小时完成。" |
| Tool stacking | ⭐ | "GPT Image 2 + Seedance 2.0 Prompt Share" ← AVOID, everyone does this |

**Rules:**
- Never start with tool names — that's what everyone does
- Lead with the visual result or the surprising method
- Keep it under 3 lines
- End with "↓" or "thread below" to signal there's more

**Output of this step:** Main tweet text with hook.

---

### Step 5: Structure — 组织推文线程

Thread format (3 posts):

**Post 1 — Main Tweet (hook + media)**
```
[Hook — 1-3 lines from Step 4]

[Brief method description — 2-3 lines]

[Personal touch — "my first...", "took X hours"]
完整提示词 ↓
```
Attach: video + storyboard image

**Post 2 — Reply 1 (Step 1 prompt)**
```
Step 1: [Tool name]

[Complete prompt, copy-paste ready]
```
Attach: storyboard/reference image

**Post 3 — Reply 2 (Step 2 prompt + tags)**
```
Step 2: [Tool name]

[Complete prompt or key parameters]

[One-line insight about the method]

#Seedance2 #GPTImage2 #AIVideo [relevant tags]
```

**Content quality check before posting (run /dbs-content):**
- No AI smell in the text
- Hook creates cognitive conflict
- Prompts are complete and copy-paste ready
- Thread flows logically: hook → method → reproduce

---

### Step 6: Publish — 发布

```bash
# Copy main tweet to clipboard
pbcopy < /path/to/1_main_tweet.txt

# After posting main tweet, copy reply 1
pbcopy < /path/to/2_reply1.txt

# After posting reply 1, copy reply 2
pbcopy < /path/to/3_reply2.txt
```

**Publishing checklist:**
- [ ] Correct account logged in (your_account_2)
- [ ] Video uploaded (check it plays correctly)
- [ ] Storyboard image attached to main tweet AND reply 1
- [ ] Reply 1 is under main tweet
- [ ] Reply 2 is under reply 1 (not main tweet)
- [ ] Hashtags only on the last reply
- [ ] No typos in prompts (people will copy them)

---

## Quick Commands

For experienced users who know the workflow:

```
/x-viral-creator find          — Open gallery, browse trending
/x-viral-creator extract <url> — Extract prompts from a tweet
/x-viral-creator create        — Start content creation workflow
/x-viral-creator hook          — Generate 10 hooks (calls /dbs-hook)
/x-viral-creator review        — Quality check (calls /dbs-content)
/x-viral-creator publish       — Prepare files and copy to clipboard
```

## File Organization

Each post gets a folder:

```
~/x-content-system/data/{project_name}_post/
├── 1_主推文.txt
├── 2_回复1.txt
├── 3_回复2.txt
├── storyboard.png (or reference images)
└── video.mp4
```

## Dependencies

| Tool | Purpose | Required |
|------|---------|----------|
| Gallery (gallery.html) | Browse trending content | Yes |
| x-prompt-extractor | Fetch blogger tweets | For fresh data |
| GPT Image 2 (ChatGPT) | Generate storyboards/images | Yes |
| Seedance 2.0 (jimeng.ai) | Generate videos | For video posts |
| /dbs-hook | Generate hooks | Recommended |
| /dbs-content | Quality check | Recommended |
| /dbs-xhs-title | Xiaohongshu cross-post titles | Optional |

## Blogger Reference Quick Links

When replicating a specific style, reference these analyzed bloggers:

| Style | Blogger | Score | Doc |
|-------|---------|-------|-----|
| Storyboard → Video | @aimikoda | 4.5 | AI图文博主/aimikoda/ |
| Prompt Templates | @MrLarus | 4.6 | AI图文博主/MrLarus/ |
| Skill Framework | @liyue_ai | 4.6 | AI图文博主/liyue_ai/ |
| Commercial Ads | @Just_sharon7 | 4.0 | AI图文博主/Just_sharon7/ |
| Technical Pipeline | @AIWarper | 3.9 | AI图文博主/AIWarper/ |
| Video Prompts Library | @LufzzLiz | 3.9 | AI图文博主/LufzzLiz/ |
| Creative Concepts | @0xbisc | 3.4 | AI图文博主/0xbisc/ |
| Chinese Storyboard | @GlitterPixely | 3.4 | AI图文博主/GlitterPixely/ |

All blogger analysis docs are in:
`~/x-content-system/data/超级IP智能体/Ob文档/超级个人IP/参考资料/AI图文博主/`

## Optimization Log

### v1.0 — Initial Release
- Complete 6-step workflow: Find → Extract → Create → Hook → Structure → Publish
- Integrated with dbs-hook and dbs-content skills
- Gallery-based content discovery
- Thread-format post structure
- Clipboard-based publishing flow
- Tested with Forest Rebirth post on @your_account_2 account
