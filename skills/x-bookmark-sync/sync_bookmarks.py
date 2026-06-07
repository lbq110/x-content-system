#!/usr/bin/env python3
"""
X Bookmark Sync — fetch new bookmarks from multiple X accounts,
deduplicate, categorize, update Obsidian vault, generate daily report.

Usage: python3 sync_bookmarks.py [days_back]
Default: 1 day back
"""

import subprocess, hashlib, sqlite3, shutil, tempfile, os, json, sys
import urllib.request, urllib.parse, time, re
from datetime import datetime, timedelta
from collections import Counter
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

# ── Config ──────────────────────────────────────────────
VAULT_BASE = "os.path.expanduser("~/x-content-system/vault")"
DATA_DIR = "os.path.expanduser("~/x-content-system/data")"
BEARER = "AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA"

ACCOUNTS = {
    "your_account_1": {"uid": "YOUR_UID_1", "profile": "Default"},
    "your_account_2": {"uid": "YOUR_UID_2", "profile": "Default"},
}

CATEGORY_KEYWORDS = {
    "自媒体/视频/内容": ['自媒体', '内容', '视频', '直播', '流量', '粉丝', '创作', '剪辑', '剪映', '封面', '短视频',
                       '不露脸', '数字人', '换脸', '口播', '配音', 'TTS', '动画', 'video', 'seedance', 'sora',
                       'veo', 'skill', 'Skill', '写真', '分镜', 'storyboard'],
    "AI工具/开源": ['AI', 'agent', 'Claude', 'GPT', 'Codex', 'GitHub', '开源', '工具', 'API', 'MCP',
                    '模型', '3D', 'LLM', 'SDK', 'framework', 'mcp', 'plugin'],
    "创业/商业/赚钱": ['赚', '接单', '收入', '变现', '商机', '暴利', 'Fiverr', '闲鱼', '副业', '简历',
                       '创业', '月入', '年入', '客单价'],
    "投资": ['股', '投资', '黄仁勋', 'GTC', '市值', '交易', 'MRVL', 'NVIDIA', '供应链'],
}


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
    raise RuntimeError("Cannot read Chrome Safe Storage key")


def get_cookies(profile="Default"):
    key = get_chrome_key()
    db = os.path.expanduser(f"~/Library/Application Support/Google/Chrome/{profile}/Cookies")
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
            if ver >= 24 and len(dec) > 32:
                dec = dec[32:]
            cookies[name] = dec.decode("utf-8").strip("\x00")
        except:
            pass
    return cookies


def make_headers(cookies):
    ct0 = cookies.get("ct0", "")
    all_cookie = "; ".join(f"{k}={v}" for k, v in cookies.items() if v)
    return {
        "Authorization": f"Bearer {urllib.parse.unquote(BEARER)}",
        "X-Csrf-Token": ct0,
        "X-Twitter-Auth-Type": "OAuth2Session",
        "X-Twitter-Active-User": "yes",
        "Cookie": all_cookie,
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Referer": "https://x.com/i/bookmarks",
    }


