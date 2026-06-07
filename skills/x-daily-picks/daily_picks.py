#!/usr/bin/env python3
"""
X Daily Picks — fetch latest tweets from AI video/image bloggers,
score and rank, generate top 10 daily picks, update gallery HTML.

Usage: python3 daily_picks.py [days_back]
Default: 1 day back
"""

import subprocess, hashlib, sqlite3, shutil, tempfile, os, json, sys
import urllib.request, urllib.parse, time, re
from datetime import datetime, timedelta
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

# ── Config ──────────────────────────────────────────────
DATA_DIR = "os.path.expanduser("~/x-content-system/data")"
PICKS_DIR = os.path.join(DATA_DIR, "daily_picks")
GALLERY_PATH = os.path.join(DATA_DIR, "picks.html")
VAULT_BASE = "os.path.expanduser("~/x-content-system/vault")"

BEARER = "AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA"

BLOGGERS = {
    'MrLarus': {'score': 4.6, 'lang': '中文', 'cat': '图片', 'tags': ['写真','古风','品牌海报','破框']},
    'liyue_ai': {'score': 4.6, 'lang': '中文', 'cat': '图片', 'tags': ['写真','3DCG','古风','品牌KV']},
    'aimikoda': {'score': 4.5, 'lang': '英语', 'cat': '视频', 'tags': ['分镜','FACS','动画','角色设计']},
    'op7418': {'score': 4.3, 'lang': '中文', 'cat': '工具', 'tags': ['PPT','视频','SVG','社交卡片']},
    'Just_sharon7': {'score': 4.0, 'lang': '英语', 'cat': '视频', 'tags': ['广告视频','UGC','Pixar']},
    'LufzzLiz': {'score': 3.9, 'lang': '中文', 'cat': '视频', 'tags': ['Prompt库','方法论','Seedance']},
    'AIWarper': {'score': 3.9, 'lang': '英语', 'cat': '视频', 'tags': ['Seedance','Flux','LoRA']},
    'AI_GIRL_DESIGN': {'score': 3.8, 'lang': '日语', 'cat': '图片', 'tags': ['写真','CapCut','写实']},
    '0xbisc': {'score': 3.4, 'lang': '英语', 'cat': '视频', 'tags': ['创意','水墨','Dreamina']},
    'GlitterPixely': {'score': 3.4, 'lang': '英语', 'cat': '视频', 'tags': ['中文分镜','可爱','Adobe-Firefly']},
    'chrisfirst': {'score': 3.3, 'lang': '英语', 'cat': '视频', 'tags': ['实验','Gemini-Omni','K2']},
    'sakaguchi_ymt': {'score': 2.4, 'lang': '日语', 'cat': '图片', 'tags': ['品牌KV','Midjourney']},
}

PROMPT_KEYWORDS = [
    'prompt', '提示词', '生图', '出图', '写真', 'AI图', '画面', '风格', '人像', '摄影',
    '构图', '光影', '氛围', '写实', 'Midjourney', 'MJ', 'DALL', 'Flux', 'SD', 'Stable',
    'ComfyUI', 'LoRA', 'Seedance', '即梦', 'Kling', '可灵', 'Sora', 'Runway', 'Pika',
    'GPT Image', 'gpt-image', '4o image', 'grok image', '视频生成', '分镜', '镜头',
    'skill', 'Skill', '导演', '参数', '生成AI', 'プロンプト', '画像生成', '映像',
    'テクスチャ', 'ライティング', '人物固定', '検証', 'クリエイティブ',
]


# ── Cookie & API ────────────────────────────────────────
def get_chrome_key():
    for service, account in [("Chrome Safe Storage", "Chrome"), ("Chrome Safe Storage", "Google Chrome"),
                              ("Google Chrome Safe Storage", "Chrome"), ("Google Chrome Safe Storage", "Google Chrome")]:
        try:
            pwd = subprocess.check_output(["security", "find-generic-password", "-w", "-s", service, "-a", account],
                                          stderr=subprocess.DEVNULL).decode().strip()
            if pwd:
                return hashlib.pbkdf2_hmac("sha1", pwd.encode(), b"saltysalt", 1003, dklen=16)
        except:
            continue
    raise RuntimeError("Cannot read Chrome Safe Storage key")


