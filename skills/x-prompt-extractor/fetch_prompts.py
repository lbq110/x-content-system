#!/usr/bin/env python3
"""
X Prompt Extractor — fetch an X blogger's recent prompt-related tweets.
Usage: python3 fetch_prompts.py <handle> [days] [output_dir]
"""

import subprocess, hashlib, sqlite3, shutil, tempfile, os, json, sys
import urllib.request, urllib.parse, time, re, base64
from datetime import datetime, timedelta
from collections import Counter
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


# ── Config ──────────────────────────────────────────────

BEARER = "AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA"

PROMPT_KEYWORDS = [
    # English
    'prompt', 'negative', 'cfg', 'sampler', 'steps', 'image-gen',
    # Chinese
    '提示词', '咒语', '生图', '出图', '写真', 'AI图', '画面',
    '风格', '人像', '摄影', '构图', '光影', '氛围', '色调', '写实', '超写实',
    '视频生成', '视频提示', '分镜', '镜头', '运镜',
    '参数', '反推', '优化', '失败', '诊断', '安全改写',
    '气质', '清冷', '明艳', '御姐', '知性', '甜酷',
    # Japanese
    '生成AI', 'プロンプト', '画像生成', '映像', 'テクスチャ', 'ライティング',
    '人物固定', '着せ替え', '検証', 'クリエイティブ', 'ブランド広告',
    'AI感', 'AI人物', 'モデル', 'スキン', '品質', '制作',
    '出力', 'パラメータ', 'シード', 'ネガティブ',
    # Tools & Models
    'Midjourney', 'MJ', 'DALL', 'Flux', 'SD', 'Stable', 'ComfyUI', 'LoRA',
    'Seedance', '即梦', 'Kling', '可灵', 'Sora', 'Runway', 'Pika',
    'GPT Image', 'gpt-image', '4o image', 'grok image',
    'skill', 'Skill', '技能', '導演', '导演',
]


# ── Cookie Extraction ───────────────────────────────────

def get_chrome_key():
    candidates = [
        ("Chrome Safe Storage", "Chrome"),
        ("Chrome Safe Storage", "Google Chrome"),
        ("Google Chrome Safe Storage", "Chrome"),
        ("Google Chrome Safe Storage", "Google Chrome"),
    ]
    for service, account in candidates:
        try:
            pwd = subprocess.check_output(
                ["security", "find-generic-password", "-w", "-s", service, "-a", account],
                stderr=subprocess.DEVNULL,
            ).decode().strip()
            if pwd:
                return hashlib.pbkdf2_hmac("sha1", pwd.encode(), b"saltysalt", 1003, dklen=16)
        except subprocess.CalledProcessError:
            continue
    raise RuntimeError("Cannot read Chrome Safe Storage key from Keychain")


def decrypt_cookie(encrypted_value, key, db_version=0):
    if len(encrypted_value) < 4 or encrypted_value[:3] != b"v10":
        return encrypted_value.decode("utf-8", errors="ignore")
    iv = b" " * 16
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    decryptor = cipher.decryptor()
    decrypted = decryptor.update(encrypted_value[3:]) + decryptor.finalize()
    padding_len = decrypted[-1]
    decrypted = decrypted[:-padding_len]
    if db_version >= 24 and len(decrypted) > 32:
        decrypted = decrypted[32:]
    return decrypted.decode("utf-8").strip("\x00")


def find_x_cookies():
    """Find X cookies across all Chrome profiles, return (cookies_dict, profile_name)."""
    key = get_chrome_key()
    chrome_dir = os.path.expanduser("~/Library/Application Support/Google/Chrome")
    profiles = ["Default"] + [f"Profile {i}" for i in range(1, 6)]

    for profile in profiles:
        db_path = os.path.join(chrome_dir, profile, "Cookies")
        if not os.path.exists(db_path):
            continue
        tmp = tempfile.mktemp(suffix=".db")
        shutil.copy2(db_path, tmp)
        try:
            conn = sqlite3.connect(tmp)
            ver_row = conn.execute("SELECT value FROM meta WHERE key='version'").fetchone()
            ver = int(ver_row[0]) if ver_row else 0
            rows = conn.execute(
                "SELECT name, encrypted_value FROM cookies WHERE host_key LIKE '%x.com%'"
            ).fetchall()
            conn.close()
        finally:
            os.unlink(tmp)

        cookies = {}
        for name, enc in rows:
            try:
                cookies[name] = decrypt_cookie(enc, key, ver)
            except Exception:
                pass

        if cookies.get("ct0") and cookies.get("auth_token"):
            return cookies, profile

    raise RuntimeError("No X.com login found in any Chrome profile")


