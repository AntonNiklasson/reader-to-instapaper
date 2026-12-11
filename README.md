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

Open a coding agent (for example Claude Code) in this folder and paste this prompt:

```text
Set up reader-to-instapaper in this folder on this Mac. Read README.md and sync.py first.

1. Check that python3 is 3.9 or newer.
2. If .env doesn't exist, copy .env.example to .env.
3. Ask me to fill in .env myself in my editor: READWISE_TOKEN (from https://readwise.io/access_token),
   INSTAPAPER_USERNAME (login email), INSTAPAPER_PASSWORD (empty if the account has none).
   Don't ask me to paste secrets into the chat. Wait until I confirm.
4. Tell me to disconnect Instapaper in Readwise Reader → Preferences → Integrations, if it is connected.
   Otherwise Readwise Reader imports the sent articles back. Wait until I confirm.
5. Run ./sync.py --dry-run. Show me the count and a few titles. If it fails, fix the cause with me.
6. Ask me: send the whole Library backlog (./sync.py) or only new saves (./sync.py --mark-existing)?
   Run what I pick.
7. Run ./install-launchd.sh to schedule a run every 15 minutes. Then show the last lines of sync.log
   and the output of: launchctl print gui/$(id -u)/local.reader-to-instapaper | grep -E "state|last exit"
8. Tell me to connect Instapaper on the Kobo (More → Instapaper) and sync it.

Never commit .env or synced.json.
```

If you move the folder or change Python, run `./install-launchd.sh` again. It stores absolute paths.

## How runs work

- A normal run checks only documents updated since the last run (with 10 min overlap).
- Once a day, a run checks the whole Library.
- If a send fails, the run keeps the old check time. The next run tries again.
- Exit codes: `0` ok, `1` some sends failed, `2` config/auth error.

## Limitations

- Kobo highlights on Instapaper articles don't sync anywhere. Kobo's Instapaper integration doesn't support highlights.
- If you archive an article in Readwise Reader, Instapaper doesn't archive it.
- The script only adds articles to Instapaper. It never deletes or archives anything.

## Notes

- `synced.json` is local state. If you delete it, the script sends the whole Library again. Instapaper moves duplicates to the top of the list but doesn't create a second copy.
- Kobo shows only Instapaper's main list. It doesn't show articles in folders.