def get_cookies(profile="Profile 1"):
    key = get_chrome_key()
    db = os.path.expanduser(f"~/Library/Application Support/Google/Chrome/{profile}/Cookies")
    if not os.path.exists(db):
        db = os.path.expanduser(f"~/Library/Application Support/Google/Chrome/Default/Cookies")
    tmp = tempfile.mktemp(suffix=".db")
    shutil.copy2(db, tmp)
    conn = sqlite3.connect(tmp)
    ver = int(conn.execute("SELECT value FROM meta WHERE key='version'").fetchone()[0])
    rows = conn.execute("SELECT name, encrypted_value FROM cookies WHERE host_key LIKE '%x.com%'").fetchall()
    conn.close()
    os.unlink(tmp)
    cookies = {}
    for name, enc in rows:
        try:
            iv = b" " * 16
            cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
            d = cipher.decryptor()
            dec = d.update(enc[3:]) + d.finalize()
            dec = dec[:-dec[-1]]
            if ver >= 24 and len(dec) > 32: dec = dec[32:]
            cookies[name] = dec.decode("utf-8").strip("\x00")
        except:
            pass
    return cookies


def make_headers(cookies):
    ct0 = cookies.get("ct0", "")
    all_cookie = "; ".join(f"{k}={v}" for k, v in cookies.items() if v)
    return {
        "Authorization": f"Bearer {urllib.parse.unquote(BEARER)}",
        "X-Csrf-Token": ct0, "X-Twitter-Auth-Type": "OAuth2Session",
        "X-Twitter-Active-User": "yes", "Cookie": all_cookie,
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Referer": "https://x.com/",
    }


def get_user_id(handle, headers):
    variables = json.dumps({"screen_name": handle, "withSafetyModeUserFields": True})
    features = json.dumps({"hidden_profile_subscriptions_enabled": True, "responsive_web_graphql_exclude_directive_enabled": True,
                           "verified_phone_label_enabled": False, "responsive_web_graphql_skip_user_profile_image_extensions_enabled": False,
                           "responsive_web_graphql_timeline_navigation_enabled": True})
    path = f"/i/api/graphql/pLsOiyHJ1eFwPJlNmLp4Bg/UserByScreenName?variables={urllib.parse.quote(variables)}&features={urllib.parse.quote(features)}"
    req = urllib.request.Request(f"https://x.com{path}", headers=headers)
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read())
    user = data["data"]["user"]["result"]
    import base64
    return user.get("rest_id") or base64.b64decode(user["id"]).decode().split(":")[-1]


