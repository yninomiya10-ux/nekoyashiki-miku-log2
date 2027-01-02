import html
import json
import re
import urllib.request
from pathlib import Path

URL = "https://www.nijisanji.jp/talents"
OUT_PATH = Path(__file__).resolve().parent / "nijisanji-members.json"

# コラボ相手として誤爆させたくない自分の名前（必要に応じて追記）
EXCLUDE_NAMES = {
    "猫屋敷美紅",
    "ねこやしきみく",
}


def fetch_html(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as res:
        return res.read().decode("utf-8", errors="replace")


def extract_names_from_html(raw_html: str) -> list[str]:
    names: list[str] = []

    # 1. タレント詳細リンク配下のテキストを抽出
    for m in re.finditer(
        r'href=["\'](?:/talents/[^"\']+|https://www\.nijisanji\.jp/talents/[^"\']+)["\'][^>]*>(.*?)</a>',
        raw_html,
        re.S,
    ):
        text = re.sub(r"<[^>]+>", " ", m.group(1))
        text = html.unescape(re.sub(r"\s+", " ", text)).strip()
        if text and len(text) <= 40:
            names.append(text)

    # 2. JSON埋め込み（__NEXT_DATA__ 等）から name / talentName 候補を補助抽出
    for m in re.finditer(r'"(?:name|talentName|liverName)"\s*:\s*"([^"\\]{1,40})"', raw_html):
        val = html.unescape(m.group(1)).strip()
        if val and not val.startswith("http"):
            names.append(val)

    # 正規化・除外・重複排除（元の順序を維持）
    cleaned: list[str] = []
    seen: set[str] = set()
    for name in names:
        norm = name.strip()
        if not norm or norm in EXCLUDE_NAMES:
            continue
        if norm in {"TALENTS", "すべて", "にじさんじ", "NIJISANJI EN", "VirtuaReal"}:
            continue
        if norm not in seen:
            seen.add(norm)
            cleaned.append(norm)

    return cleaned


def main() -> None:
    raw_html = fetch_html(URL)
    members = extract_names_from_html(raw_html)

    # サイト側がJS描画のみで0件だった場合、既存ファイルを上書きして消さない
    if not members:
        raise RuntimeError(
            "名前を0件しか抽出できませんでした（ページがJS描画のみの可能性があります）。"
        )

    OUT_PATH.write_text(
        json.dumps(members, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(members)} members to {OUT_PATH}")


if __name__ == "__main__":
    main()
