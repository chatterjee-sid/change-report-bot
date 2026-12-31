import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from bs4 import BeautifulSoup

from config import load_dotenv_if_present

DEFAULT_STATE_PATH = Path("state/snapshot.json")


def normalize_text(raw: str) -> str:
    return re.sub(r"\s+", " ", raw).strip()


def fetch_and_extract(url: str, selector: str, timeout: float = 20.0) -> tuple[str, str]:
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; PageWatchBot/1.0; +https://github.com)",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    with httpx.Client(timeout=timeout, follow_redirects=True, headers=headers) as client:
        response = client.get(url)
        response.raise_for_status()

    soup = BeautifulSoup(response.text, "html5lib")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    if selector:
        target = soup.select_one(selector)
        if target is None and selector == "body":
            target = soup
    else:
        target = soup.body or soup

    if target is None:
        raise ValueError(f"Selector did not match any element: {selector!r}")

    text = normalize_text(target.get_text(" ", strip=True))
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return digest, text


def load_snapshot(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_snapshot(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.write("\n")


def main() -> int:
    load_dotenv_if_present()
    parser = argparse.ArgumentParser(description="Check a web page selector for changes.")
    parser.add_argument("--url", default=os.getenv("WATCH_URL"), help="Target page URL")
    parser.add_argument(
        "--selector",
        default=os.getenv("WATCH_SELECTOR", "main"),
        help="CSS selector to monitor (default: main)",
    )
    parser.add_argument(
        "--state",
        default=os.getenv("WATCH_STATE", str(DEFAULT_STATE_PATH)),
        help="Path to snapshot JSON file",
    )
    parser.add_argument(
        "--init",
        action="store_true",
        help="Write baseline snapshot without reporting an update",
    )
    args = parser.parse_args()

    if not args.url:
        print("ERROR: --url or WATCH_URL is required.", file=sys.stderr)
        return 2

    state_path = Path(args.state)
    previous = load_snapshot(state_path)

    try:
        digest, text = fetch_and_extract(args.url, args.selector)
    except Exception as exc:
        print(f"FETCH_ERROR: {exc}", file=sys.stderr)
        return 1

    snapshot = {
        "url": args.url,
        "selector": args.selector,
        "hash": digest,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "snippet": text[:400],
    }

    if args.init or previous is None:
        save_snapshot(state_path, snapshot)
        print(f"INITIALIZED: {state_path} (hash={digest[:12]})")
        return 0

    if previous.get("hash") != digest:
        save_snapshot(state_path, snapshot)
        print(f"CHANGED: {args.url} (old={str(previous.get('hash'))[:12]} new={digest[:12]})")
        return 10  # dedicated exit code for "update detected"

    print(f"UNCHANGED: {args.url} (hash={digest[:12]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())