# ── X API ───────────────────────────────────────────────

def make_headers(ct0, all_cookie):
    return {
        "Authorization": f"Bearer {urllib.parse.unquote(BEARER)}",
        "X-Csrf-Token": ct0,
        "X-Twitter-Auth-Type": "OAuth2Session",
        "X-Twitter-Active-User": "yes",
        "Cookie": all_cookie,
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36",
        "Referer": "https://x.com/",
    }


def x_api_get(path, headers):
    req = urllib.request.Request(f"https://x.com{path}", headers=headers)
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def get_user_profile(handle, headers):
    variables = json.dumps({"screen_name": handle, "withSafetyModeUserFields": True})
    features = json.dumps({
        "hidden_profile_subscriptions_enabled": True,
        "responsive_web_graphql_exclude_directive_enabled": True,
        "verified_phone_label_enabled": False,
        "responsive_web_graphql_skip_user_profile_image_extensions_enabled": False,
        "responsive_web_graphql_timeline_navigation_enabled": True,
    })
    path = f"/i/api/graphql/pLsOiyHJ1eFwPJlNmLp4Bg/UserByScreenName?variables={urllib.parse.quote(variables)}&features={urllib.parse.quote(features)}"
    data = x_api_get(path, headers)
    user = data["data"]["user"]["result"]
    core = user.get("core", {})
    legacy = user.get("legacy", {})
    uid = user.get("rest_id") or base64.b64decode(user["id"]).decode().split(":")[-1]
    return {
        "user_id": uid,
        "screen_name": core.get("screen_name") or legacy.get("screen_name", "?"),
        "name": core.get("name") or legacy.get("name", "?"),
        "bio": legacy.get("description", ""),
        "followers": legacy.get("followers_count", 0),
        "tweets_count": legacy.get("statuses_count", 0),
    }


def fetch_tweets(user_id, headers, days=30, max_pages=30):
    cutoff = datetime.utcnow() - timedelta(days=days)
    features = json.dumps({
        "rweb_video_screen_enabled": False,
        "profile_label_improvements_pcf_label_in_post_enabled": True,
        "responsive_web_graphql_timeline_navigation_enabled": True,
        "responsive_web_graphql_skip_user_profile_image_extensions_enabled": False,
        "creator_subscriptions_tweet_preview_api_enabled": True,
        "verified_phone_label_enabled": False,
        "communities_web_enable_tweet_community_results_fetch": True,
        "c9s_tweet_anatomy_moderator_badge_enabled": True,
        "articles_preview_enabled": True,
        "responsive_web_edit_tweet_api_enabled": True,
        "graphql_is_translatable_rweb_tweet_is_translatable_enabled": True,
        "view_counts_everywhere_api_enabled": True,
        "longform_notetweets_consumption_enabled": True,
        "responsive_web_twitter_article_tweet_consumption_enabled": True,
        "tweet_awards_web_tipping_enabled": False,
        "freedom_of_speech_not_reach_fetch_enabled": True,
        "standardized_nudges_misinfo": True,
        "longform_notetweets_rich_text_read_enabled": True,
        "longform_notetweets_inline_media_enabled": True,
        "responsive_web_enhance_cards_enabled": False,
    })

    all_tweets = []
    cursor = None

    for page in range(max_pages):
        variables = {"userId": user_id, "count": 40, "includePromotedContent": False,
                     "withQuickPromoteEligibilityTweetFields": True, "withVoice": True}
        if cursor:
            variables["cursor"] = cursor

        path = f"/i/api/graphql/V7H0Ap3_Hh2FyS75OCDO3Q/UserTweets?variables={urllib.parse.quote(json.dumps(variables))}&features={urllib.parse.quote(features)}"
        try:
            data = x_api_get(path, headers)
        except Exception as e:
            print(f"  Page {page}: Error {e}")
            break

        tl = data.get("data", {}).get("user", {}).get("result", {}).get("timeline", {}).get("timeline", {})
        instructions = tl.get("instructions", [])
        new_cursor = None
        page_tweets = 0
        too_old = False

        for inst in instructions:
            for entry in inst.get("entries", []):
                content = entry.get("content", {})
                if content.get("cursorType") == "Bottom" or entry.get("entryId", "").startswith("cursor-bottom"):
                    new_cursor = content.get("value")

                # Collect tweet results from both flat entries and module items
                tweet_results_list = []
                direct = content.get("itemContent", {}).get("tweet_results", {}).get("result", {})
                if direct:
                    tweet_results_list.append(direct)
                for item in content.get("items", []):
                    nested = item.get("item", {}).get("itemContent", {}).get("tweet_results", {}).get("result", {})
                    if nested:
                        tweet_results_list.append(nested)

                for result in tweet_results_list:
                    if not result:
                        continue
                if result.get("__typename") == "TweetWithVisibilityResults":
                    result = result.get("tweet", result)

                legacy = result.get("legacy", {})
                date_str = legacy.get("created_at", "")
                if date_str:
                    try:
                        dt = datetime.strptime(date_str, "%a %b %d %H:%M:%S %z %Y")
                        if dt.replace(tzinfo=None) < cutoff:
                            too_old = True
                            continue
                    except:
                        pass

                text = legacy.get("full_text", "")
                note = result.get("note_tweet", {}).get("note_tweet_results", {}).get("result", {}).get("text", "")
                is_rt = text.startswith("RT @")
                media = legacy.get("extended_entities", {}).get("media", [])
                expanded_urls = [u.get("expanded_url", "") for u in legacy.get("entities", {}).get("urls", [])]

                if text:
                    all_tweets.append({
                        "id": legacy.get("id_str"),
                        "date": date_str,
                        "text": note if note else text,
                        "is_rt": is_rt,
                        "retweets": legacy.get("retweet_count", 0),
                        "likes": legacy.get("favorite_count", 0),
                        "views": result.get("views", {}).get("count", "N/A"),
                        "media_types": [m.get("type", "") for m in media],
                        "expanded_urls": expanded_urls,
                    })
                    page_tweets += 1

        print(f"  Page {page}: {page_tweets} tweets (total: {len(all_tweets)})")
        if too_old or not new_cursor or page_tweets == 0:
            break
        cursor = new_cursor
        time.sleep(2)

    return all_tweets


