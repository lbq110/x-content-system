#!/usr/bin/env python3
"""
X Investment Daily — fetch latest tweets from investment bloggers,
score and rank, generate top 10 daily picks, save to Obsidian vault + HTML.

Usage: python3 invest_daily.py [days_back]
Default: 1 day back
"""

import subprocess, hashlib, sqlite3, shutil, tempfile, os, json, sys
import urllib.request, urllib.parse, time
from datetime import datetime, timedelta
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

# ── Config ──────────────────────────────────────────────
DATA_DIR = "os.path.expanduser("~/x-content-system/data")"
PICKS_DIR = os.path.join(DATA_DIR, "invest_daily_picks")
VAULT_BASE = "os.path.expanduser("~/x-content-system/vault")"

BEARER = "AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA"

BLOGGERS = {
    'aleabitoreddit': {'score': 4.6, 'lang': '英语', 'cat': 'AI供应链', 'uid': '1940360837547565056',
                       'tags': ['AI半导体', '供应链瓶颈', '光子学', 'MRVL']},
    'qinbafrank': {'score': 4.4, 'lang': '中文', 'cat': '宏观研究', 'uid': '1338075202798809089',
                   'tags': ['科技产业', '全球流动性', '经济周期', '研报']},
    'charliebilello': {'score': 4.1, 'lang': '英语', 'cat': '数据策略', 'uid': '1413027896',
                       'tags': ['历史数据', '图表', '市场策略', '机构级']},
    'maojietrading': {'score': 4.1, 'lang': '中文', 'cat': '实战交易', 'uid': '1643028761561169920',
                      'tags': ['纽交所', '量化', '实操', '数据公司']},
    'xiaomustock': {'score': 4.0, 'lang': '中文', 'cat': '期权实盘', 'uid': '1507631541303713793',
                    'tags': ['期权', '半导体', '光通信', '实盘']},
    'morganhousel': {'score': 3.5, 'lang': '英语', 'cat': '投资心理', 'uid': '284278132',
                     'tags': ['金钱心理学', '长线思维', '行为金融']},
}

INVEST_KEYWORDS = [
    '投资', '交易', '持仓', '仓位', '止损', '止盈', '收益', '回撤', '买入', '卖出',
    'earnings', 'revenue', 'valuation', 'PE', 'EPS', 'market cap', 'bull', 'bear',
    '半导体', 'semiconductor', 'AI芯片', 'GPU', 'HBM', '光通信', '光模块', 'CPO',
    'MRVL', 'NVDA', 'AVGO', 'ASML', 'TSM', 'AMD', 'INTC', 'MU',
    '美联储', 'Fed', 'CPI', 'PPI', '非农', '利率', 'rate', 'inflation',
    '供应链', 'supply chain', '瓶颈', 'bottleneck', '产能',
    '期权', 'option', 'call', 'put', 'IV', 'Greeks',
    'macro', '宏观', '流动性', 'liquidity', '周期', 'cycle',
    '研报', 'research', 'analysis', '分析', '估值',
    'chart', '图表', 'data', '数据', 'historical',
]


# ── Cookie & API (reuse from other skills) ──────────────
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
        db = os.path.expanduser("~/Library/Application Support/Google/Chrome/Default/Cookies")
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
                            "id": legacy.get("id_str", ""), "date": date_str, "text": text,
                            "likes": legacy.get("favorite_count", 0),
                            "media_types": [m.get("type", "") for m in media],
                        })
        if too_old or not new_cursor: break
        cursor = new_cursor
    return tweets


# ── Scoring ─────────────────────────────────────────────
def score_tweet(text, likes, blogger_score):
    score = 0
    kw_count = sum(1 for kw in INVEST_KEYWORDS if kw.lower() in text.lower())
    if kw_count >= 3: score += 40
    elif kw_count >= 2: score += 25
    elif kw_count >= 1: score += 10

    has_data = any(kw in text for kw in ['%', '$', '亿', '万', 'billion', 'million', 'x', 'X', '倍'])
    if has_data: score += 15

    has_analysis = len(text) > 300
    if has_analysis: score += 15

    has_ticker = any(kw in text.upper() for kw in ['$MRVL', '$NVDA', '$AVGO', '$TSM', '$AMD', '$ASML', '$MU', '$INTC',
                                                     'MRVL', 'NVDA', 'AVGO', 'ASML'])
    if has_ticker: score += 10

    if likes >= 500: score += 25
    elif likes >= 200: score += 20
    elif likes >= 100: score += 15
    elif likes >= 50: score += 10
    elif likes >= 20: score += 5

    score += blogger_score * 5
    return score