def fetch_tweets(user_id, headers, days_back=1):
    cutoff = datetime.utcnow() - timedelta(days=days_back)
    features = json.dumps({"rweb_video_screen_enabled": False, "profile_label_improvements_pcf_label_in_post_enabled": True,
        "responsive_web_graphql_timeline_navigation_enabled": True, "responsive_web_graphql_skip_user_profile_image_extensions_enabled": False,
        "creator_subscriptions_tweet_preview_api_enabled": True, "verified_phone_label_enabled": False,
        "communities_web_enable_tweet_community_results_fetch": True, "c9s_tweet_anatomy_moderator_badge_enabled": True,
        "articles_preview_enabled": True, "responsive_web_edit_tweet_api_enabled": True,
        "graphql_is_translatable_rweb_tweet_is_translatable_enabled": True, "view_counts_everywhere_api_enabled": True,
        "longform_notetweets_consumption_enabled": True, "responsive_web_twitter_article_tweet_consumption_enabled": True,
        "tweet_awards_web_tipping_enabled": False, "freedom_of_speech_not_reach_fetch_enabled": True,
        "standardized_nudges_misinfo": True, "longform_notetweets_rich_text_read_enabled": True,
        "longform_notetweets_inline_media_enabled": True, "responsive_web_enhance_cards_enabled": False})

    tweets = []
    cursor = None
    for page in range(5):
        variables = {"userId": user_id, "count": 40, "includePromotedContent": False,
                     "withQuickPromoteEligibilityTweetFields": True, "withVoice": True}
        if cursor: variables["cursor"] = cursor
        path = f"/i/api/graphql/V7H0Ap3_Hh2FyS75OCDO3Q/UserTweets?variables={urllib.parse.quote(json.dumps(variables))}&features={urllib.parse.quote(features)}"
        try:
            req = urllib.request.Request(f"https://x.com{path}", headers=headers)
            with urllib.request.urlopen(req) as resp:
                data = json.loads(resp.read())
        except:
            break

        tl = data.get("data", {}).get("user", {}).get("result", {}).get("timeline", {}).get("timeline", {})
        new_cursor = None
        too_old = False
        for inst in tl.get("instructions", []):
            for entry in inst.get("entries", []):
                content = entry.get("content", {})
                if entry.get("entryId", "").startswith("cursor-bottom"):
                    new_cursor = content.get("value")
                items = []
                r = content.get("itemContent", {}).get("tweet_results", {}).get("result", {})
                if r: items.append(r)
                for item in content.get("items", []):
                    r2 = item.get("item", {}).get("itemContent", {}).get("tweet_results", {}).get("result", {})
                    if r2: items.append(r2)
                for result in items:
                    tw = result.get("tweet", result)
                    legacy = tw.get("legacy", {})
                    date_str = legacy.get("created_at", "")
                    if date_str:
                        try:
                            dt = datetime.strptime(date_str, "%a %b %d %H:%M:%S %z %Y")
                            if dt.replace(tzinfo=None) < cutoff:
                                too_old = True
                                continue
                        except: pass
                    text = legacy.get("full_text", "")
                    note = tw.get("note_tweet", {}).get("note_tweet_results", {}).get("result", {}).get("text", "")
                    if note: text = note
                    if text and not text.startswith("RT @"):
                        media = legacy.get("extended_entities", {}).get("media", [])
                        tweets.append({
                            "id": legacy.get("id_str", ""),
                            "date": date_str, "text": text,
                            "likes": legacy.get("favorite_count", 0),
                            "media_types": [m.get("type", "") for m in media],
                        })
        if too_old or not new_cursor: break
        cursor = new_cursor
    return tweets


# ── Scoring ─────────────────────────────────────────────
def score_tweet(text, likes, blogger_score, has_media):
    score = 0
    kw_count = sum(1 for kw in PROMPT_KEYWORDS if kw.lower() in text.lower())
    if kw_count >= 2: score += 40
    elif kw_count >= 1: score += 20

    has_prompt = any(kw in text for kw in ['Prompt:', 'Prompt：', 'prompt:', '提示词：', '提示词:',
                                            'Prompt\n', 'SEEDANCE PROMPT', 'Full prompt'])
    if has_prompt: score += 30

    is_tutorial = any(kw in text for kw in ['Step', 'step', '步骤', '方法', '流程', 'workflow', 'Workflow',
                                             '1)', '2)', '3)', '1.', '2.', '1、', '2、'])
    if is_tutorial: score += 20

    if likes >= 1000: score += 30
    elif likes >= 500: score += 25
    elif likes >= 200: score += 20
    elif likes >= 100: score += 15
    elif likes >= 50: score += 10

    if has_media: score += 10
    score += blogger_score * 5

    return score


