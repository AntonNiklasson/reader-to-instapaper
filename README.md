# reader-to-instapaper

Reader is the single inbox. This script sends everything in the Reader Library that a Kobo can show through Instapaper.

Python 3 standard library only. No install step.

## What it sends

- **Locations:** Inbox (`new`), Later, Shortlist. It skips Feed and Archive. If you save a Feed item to your Library, the next run picks it up.
- **Types:** articles and RSS items with a web URL.
- **Skipped:** PDFs, EPUBs, emails/newsletters, videos, tweets, highlights, notes. Kobo's Instapaper integration or free Instapaper can't show these.

Each document is sent once. Sent IDs are recorded in `synced.json`.

Instapaper fetches and parses each URL again. Paywalled pages can arrive incomplete.

## Setup

```sh
cp .env.example .env    # add your token + Instapaper login
./sync.py --dry-run     # show what it will send
./sync.py               # first run: sends the whole Library backlog
./install-launchd.sh    # run every 15 min (INTERVAL=600 ./install-launchd.sh to change)
```

Readwise token: https://readwise.io/access_token

To skip the backlog and send only new saves, run `./sync.py --mark-existing` once instead of the first `./sync.py`.

## How runs work

- A normal run checks only documents updated since the last run (with 10 min overlap).
- Once a day, a run checks the whole Library.
- If a send fails, the run keeps the old check time. The next run tries again.
- Exit codes: `0` ok, `1` some sends failed, `2` config/auth error.

## Options

```sh
./sync.py --dry-run                     # print, send nothing, change no state
./sync.py --full                        # check the whole Library now
./sync.py --limit 5                     # send at most 5
./sync.py --tag kobo                    # only one Reader tag
./sync.py --location later              # only one location (repeat for more)
./sync.py --mark-existing               # record matches as sent, send nothing
```

## Stop the schedule

```sh
launchctl bootout gui/$(id -u)/local.reader-to-instapaper
rm ~/Library/LaunchAgents/local.reader-to-instapaper.plist
```

## Notes

- Don't connect Instapaper in Reader's Integrations. If you do, Reader imports the same articles back from Instapaper.
- `synced.json` is local state. If you delete it, the script sends the whole Library again. Instapaper moves duplicates to the top of the list but doesn't create a second copy.
- Kobo shows only Instapaper's main list. It doesn't show articles in folders.
