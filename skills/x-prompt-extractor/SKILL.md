---
name: x-prompt-extractor
description: Extract AI image/video prompt methodologies from X/Twitter bloggers. Fetches recent tweets, filters prompt-related content, opens article links, and generates structured Obsidian-compatible reports.
---

# X Prompt Extractor

## When to Use This Skill

Use this skill when you need to:
- **Extract prompt templates** from an X/Twitter AI art blogger
- **Analyze prompt writing patterns** and techniques from a specific creator
- **Build a prompt methodology document** for reference or learning
- **Compare prompt styles** across different creators

## What This Skill Does

1. Fetches recent tweets (30 days) from a specified X blogger
2. Filters for prompt/image/video generation related content
3. Resolves and reads linked articles (GitHub repos, external links)
4. Extracts and categorizes prompt templates, techniques, and parameters
5. Generates a structured Obsidian markdown report

## Usage

```
/x-prompt-extractor <twitter_handle> [vault_path]
```

Examples:
```
/x-prompt-extractor liyue_ai
/x-prompt-extractor sakaguchi_ymt /path/to/vault/参考资料/
```

## Parameters

| Parameter | Required | Description |
|-----------|----------|-------------|
| `twitter_handle` | Yes | X/Twitter username without @ |
| `vault_path` | No | Obsidian vault path to save output (default: current directory) |

## How It Works

### Step 1: Cookie Extraction

The skill reads Chrome cookies from the user's browser to authenticate with the X API. It supports multiple Chrome profiles and automatically finds the one logged into X.

**Requirements:**
- Google Chrome installed with an active X.com login
- macOS (uses Keychain for cookie decryption)

Cookie decryption handles Chrome 130+ format (SHA256 host_key prefix in encrypted values).

### Step 2: Tweet Fetching

Uses X's GraphQL API to paginate through the user's timeline:
- Endpoint: `UserByScreenName` for profile info
- Endpoint: `UserTweets` for timeline with pagination
- Extracts full text including `note_tweet` (long posts)
- Captures media types, expanded URLs, engagement metrics
- Respects rate limits with 2-second delays between pages

### Step 3: Prompt Filtering

Scores each tweet against a keyword bank covering:

**Image Generation:**
prompt, 提示词, 生图, 出图, 写真, AI图, 画面, 风格, 人像, 摄影, 构图, 光影, 氛围, 色调, 写实, 超写实

**Tools & Models:**
Midjourney, MJ, DALL-E, Flux, SD, Stable Diffusion, ComfyUI, LoRA, GPT Image, grok image

**Video Generation:**
Seedance, 即梦, Kling, 可灵, Sora, Runway, Pika, 视频生成, 分镜, 镜头, 运镜

**Skill/Framework:**
skill, Skill, 导演, 参数, 反推, 优化, 失败, 诊断

Tweets scoring >= 2 keywords or >= 1 keyword + 20 likes are included.

### Step 4: Link Resolution

For tweets containing t.co links:
1. Resolve short URLs to final destinations
2. Categorize: GitHub repo / article / image / video
3. Fetch GitHub READMEs via raw.githubusercontent.com
4. Fetch article content via WebFetch

### Step 5: Analysis & Report Generation

The report is structured into these sections:

```markdown
# @{handle} AI 生图/视频提示词方法论

## 一、博主概况
## 二、核心工具/项目
## 三、提示词结构框架
## 四、关键技巧与经验
## 五、风格分类与参数模板
## 六、完整提示词案例库（按 Like 排序）
```

### Key Analysis Dimensions

| Dimension | What to Extract |
|-----------|----------------|
| **提示词结构** | 骨架模板、必填参数、可选参数 |
| **风格分类** | 支持的风格类型、对应参数组合 |
| **绕过审查技巧** | 安全边界、替代表达、分步生成 |
| **失败诊断** | 常见失败原因、修复方法 |
| **参数优化** | 迭代改进的记录、AB 测试 |
| **工具链** | 使用的平台、模型、辅助工具 |

## Blogger Evaluation System

Every analyzed blogger MUST include a standardized evaluation scorecard. This enables cross-blogger comparison and helps users quickly decide who to study.

### Eight Dimensions (each scored 1-5)

#### 1. 提示词透明度 (Prompt Transparency)
How openly does the blogger share actual prompts?