# ── Fetch Bookmarks ─────────────────────────────────────
def fetch_bookmarks(headers, days_back=1):
    cutoff = datetime.utcnow() - timedelta(days=days_back)
    features = json.dumps({
        "rweb_video_screen_enabled": False, "profile_label_improvements_pcf_label_in_post_enabled": True,
        "responsive_web_graphql_timeline_navigation_enabled": True,
        "responsive_web_graphql_skip_user_profile_image_extensions_enabled": False,
        "creator_subscriptions_tweet_preview_api_enabled": True,
        "verified_phone_label_enabled": False, "communities_web_enable_tweet_community_results_fetch": True,
        "c9s_tweet_anatomy_moderator_badge_enabled": True,
        "articles_preview_enabled": True, "responsive_web_edit_tweet_api_enabled": True,
        "graphql_is_translatable_rweb_tweet_is_translatable_enabled": True,
        "view_counts_everywhere_api_enabled": True, "longform_notetweets_consumption_enabled": True,
        "responsive_web_twitter_article_tweet_consumption_enabled": True,
        "tweet_awards_web_tipping_enabled": False,
        "freedom_of_speech_not_reach_fetch_enabled": True, "standardized_nudges_misinfo": True,
        "tweet_with_visibility_results_prefer_gql_limited_actions_policy_enabled": True,
        "longform_notetweets_rich_text_read_enabled": True, "longform_notetweets_inline_media_enabled": False,
        "responsive_web_enhance_cards_enabled": False,
    })

    bookmarks = []
    cursor = None
    seen = set()

    for page in range(30):
        variables = {"count": 100, "includePromotedContent": False}
        if cursor:
            variables["cursor"] = cursor
        path = f'/i/api/graphql/Fy0QMy4q_aZCpkO0PnyLYw/Bookmarks?variables={urllib.parse.quote(json.dumps(variables))}&features={urllib.parse.quote(features)}'
        try:
            req = urllib.request.Request(f"https://x.com{path}", headers=headers)
            with urllib.request.urlopen(req) as resp:
                data = json.loads(resp.read())
        except Exception as e:
            print(f"  Page {page}: Error {e}")
            break

        instructions = data.get("data", {}).get("bookmark_timeline_v2", {}).get("timeline", {}).get("instructions", [])
        new_cursor = None
        page_count = 0
        too_old = False

        for inst in instructions:
            for entry in inst.get("entries", []):
                content = entry.get("content", {})
                if content.get("cursorType") == "Bottom" or entry.get("entryId", "").startswith("cursor-bottom"):
                    new_cursor = content.get("value")
                result = content.get("itemContent", {}).get("tweet_results", {}).get("result", {})
                if not result:
                    continue
                tw = result.get("tweet", result)
                legacy = tw.get("legacy", {})
                tweet_id = tw.get("rest_id") or legacy.get("id_str", "")
                if not tweet_id or tweet_id in seen:
                    continue
                seen.add(tweet_id)

                date_str = legacy.get("created_at", "")
                if date_str:
                    try:
                        dt = datetime.strptime(date_str, "%a %b %d %H:%M:%S %z %Y")
                        if dt.replace(tzinfo=None) < cutoff:
                            too_old = True
                            continue
                    except:
                        pass

                user_result = tw.get("core", {}).get("user_results", {}).get("result", {})
                user_core = user_result.get("core", {})
                user_legacy = user_result.get("legacy", {})
                author = user_core.get("screen_name") or user_legacy.get("screen_name", "?")

                note = tw.get("note_tweet", {}).get("note_tweet_results", {}).get("result", {}).get("text", "")
                text = note if note else legacy.get("full_text", "")

                bookmarks.append({
                    "id": tweet_id,
                    "date": date_str,
                    "author": author,
                    "text": text,
                    "likes": legacy.get("favorite_count", 0),
                    "url": f"https://x.com/{author}/status/{tweet_id}",
                })
                page_count += 1

        if too_old or not new_cursor or page_count == 0:
            break
        cursor = new_cursor
        time.sleep(2)

    return bookmarks


# ── Categorize ──────────────────────────────────────────
def categorize(bookmark):
    text = bookmark["text"].lower()
    for cat, keywords in CATEGORY_KEYWORDS.items():
        if any(kw.lower() in text for kw in keywords):
            return cat
    return "其他"


# ── Dedup against existing ──────────────────────────────
def load_existing_ids():
    ids = set()
    for fname in os.listdir(DATA_DIR):
        if fname.endswith("_bookmarks.json") or fname.endswith("_bookmarks_june.json"):
            try:
                with open(os.path.join(DATA_DIR, fname)) as f:
                    for b in json.load(f):
                        ids.add(b.get("id", ""))
            except:
                pass
    # Also check the sync history
    history_path = os.path.join(DATA_DIR, "bookmark_sync_history.json")
    if os.path.exists(history_path):
        with open(history_path) as f:
            for bid in json.load(f):
                ids.add(bid)
    return ids


def save_sync_history(new_ids):
    history_path = os.path.join(DATA_DIR, "bookmark_sync_history.json")
    existing = set()
    if os.path.exists(history_path):
        with open(history_path) as f:
            existing = set(json.load(f))
    existing.update(new_ids)
    with open(history_path, "w") as f:
        json.dump(list(existing), f)