# ── Main ────────────────────────────────────────────────
def main():
    days_back = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    date_str = datetime.now().strftime("%Y-%m-%d")

    print(f"=== X Daily Picks — {date_str} ===")
    print(f"Fetching last {days_back} day(s) from {len(BLOGGERS)} bloggers\n")

    os.makedirs(PICKS_DIR, exist_ok=True)

    cookies = get_cookies()
    if not cookies.get("ct0"):
        cookies = get_cookies("Default")
    headers = make_headers(cookies)

    all_items = []
    for handle, meta in BLOGGERS.items():
        try:
            uid = get_user_id(handle, headers)
            tweets = fetch_tweets(uid, headers, days_back)
            for t in tweets:
                has_media = bool(t["media_types"])
                has_video = "video" in t["media_types"]
                has_photo = "photo" in t["media_types"]
                repl_score = score_tweet(t["text"], t["likes"], meta["score"], has_media)
                all_items.append({
                    "handle": handle, "text": t["text"][:500], "likes": t["likes"],
                    "date": t["date"], "has_video": has_video, "has_photo": has_photo,
                    "url": f"https://x.com/{handle}/status/{t['id']}",
                    "cat": meta["cat"], "lang": meta["lang"],
                    "blogger_score": meta["score"], "tags": meta["tags"],
                    "repl_score": repl_score,
                    "is_tutorial": any(kw in t["text"] for kw in ['Step', 'step', '步骤', '方法', '流程', 'workflow']),
                    "has_prompt": any(kw in t["text"] for kw in ['Prompt:', 'prompt:', '提示词:', '提示词：']),
                })
            print(f"  @{handle}: {len(tweets)} tweets")
            time.sleep(2)
        except Exception as e:
            print(f"  @{handle}: Error {e}")
            time.sleep(3)

    all_items.sort(key=lambda x: -x["repl_score"])
    top10 = all_items[:10]

    print(f"\nTotal: {len(all_items)} tweets, Top 10 selected")

    # Save daily picks
    daily_path = os.path.join(PICKS_DIR, f"picks_{date_str}.json")
    with open(daily_path, "w", encoding="utf-8") as f:
        json.dump({"date": date_str, "total": len(all_items), "top10": top10, "all": all_items}, f, ensure_ascii=False, indent=2)
    print(f"Saved: {daily_path}")

    # Update gallery data for HTML
    gallery_data_path = os.path.join(DATA_DIR, "gallery_picks_clean.json")
    with open(gallery_data_path, "w", encoding="utf-8") as f:
        json.dump(top10, f, ensure_ascii=False, indent=2)
    print(f"Updated: {gallery_data_path}")

    # Generate vault daily report
    report_dir = os.path.join(VAULT_BASE, "每日精选")
    os.makedirs(report_dir, exist_ok=True)
    lines = [
        "---", f"date: {date_str}", f"total_scanned: {len(all_items)}", "type: 每日精选",
        "tags: [每日精选, AI图文, 自动生成]", "---", "",
        f"# AI 视频图文每日精选 {date_str}", "",
        f"> 扫描 {len(BLOGGERS)} 个博主，{len(all_items)} 条推文，精选 Top 10", "",
        "| # | 博主 | 赞 | 类型 | 内容 | 链接 |",
        "|---|------|-----|------|------|------|",
    ]
    for i, t in enumerate(top10, 1):
        tp = "视频" if t["has_video"] else "图片" if t["has_photo"] else "文字"
        preview = t["text"][:60].replace("|", "/").replace("\n", " ")
        lines.append(f"| {i} | @{t['handle']} | {t['likes']} | {tp} | {preview} | [查看]({t['url']}) |")

    report_path = os.path.join(report_dir, f"精选-{date_str}.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"Report: {report_path}")

    # Print top 10
    print(f"\n{'='*50}")
    print(f"TOP 10 — {date_str}")
    print(f"{'='*50}")
    for i, t in enumerate(top10, 1):
        flags = []
        if t["has_prompt"]: flags.append("提示词")
        if t["is_tutorial"]: flags.append("教程")
        flag_str = " ".join(f"[{f}]" for f in flags)
        print(f"#{i} | S:{t['repl_score']} L:{t['likes']} @{t['handle']} {flag_str}")
        print(f"   {t['text'][:120]}")
        print()


if __name__ == "__main__":
    main()