| Score | Criteria |
|-------|----------|
| 5 | Shares complete copy-paste-ready prompts with every post |
| 4 | Shares full prompts for most posts, some with parameter details |
| 3 | Shares partial prompts or summarized parameters |
| 2 | Occasionally mentions keywords/directions but not full prompts |
| 1 | Only shows results, never shares prompts |

**Data signal:** Count tweets containing code blocks or "提示词/prompt:" prefixes vs total prompt-related tweets.

#### 2. 技法深度 (Technique Depth)
Does the blogger explain WHY, not just WHAT?

| Score | Criteria |
|-------|----------|
| 5 | Documents failures, AB tests, iteration process, and reasoning behind choices |
| 4 | Explains techniques with before/after comparisons |
| 3 | Shares tips and observations beyond basic prompts |
| 2 | Occasional technique mentions but mostly show-and-tell |
| 1 | Pure gallery — no explanation of methods |

**Data signal:** Presence of words like "技巧/经验/失败/调整/对比/测试/检証/比較" in tweets.

#### 3. 风格多样性 (Style Diversity)
How many distinct visual styles does the blogger cover?

| Score | Criteria |
|-------|----------|
| 5 | 10+ distinct styles (photo, 3D CG, illustration, brand KV, poster, video...) |
| 4 | 6-9 styles with clear differentiation |
| 3 | 3-5 styles |
| 2 | 2 styles or variations within one style |
| 1 | Single style repeated |

**Data signal:** Count unique style keywords in prompt tweets.

#### 4. 商业实用性 (Commercial Viability)
Can the techniques be directly used for making money?

| Score | Criteria |
|-------|----------|
| 5 | Shows actual revenue/clients, templates for commercial use (brand KV, e-commerce, ads) |
| 4 | Creates professional-grade commercial outputs (brand ads, product shots) |
| 3 | Some commercially applicable content mixed with personal experiments |
| 2 | Mostly artistic/personal, occasional commercial potential |
| 1 | Pure art/hobby, no commercial application |

**Data signal:** Presence of brand names, "品牌/广告/电商/ブランド/広告" keywords.

#### 5. 工具掌握度 (Tool Mastery)
How deep is their understanding of specific tools?

| Score | Criteria |
|-------|----------|
| 5 | Built tools/skills/frameworks, pushes tool boundaries, documents undocumented features |
| 4 | Advanced usage — workarounds, edge cases, parameter optimization |
| 3 | Competent multi-tool user with clear preferences |
| 2 | Basic usage of 1-2 tools |
| 1 | Casual user, no tool-specific insights |

**Data signal:** Mentions of specific parameters, version numbers, workarounds, GitHub repos.

#### 6. 内容密度 (Content Density)
How much valuable content per unit time?

| Score | Criteria |
|-------|----------|
| 5 | 5+ prompt-related posts per day |
| 4 | 2-4 prompt posts per day |
| 3 | 1 prompt post per day |
| 2 | A few per week |
| 1 | Less than 1 per week |

**Data signal:** `prompt_tweet_count / days` from fetched data.

#### 7. 影响力 (Influence)
Reach and engagement level.

| Score | Criteria |
|-------|----------|
| 5 | 50k+ followers, avg likes 500+ |
| 4 | 10k-50k followers, avg likes 100-500 |
| 3 | 3k-10k followers, avg likes 30-100 |
| 2 | 1k-3k followers, avg likes 10-30 |
| 1 | <1k followers, avg likes <10 |

**Data signal:** Directly from profile data and tweet engagement metrics.

#### 8. 可复制性 (Reproducibility)
Can a beginner follow this blogger and get similar results?

| Score | Criteria |
|-------|----------|
| 5 | Step-by-step tutorials, beginner-friendly, skill/template provided |
| 4 | Clear enough prompts to reproduce with some experience |
| 3 | Reproducible with effort — need to understand the style system |
| 2 | Requires significant domain knowledge to reproduce |
| 1 | Artistic intuition-dependent, not reproducible from posts alone |

**Data signal:** Presence of structured templates, parameter tables, installation instructions.

### Scorecard Format

Every blogger analysis document MUST end with this scorecard:

