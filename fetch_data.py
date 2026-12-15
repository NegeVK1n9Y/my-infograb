"""Fetch two public JSON datasets and write docs/data/latest.json.

The source page (https://pl99y.github.io/infograb/) is rendered in the browser
from static JSON files, so fetching its HTML alone only returns the page shell.
This script requests the two JSON files used by its news panel instead.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "docs" / "data" / "latest.json"
SOURCE_PAGE = "https://pl99y.github.io/infograb/"
NEWS_URL = SOURCE_PAGE + "data/news_timeline_latest.json"
HOTSEARCH_URL = SOURCE_PAGE + "data/news_hotsearch_latest.json"
USER_AGENT = "my-infograb/1.0 (personal learning project)"
TIMEOUT_SECONDS = 25

session = requests.Session()
session.headers.update({"User-Agent": USER_AGENT})


class FetchError(RuntimeError):
    pass


def fetch_json(url: str) -> dict[str, Any]:
    last_error: Exception | None = None
    for _ in range(2):
        try:
            response = session.get(url, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError("响应不是 JSON 对象")
            return payload
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
    raise FetchError(f"获取失败：{url}：{last_error}")


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split()).strip()


def safe_url(value: Any) -> str:
    url = clean_text(value)
    if url.startswith(("https://", "http://")):
        return url
    return ""


def date_key(value: str) -> float:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def normalize_timeline(payload: dict[str, Any]) -> dict[str, Any]:
    raw_items = payload.get("items")
    if not isinstance(raw_items, list):
        raise FetchError("新闻流缺少 items 列表")

    items: list[dict[str, str]] = []
    for raw in raw_items:
        if not isinstance(raw, dict):
            continue
        title = clean_text(raw.get("title"))
        url = safe_url(raw.get("url"))
        if not title or not url:
            continue
        items.append(
            {
                "title": title,
                "url": url,
                "source": clean_text(raw.get("source_name")),
                "channel": clean_text(raw.get("channel")),
                "published_at": clean_text(raw.get("published_at")),
            }
        )

    if not items:
        raise FetchError("新闻流没有可用条目")
    items.sort(key=lambda item: date_key(item["published_at"]), reverse=True)
    return {"source_updated_at": clean_text(payload.get("updated_at")), "items": items}


def normalize_hotsearch(payload: dict[str, Any]) -> dict[str, Any]:
    raw_items = payload.get("items")
    if not isinstance(raw_items, list):
        raise FetchError("热搜缺少 items 列表")

    items: list[dict[str, Any]] = []
    for raw in raw_items:
        if not isinstance(raw, dict):
            continue
        title = clean_text(raw.get("title"))
        url = safe_url(raw.get("url"))
        if not title or not url:
            continue
        try:
            rank: int | None = int(raw.get("rank"))
        except (TypeError, ValueError):
            rank = None
        items.append(
            {
                "rank": rank,
                "title": title,
                "url": url,
                "source": clean_text(raw.get("source_name")),
                "metric": clean_text(raw.get("metric")),
            }
        )

    if not items:
        raise FetchError("热搜没有可用条目")
    return {"source_updated_at": clean_text(payload.get("generated_at")), "items": items}


def build_data(news_payload: dict[str, Any], hotsearch_payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_page": SOURCE_PAGE,
        "news": normalize_timeline(news_payload),
        "hotsearch": normalize_hotsearch(hotsearch_payload),
    }


def has_content_changes(data: dict[str, Any]) -> bool:
    """Ignore the running timestamp and only rewrite when item content changed."""
    try:
        old = json.loads(OUTPUT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return True
    if not isinstance(old, dict):
        return True
    return (
        old.get("source_page") != data["source_page"]
        or old.get("news", {}).get("items") != data["news"]["items"]
        or old.get("hotsearch", {}).get("items") != data["hotsearch"]["items"]
    )


def write_atomic(data: dict[str, Any]) -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix="latest-", suffix=".json", dir=OUTPUT.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temp_name, OUTPUT)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def main() -> int:
    try:
        news_payload = fetch_json(NEWS_URL)
        hotsearch_payload = fetch_json(HOTSEARCH_URL)
        data = build_data(news_payload, hotsearch_payload)
    except Exception as exc:
        print(f"[error] {exc}", file=sys.stderr)
        return 1

    if not has_content_changes(data):
        print("No content changes; latest.json left untouched.")
        return 0

    write_atomic(data)
    print(
        "Wrote docs/data/latest.json: "
        f"{len(data['news']['items'])} news, {len(data['hotsearch']['items'])} hotsearch"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