def categorize(text):
    text_lower = text.lower()
    if any(kw in text_lower for kw in ['半导体', 'semiconductor', '光通信', 'cpo', '供应链', 'supply chain', 'hbm']):
        return 'AI供应链/半导体'
    elif any(kw in text_lower for kw in ['宏观', 'macro', 'fed', '美联储', 'cpi', '利率', '流动性', 'liquidity']):
        return '宏观/货币政策'
    elif any(kw in text_lower for kw in ['期权', 'option', 'call', 'put', 'iv', 'greeks']):
        return '期权/衍生品'
    elif any(kw in text_lower for kw in ['持仓', '买入', '卖出', '仓位', '止损', '实盘']):
        return '实盘/交易'
    elif any(kw in text_lower for kw in ['估值', 'valuation', 'pe', 'eps', 'revenue', 'earnings']):
        return '基本面/估值'
    else:
        return '市场观点'


# ── Main ────────────────────────────────────────────────
def main():
    days_back = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    date_str = datetime.now().strftime("%Y-%m-%d")

    print(f"=== X Investment Daily — {date_str} ===")
    print(f"Fetching last {days_back} day(s) from {len(BLOGGERS)} investment bloggers\n")

    os.makedirs(PICKS_DIR, exist_ok=True)

    cookies = get_cookies()
    if not cookies.get("ct0"):
        cookies = get_cookies("Default")
    headers = make_headers(cookies)

    all_items = []
    for handle, meta in BLOGGERS.items():
        try:
            tweets = fetch_tweets(meta['uid'], headers, days_back)
            for t in tweets:
                invest_score = score_tweet(t["text"], t["likes"], meta["score"])
                all_items.append({
                    "handle": handle, "text": t["text"][:800], "likes": t["likes"],
                    "date": t["date"],
                    "has_photo": "photo" in t.get("media_types", []),
                    "has_video": "video" in t.get("media_types", []),
                    "url": f"https://x.com/{handle}/status/{t['id']}",
                    "cat": categorize(t["text"]),
                    "lang": meta["lang"],
                    "blogger_score": meta["score"],
                    "tags": meta["tags"],
                    "invest_score": invest_score,
                })
            print(f"  @{handle}: {len(tweets)} tweets")
            time.sleep(2)
        except Exception as e:
            print(f"  @{handle}: Error {e}")
            time.sleep(3)

    all_items.sort(key=lambda x: -x["invest_score"])
    top10 = all_items[:10]

    print(f"\nTotal: {len(all_items)} tweets, Top 10 selected")

    # Save daily picks
    daily_path = os.path.join(PICKS_DIR, f"invest_{date_str}.json")
    with open(daily_path, "w", encoding="utf-8") as f:
        json.dump({"date": date_str, "total": len(all_items), "top10": top10, "all": all_items}, f, ensure_ascii=False, indent=2)
    print(f"Saved: {daily_path}")

    # Also save as current picks for HTML
    with open(os.path.join(DATA_DIR, "invest_picks_current.json"), "w", encoding="utf-8") as f:
        json.dump(top10, f, ensure_ascii=False, indent=2)

    # Generate vault daily report
    report_dir = os.path.join(VAULT_BASE, "投资每日精选")
    os.makedirs(report_dir, exist_ok=True)

    from collections import Counter
    cats = Counter(categorize(t["text"]) for t in top10)

    lines = [
        "---", f"date: {date_str}", f"total_scanned: {len(all_items)}", "type: 投资每日精选",
        "tags: [投资日报, 美股, AI供应链, 自动生成]", "---", "",
        f"# 投资每日精选 {date_str}", "",
        f"> 扫描 {len(BLOGGERS)} 个投资博主，{len(all_items)} 条推文，精选 Top 10", "",
        "## 分类", "",
        "| 分类 | 数量 |", "|------|------|",
    ]
    for cat, count in cats.most_common():
        lines.append(f"| {cat} | {count} |")
    lines.extend(["", "## Top 10", ""])

    for i, t in enumerate(top10, 1):
        lines.append(f"### {i}. @{t['handle']} — {t['cat']}（L:{t['likes']}）")
        lines.append("")
        preview = t["text"][:300].replace("\n", "\n> ")
        lines.append(f"> {preview}")
        lines.append("")
        lines.append(f"[原文]({t['url']})")
        lines.append("")

    report_path = os.path.join(report_dir, f"投资精选-{date_str}.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"Report: {report_path}")

    # Print top 10
    print(f"\n{'='*50}")
    print(f"TOP 10 INVESTMENT — {date_str}")
    print(f"{'='*50}")
    for i, t in enumerate(top10, 1):
        print(f"#{i} S:{t['invest_score']} L:{t['likes']} @{t['handle']} [{t['cat']}]")
        print(f"   {t['text'][:100]}")
        print()


if __name__ == "__main__":
    main()
