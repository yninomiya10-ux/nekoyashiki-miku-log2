import json
import os
import re
from datetime import datetime, timezone, timedelta
from urllib.request import Request, urlopen

# ▼ ここをチャンネルID（UC...）に書き換えてください
CHANNEL_ID = "UCaAu0DXNSPXCZPg6iHVwRVw"

OUTPUT_FILE = "posts.json"
JST = timezone(timedelta(hours=9))


def load_existing():
    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {item["id"]: item for item in data.get("items", []) if "id" in item}
        except Exception:
            pass
    return {}


def fetch_html(url):
    req = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
            "Accept-Language": "ja-JP,ja;q=0.9",
        },
    )
    with urlopen(req, timeout=20) as res:
        return res.read().decode("utf-8", errors="ignore")


def extract_yt_initial_data(html):
    m = re.search(r"var ytInitialData = ({.*?});</script>", html)
    if not m:
        m = re.search(r"ytInitialData\s*=\s*({.*?});", html)
    if not m:
        return None
    return json.loads(m.group(1))


def find_posts(obj, found):
    if isinstance(obj, dict):
        if "backstagePostRenderer" in obj:
            found.append(obj["backstagePostRenderer"])
            return
        for v in obj.values():
            find_posts(v, found)
    elif isinstance(obj, list):
        for item in obj:
            find_posts(item, found)


def parse_post_renderer(p, now_jst):
    post_id = p.get("postId", "")
    if not post_id:
        return None

    runs = p.get("contentText", {}).get("runs", [])
    text = "".join(r.get("text", "") for r in runs).strip()
    title = text.replace("\n", " ")[:120] if text else "コミュニティ投稿"

    thumb = ""
    att = p.get("backstageAttachment", {})
    if "backstageImageRenderer" in att:
        thumbs = att["backstageImageRenderer"].get("image", {}).get("thumbnails", [])
        if thumbs:
            thumb = thumbs[-1].get("url", "")
    elif "postMultiImageRenderer" in att:
        imgs = att["postMultiImageRenderer"].get("images", [])
        if imgs:
            thumbs = imgs[0].get("backstageImageRenderer", {}).get("image", {}).get("thumbnails", [])
            if thumbs:
                thumb = thumbs[-1].get("url", "")

    pub_text = ""
    pt_runs = p.get("publishedTimeText", {}).get("runs", [])
    if pt_runs:
        pub_text = pt_runs[0].get("text", "")

    return {
        "id": f"post_{post_id}",
        "date": now_jst.strftime("%Y-%m-%d"),
        "dateSource": "raw",
        "rawDate": now_jst.strftime("%Y-%m-%d"),
        "rawTime": now_jst.strftime("%H:%M"),
        "contentType": "post",
        "scope": "self",
        "member": False,
        "tag": "その他",
        "title": title,
        "url": f"https://www.youtube.com/post/{post_id}",
        "thumb": thumb,
        "pubText": pub_text,
        "locked": False,
    }


def main():
    if "xxxx" in CHANNEL_ID:
        raise SystemExit("fetch_posts.py の CHANNEL_ID を実際のチャンネルID（UC...）に書き換えてください。")

    existing = load_existing()
    now_jst = datetime.now(JST)

    url = f"https://www.youtube.com/channel/{CHANNEL_ID}/posts"
    html = fetch_html(url)
    data = extract_yt_initial_data(html)
    if not data:
        raise SystemExit("ytInitialData が見つかりませんでした。")

    raw_posts = []
    find_posts(data, raw_posts)

    added = 0
    for rp in raw_posts:
        item = parse_post_renderer(rp, now_jst)
        if not item:
            continue
        if item["id"] not in existing:
            existing[item["id"]] = item
            added += 1
        else:
            if not existing[item["id"]].get("thumb") and item["thumb"]:
                existing[item["id"]]["thumb"] = item["thumb"]

    items_sorted = sorted(existing.values(), key=lambda x: x.get("date", ""), reverse=True)
    out = {
        "updatedAt": now_jst.isoformat(),
        "count": len(items_sorted),
        "items": items_sorted,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"完了: 合計 {len(items_sorted)} 件（新規 {added} 件）")


if __name__ == "__main__":
    main()
