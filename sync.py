#!/usr/bin/env python3
"""Send Readwise Reader documents to Instapaper.

Reader is the single inbox. Every document in the Reader Library
(Inbox, Later, Shortlist) that Instapaper can show on a Kobo is sent
to Instapaper once. Sent IDs and the last check time are stored in
`synced.json`. Standard library only.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV_FILE = ROOT / ".env"
STATE_FILE = ROOT / "synced.json"

READER_LIST_URL = "https://readwise.io/api/v3/list/"
INSTAPAPER_ADD_URL = "https://www.instapaper.com/api/add"

LIBRARY_LOCATIONS = ("new", "later", "shortlist")
ALL_LOCATIONS = (*LIBRARY_LOCATIONS, "archive", "feed")

# Kobo shows Instapaper web articles only.
CATEGORIES = {"article", "rss"}

# Overlap between runs, so a document saved during a run is not missed.
CHECK_OVERLAP = timedelta(minutes=10)
# Safety net: check the whole library once a day, in case a move in Reader
# did not change `updated_at`.
FULL_CHECK_EVERY = timedelta(hours=24)


class FatalError(Exception):
    pass


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def load_env(path: Path) -> None:
    """Read KEY=VALUE lines into os.environ. Real env vars win."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def require_env(name: str) -> str:
    value = os.environ.get(name, "")
    if not value:
        raise FatalError(f"Missing {name}. Set it in .env or the environment.")
    return value


def load_state() -> dict:
    if not STATE_FILE.exists():
        return {"last_checked": None, "synced": {}}
    return json.loads(STATE_FILE.read_text())


def save_state(state: dict) -> None:
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n")
    tmp.replace(STATE_FILE)


def http(req: urllib.request.Request) -> tuple[int, dict, bytes]:
    """Send a request. Return status, headers, body. Never raise on HTTP status."""
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers), err.read()


def fetch_reader_documents(
    token: str, location: str, tag: str | None, updated_after: str | None
) -> list[dict]:
    params = {"location": location}
    if tag:
        params["tag"] = tag
    if updated_after:
        params["updatedAfter"] = updated_after

    docs: list[dict] = []
    while True:
        url = f"{READER_LIST_URL}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(url, headers={"Authorization": f"Token {token}"})
        status, headers, body = http(req)

        if status == 429:
            wait = int(headers.get("Retry-After", "60"))
            print(f"Readwise Reader rate limit. Waiting {wait}s.")
            time.sleep(wait)
            continue
        if status in (401, 403):
            raise FatalError("Readwise Reader rejected the token. Check READWISE_TOKEN.")
        if status != 200:
            raise FatalError(f"Readwise Reader list failed: HTTP {status}: {body[:200]!r}")

        data = json.loads(body)
        docs.extend(data.get("results", []))
        cursor = data.get("nextPageCursor")
        if not cursor:
            return docs
        params["pageCursor"] = cursor


def is_sendable(doc: dict) -> bool:
    if doc.get("parent_id"):
        return False
    if doc.get("category") not in CATEGORIES:
        return False
    source = doc.get("source_url") or ""
    return source.startswith(("http://", "https://"))


def send_to_instapaper(username: str, password: str, url: str, title: str) -> int:
    auth = base64.b64encode(f"{username}:{password}".encode()).decode()
    form = {"url": url}
    if title:
        form["title"] = title
    req = urllib.request.Request(
        INSTAPAPER_ADD_URL,
        data=urllib.parse.urlencode(form).encode(),
        headers={"Authorization": f"Basic {auth}"},
        method="POST",
    )
    status, _, _ = http(req)
    return status


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Send Readwise Reader documents to Instapaper.")
    p.add_argument(
        "--location",
        action="append",
        choices=ALL_LOCATIONS,
        help="Readwise Reader location to check. Repeat for more. Default: new, later, shortlist.",
    )
    p.add_argument("--tag", help="Only send documents with this Readwise Reader tag.")
    p.add_argument("--full", action="store_true", help="Check all documents, not only ones updated since the last run.")
    p.add_argument("--dry-run", action="store_true", help="Print what to send. Send nothing. Change no state.")
    p.add_argument("--limit", type=int, default=0, help="Send at most N documents.")
    p.add_argument(
        "--mark-existing",
        action="store_true",
        help="Record all matching documents as sent without sending. Use once to skip a backlog.",
    )
    return p.parse_args()


def main() -> int:
    load_env(ENV_FILE)
    args = parse_args()
    locations = args.location or list(LIBRARY_LOCATIONS)

    token = require_env("READWISE_TOKEN")
    state = load_state()
    synced: dict = state["synced"]

    run_started = now_utc()
    last_full = state.get("last_full_check")
    full = (
        args.full
        or not state.get("last_checked")
        or not last_full
        or run_started - datetime.fromisoformat(last_full) > FULL_CHECK_EVERY
    )
    updated_after = None
    if not full:
        last = datetime.fromisoformat(state["last_checked"]) - CHECK_OVERLAP
        updated_after = last.isoformat(timespec="seconds")

    docs: list[dict] = []
    for location in locations:
        docs.extend(fetch_reader_documents(token, location, args.tag, updated_after))

    pending = [d for d in docs if is_sendable(d) and d["id"] not in synced]
    since = f"updated since {updated_after}" if updated_after else "all"
    print(f"Readwise Reader ({', '.join(locations)}; {since}): {len(docs)} found, {len(pending)} to send.")
    if args.limit:
        pending = pending[: args.limit]

    def record(doc: dict, **extra) -> None:
        synced[doc["id"]] = {
            "url": doc["source_url"],
            "title": doc.get("title"),
            "synced_at": now_utc().isoformat(timespec="seconds"),
            **extra,
        }

    if args.dry_run:
        for doc in pending:
            print(f"  would send: [{doc['category']}] {doc.get('title') or doc['source_url']}")
        return 0

    if args.mark_existing:
        for doc in pending:
            record(doc, marked_only=True)
        state["last_checked"] = run_started.isoformat(timespec="seconds")
        if full:
            state["last_full_check"] = state["last_checked"]
        save_state(state)
        print(f"Marked {len(pending)} documents as sent.")
        return 0

    username = require_env("INSTAPAPER_USERNAME") if pending else ""
    password = os.environ.get("INSTAPAPER_PASSWORD", "")

    sent = failed = 0
    for doc in pending:
        url, title = doc["source_url"], doc.get("title") or ""
        status = send_to_instapaper(username, password, url, title)
        if status == 201:
            sent += 1
            record(doc)
            save_state(state)
            print(f"  sent: {title or url}")
        elif status == 403:
            raise FatalError("Instapaper rejected the credentials. Check INSTAPAPER_USERNAME/PASSWORD.")
        else:
            # 400 = bad request or rate limit. 500 = Instapaper error. Retry next run.
            failed += 1
            print(f"  failed (HTTP {status}), retry next run: {title or url}")
        time.sleep(1)

    # Move the check window forward only if nothing failed and nothing was cut by --limit.
    # Otherwise the next run looks at the same window again.
    if not failed and not args.limit:
        state["last_checked"] = run_started.isoformat(timespec="seconds")
        if full:
            state["last_full_check"] = state["last_checked"]
    save_state(state)

    print(f"Done: {sent} sent, {failed} failed.")
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except FatalError as err:
        print(f"error: {err}", file=sys.stderr)
        sys.exit(2)