# ── Generate Daily Report ───────────────────────────────
def generate_report(new_bookmarks, date_str):
    report_dir = os.path.join(VAULT_BASE, "书签日报")
    os.makedirs(report_dir, exist_ok=True)

    # Categorize
    categorized = {}
    for b in new_bookmarks:
        cat = categorize(b)
        categorized.setdefault(cat, []).append(b)

    # Build report
    lines = [
        "---",
        f"date: {date_str}",
        f"total: {len(new_bookmarks)}",
        "type: 日报",
        "tags: [书签日报, 自动生成]",
        "---",
        "",
        f"# 书签日报 {date_str}",
        "",
        f"> 今日新增 **{len(new_bookmarks)}** 条书签",
        "",
    ]

    if not new_bookmarks:
        lines.append("今日无新增书签。")
    else:
        # Summary table
        lines.append("## 分类统计")
        lines.append("")
        lines.append("| 分类 | 数量 |")
        lines.append("|------|------|")
        for cat in ["自媒体/视频/内容", "AI工具/开源", "创业/商业/赚钱", "投资", "其他"]:
            count = len(categorized.get(cat, []))
            if count > 0:
                lines.append(f"| {cat} | {count} |")
        lines.append("")

        # Top bookmarks by likes
        top = sorted(new_bookmarks, key=lambda x: -x["likes"])[:5]
        if top:
            lines.append("## 高赞 Top 5")
            lines.append("")
            lines.append("| 赞 | 作者 | 内容 |")
            lines.append("|-----|------|------|")
            for b in top:
                text_preview = b["text"][:60].replace("|", "/").replace("\n", " ")
                lines.append(f"| {b['likes']} | @{b['author']} | {text_preview} |")
            lines.append("")

        # Details by category
        for cat in ["自媒体/视频/内容", "AI工具/开源", "创业/商业/赚钱", "投资", "其他"]:
            items = categorized.get(cat, [])
            if not items:
                continue
            lines.append(f"## {cat}")
            lines.append("")
            for b in sorted(items, key=lambda x: -x["likes"]):
                text_preview = b["text"][:120].replace("\n", " ")
                lines.append(f"- **@{b['author']}** (L:{b['likes']}) — {text_preview}")
                lines.append(f"  [原文]({b['url']})")
                lines.append("")

    report_path = os.path.join(report_dir, f"书签日报-{date_str}.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return report_path


# ── Update Vault Files ──────────────────────────────────
def update_vault_index(new_count, date_str):
    index_path = os.path.join(VAULT_BASE, "X书签 - 总览与索引.md")
    if not os.path.exists(index_path):
        return

    with open(index_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Update date
    content = re.sub(r"date: \d{4}-\d{2}-\d{2}", f"date: {date_str}", content)

    # Update total count
    match = re.search(r"total: (\d+)", content)
    if match:
        old_total = int(match.group(1))
        new_total = old_total + new_count
        content = content.replace(f"total: {old_total}", f"total: {new_total}")

    with open(index_path, "w", encoding="utf-8") as f:
        f.write(content)


# ── Main ────────────────────────────────────────────────
def main():
    days_back = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    date_str = datetime.now().strftime("%Y-%m-%d")

    print(f"=== X Bookmark Sync — {date_str} ===")
    print(f"Looking back {days_back} day(s)\n")

    existing_ids = load_existing_ids()
    print(f"Existing bookmark IDs: {len(existing_ids)}")

    all_new = []

    for account, config in ACCOUNTS.items():
        print(f"\n--- @{account} (profile: {config['profile']}) ---")
        try:
            cookies = get_cookies(config["profile"])
            if not cookies.get("ct0"):
                print(f"  No X login found in {config['profile']}")
                continue

            # Verify this is the right account
            twid = cookies.get("twid", "")
            uid = urllib.parse.unquote(twid).replace("u=", "")
            if uid != config["uid"]:
                print(f"  Warning: expected uid {config['uid']}, got {uid}")
                # Still try, might work

            headers = make_headers(cookies)
            bookmarks = fetch_bookmarks(headers, days_back)
            print(f"  Fetched: {len(bookmarks)}")

            # Dedup
            new = [b for b in bookmarks if b["id"] not in existing_ids]
            print(f"  New (after dedup): {len(new)}")

            for b in new:
                b["source_account"] = account

            all_new.extend(new)

        except Exception as e:
            print(f"  Error: {e}")

    print(f"\n=== Total new bookmarks: {len(all_new)} ===")

    if all_new:
        # Save sync history
        save_sync_history([b["id"] for b in all_new])

        # Save raw data
        raw_path = os.path.join(DATA_DIR, f"bookmarks_sync_{date_str}.json")
        with open(raw_path, "w", encoding="utf-8") as f:
            json.dump(all_new, f, ensure_ascii=False, indent=2)
        print(f"Raw data: {raw_path}")

        # Update vault index
        update_vault_index(len(all_new), date_str)

    # Generate daily report (even if empty)
    report_path = generate_report(all_new, date_str)
    print(f"Report: {report_path}")

    # Print summary
    if all_new:
        cats = Counter(categorize(b) for b in all_new)
        print(f"\nCategories:")
        for cat, count in cats.most_common():
            print(f"  {cat}: {count}")

        print(f"\nTop 3:")
        for b in sorted(all_new, key=lambda x: -x["likes"])[:3]:
            print(f"  @{b['author']} L:{b['likes']} | {b['text'][:80]}")


if __name__ == "__main__":
    main()
