# reader-to-instapaper

I use [Readwise Reader](https://readwise.io/read) for everything I read: articles, newsletters, videos. I use a Kobo for books. I want to read some articles on the Kobo too, but the Kobo integrates only with Instapaper, not with Readwise Reader.

So this script sends articles from Readwise Reader to Instapaper. I save everything to Readwise Reader only. Instapaper gets the articles the Kobo can show.

Python 3 standard library only. No install step.

## What it sends

- **Locations:** Inbox (`new`), Later, Shortlist. It skips Feed and Archive. If you save a Feed item to your Library, the next run picks it up.
- **Types:** articles and RSS items with a web URL.
- **Skipped:** PDFs, EPUBs, emails/newsletters, videos, tweets, highlights, notes. Kobo's Instapaper integration or free Instapaper can't show these.

Each document is sent once. Sent IDs are recorded in `synced.json`.

Instapaper fetches and parses each URL again. Paywalled pages can arrive incomplete.

## Setup

Requires macOS (for the schedule) and Python 3.9+ (the macOS system `python3` works). A free Instapaper account is enough.

1. Create the config file:
   ```sh
   cp .env.example .env
   ```
2. Set `READWISE_TOKEN`. Get the token at https://readwise.io/access_token.
3. Set `INSTAPAPER_USERNAME` (your login email) and `INSTAPAPER_PASSWORD`. If the account has no password, leave it empty.
4. In Readwise Reader, open Preferences → Integrations. If Instapaper is connected, disconnect it. Otherwise Readwise Reader imports the sent articles back.
5. Check what the script will send:
   ```sh
   ./sync.py --dry-run
   ```
6. Do the first run. Pick one:
   ```sh
   ./sync.py                  # send the whole Library backlog
   ./sync.py --mark-existing  # skip the backlog, send only new saves from now on
   ```
7. Install the schedule (every 15 min, also runs at login):
   ```sh
   ./install-launchd.sh
   INTERVAL=600 ./install-launchd.sh   # other interval, in seconds
   ```
   If you move the folder or change Python, run the installer again. It stores absolute paths.
8. On the Kobo, connect Instapaper (More → Instapaper) and sync.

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
./sync.py --tag kobo                    # only one Readwise Reader tag
./sync.py --location later              # only one location (repeat for more)
./sync.py --mark-existing               # record matches as sent, send nothing
```

## Stop the schedule

```sh
launchctl bootout gui/$(id -u)/local.reader-to-instapaper
rm ~/Library/LaunchAgents/local.reader-to-instapaper.plist
```

## Troubleshooting

```sh
tail -f sync.log                                          # scheduled run output
launchctl print gui/$(id -u)/local.reader-to-instapaper   # job status, last exit code
launchctl kickstart gui/$(id -u)/local.reader-to-instapaper  # run now
```

- `error: Readwise Reader rejected the token`: check `READWISE_TOKEN`.
- `error: Instapaper rejected the credentials`: check `INSTAPAPER_USERNAME` / `INSTAPAPER_PASSWORD`.
- `failed (HTTP 400)`: bad URL or Instapaper rate limit. The next run tries again.
- Article missing on the Kobo: check that it is in Instapaper's Home list (not a folder). Then sync the Kobo.

## Limitations

- Kobo highlights on Instapaper articles don't sync anywhere. Kobo's Instapaper integration doesn't support highlights.
- If you archive an article in Readwise Reader, Instapaper doesn't archive it.
- The script only adds articles to Instapaper. It never deletes or archives anything.

## Notes

- `synced.json` is local state. If you delete it, the script sends the whole Library again. Instapaper moves duplicates to the top of the list but doesn't create a second copy.
- Kobo shows only Instapaper's main list. It doesn't show articles in folders.