```markdown
## 评分卡

| 维度 | 分数 | 说明 |
|------|------|------|
| 提示词透明度 | X/5 | ... |
| 技法深度 | X/5 | ... |
| 风格多样性 | X/5 | ... |
| 商业实用性 | X/5 | ... |
| 工具掌握度 | X/5 | ... |
| 内容密度 | X/5 | ... |
| 影响力 | X/5 | ... |
| 可复制性 | X/5 | ... |
| **综合评分** | **X/5** | 八维平均 |
```

### Auto-Scoring Logic

The Python script outputs data signals. Claude uses them + content analysis to score:

**Fully automatable (from data):**
- 内容密度: `prompt_tweets / days`
- 影响力: `followers` + `avg_likes`

**Semi-automatable (data + content):**
- 提示词透明度: count of full prompt shares
- 风格多样性: unique style keyword count
- 商业实用性: commercial keyword presence

**Requires Claude judgment:**
- 技法深度: quality of explanations
- 工具掌握度: depth of tool-specific insights
- 可复制性: overall beginner-friendliness

### Tags

In addition to scores, each blogger gets tags from this taxonomy:

**Content Type:** `#写真` `#3DCG` `#插画` `#品牌KV` `#海报` `#视频` `#数字人` `#换脸` `#电商`
**Tool:** `#GPT-Image-2` `#Midjourney` `#Seedance` `#Flux` `#ComfyUI` `#Gemini` `#Codex`
**Style:** `#写实` `#二次元` `#古风` `#赛博朋克` `#极简` `#奢华` `#可爱` `#暗黑`
**Audience:** `#入门友好` `#进阶` `#专业级` `#商业向`
**Language:** `#中文` `#日语` `#英语`

## Technical Implementation Notes

### Chrome Cookie Decryption (macOS)

```python
# Key derivation
password = security find-generic-password -w -s "Chrome Safe Storage" -a "Chrome"
key = PBKDF2(password, "saltysalt", 1003, 16, SHA1)

# Decryption (v10 format)
iv = b" " * 16  # 16 spaces
plaintext = AES-128-CBC(key, iv, encrypted_value[3:])

# Chrome 130+ (db version >= 24): strip 32-byte SHA256 prefix
if db_version >= 24:
    plaintext = plaintext[32:]
```

### X API Endpoints

| Endpoint | QueryID | Notes |
|----------|---------|-------|
| UserByScreenName | pLsOiyHJ1eFwPJlNmLp4Bg | Profile info |
| UserTweets | V7H0Ap3_Hh2FyS75OCDO3Q | Timeline with cursor pagination |
| Bookmarks | Fy0QMy4q_aZCpkO0PnyLYw | Authenticated user's bookmarks |

QueryIDs may rotate — if 404, check current IDs from X's client JS bundle.

### Required Headers

```
Authorization: Bearer {X_BEARER_TOKEN}
X-Csrf-Token: {ct0 cookie value}
X-Twitter-Auth-Type: OAuth2Session
User-Agent: Mozilla/5.0 (Macintosh; ...)
Referer: https://x.com/
```

### Multi-Profile Cookie Detection

The skill checks all Chrome profiles (Default, Profile 1-4) and selects the one with a valid `twid` cookie matching the target account, or falls back to whichever has an active X session.

## Optimization Log

### v1.2 — Evaluation System
- Added 8-dimension scoring framework (1-5 per dimension)
- Added tag taxonomy: content type / tool / style / audience / language
- Scorecard mandatory in every blogger analysis document
- Updated main list to show scores inline

### v1.1 — Japanese Keyword Support
- Added Japanese keywords: 生成AI, プロンプト, 画像生成, 映像, テクスチャ, ライティング, 人物固定, 着せ替え, 検証, クリエイティブ, ブランド広告, AI感, AI人物, モデル, スキン, 品質, 制作, 出力
- Lowered like threshold from 20 to 5 for low-volume bloggers
- Tested on @sakaguchi_ymt (Japanese AI brand creative) — 0→11 tweets matched

### v1.0 — Initial Release
- Tested on @liyue_ai — 106/248 tweets matched (Chinese GPT Image 2 prompts)

## Output Format

The skill outputs:
1. A JSON file with raw tweet data: `{handle}_tweets.json`
2. A structured Obsidian markdown file: `{handle} - AI生图提示词方法论.md`

The markdown file uses Obsidian-compatible features:
- YAML frontmatter with metadata
- `[[双链]]` references to related documents
- Tables for parameter comparisons
- Code blocks for prompt templates