# ── Filtering & Scoring ─────────────────────────────────

def score_tweet(text):
    return sum(1 for kw in PROMPT_KEYWORDS if kw.lower() in text.lower())


def filter_prompt_tweets(tweets):
    filtered = []
    for t in tweets:
        if t["is_rt"]:
            continue
        s = score_tweet(t["text"])
        if s >= 2 or (s >= 1 and t["likes"] >= 5):
            filtered.append({**t, "score": s})
    filtered.sort(key=lambda x: (-x["score"], -x["likes"]))
    return filtered


# ── Main ────────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 fetch_prompts.py <handle> [days] [output_dir]")
        sys.exit(1)

    handle = sys.argv[1]
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    output_dir = sys.argv[3] if len(sys.argv) > 3 else "."

    print(f"Extracting Chrome cookies...")
    cookies, profile = find_x_cookies()
    ct0 = cookies["ct0"]
    all_cookie = "; ".join(f"{k}={v}" for k, v in cookies.items() if v)
    headers = make_headers(ct0, all_cookie)
    print(f"  Using Chrome profile: {profile}\n")

    print(f"Fetching @{handle} profile...")
    profile_info = get_user_profile(handle, headers)
    print(f"  @{profile_info['screen_name']} — {profile_info['name']}")
    print(f"  Followers: {profile_info['followers']:,} | Tweets: {profile_info['tweets_count']:,}\n")

    print(f"Fetching tweets (last {days} days)...")
    tweets = fetch_tweets(profile_info["user_id"], headers, days)
    orig = [t for t in tweets if not t["is_rt"]]
    print(f"\n  Total: {len(tweets)} tweets ({len(orig)} original)\n")

    print(f"Filtering prompt-related tweets...")
    prompt_tweets = filter_prompt_tweets(tweets)
    print(f"  Found: {len(prompt_tweets)} prompt-related tweets\n")

    # Save raw data
    raw_path = os.path.join(output_dir, f"{handle}_tweets.json")
    with open(raw_path, "w", encoding="utf-8") as f:
        json.dump({
            "profile": profile_info,
            "all_tweets": tweets,
            "prompt_tweets": prompt_tweets,
        }, f, ensure_ascii=False, indent=2)
    print(f"Raw data saved to: {raw_path}")

    # Print summary for Claude to process
    print(f"\n{'='*60}")
    print(f"PROMPT TWEETS SUMMARY ({len(prompt_tweets)} tweets)")
    print(f"{'='*60}\n")

    for i, t in enumerate(prompt_tweets[:50], 1):
        media = ",".join(t["media_types"]) if t["media_types"] else "none"
        print(f"[{i}] Score:{t['score']} Like:{t['likes']} Media:{media}")
        print(f"    {t['text'][:400]}")
        if t["expanded_urls"]:
            for u in t["expanded_urls"]:
                print(f"    LINK: {u}")
        print()


if __name__ == "__main__":
    main()
