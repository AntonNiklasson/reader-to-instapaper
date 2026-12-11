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

Requires Python 3.9+ on Linux or macOS. The bundled scheduler installer is for macOS; Linux can use a systemd user timer. A free Instapaper account is enough.

Open a coding agent (for example Claude Code) in this folder and paste this prompt:

```text
Set up reader-to-instapaper in this folder on this machine. Read README.md and sync.py first.

1. Check that python3 is 3.9 or newer.
2. If .env doesn't exist, copy .env.example to .env.
3. Ask me to fill in .env myself in my editor: READWISE_TOKEN (from https://readwise.io/access_token),
   INSTAPAPER_ACCESS_TOKEN (generate at https://www.instapaper.com/developers/applications).
   Register an Owner Only application, then generate a personal access token. No OAuth login flow is needed.
   With a token, no Instapaper username or password is needed.
   Don't ask me to paste secrets into the chat. Wait until I confirm.
4. Tell me to disconnect Instapaper in Readwise Reader → Preferences → Integrations, if it is connected.
   Otherwise Readwise Reader imports the sent articles back. Wait until I confirm.
5. Run ./sync.py --dry-run. Show me the count and a few titles. If it fails, fix the cause with me.
6. Ask me: send the whole Library backlog (./sync.py) or only new saves (./sync.py --mark-existing)?
   Run what I pick.
7. On macOS, run ./install-launchd.sh to schedule a run every 15 minutes. Then show the last lines of sync.log
   and the output of: launchctl print gui/$(id -u)/local.reader-to-instapaper | grep -E "state|last exit"
   On Linux, configure a systemd user service and timer as described below.
8. Tell me to connect Instapaper on the Kobo (More → Instapaper) and sync it.

Never commit .env or synced.json.
```

If you move the folder or change Python, run `./install-launchd.sh` again. It stores absolute paths.

## Authentication

`INSTAPAPER_ACCESS_TOKEN` uses Instapaper API v2 and takes precedence over the legacy
`INSTAPAPER_USERNAME` / `INSTAPAPER_PASSWORD` login. Remove those login values after
validating your token. Keep `.env` private (`chmod 600 .env`). A dry run checks
Readwise access only; validate the Instapaper token with an authenticated read request.

## Linux schedule

For a checkout at `/path/to/reader-to-instapaper`, user units live in
`~/.config/systemd/user/reader-to-instapaper.service` and
`~/.config/systemd/user/reader-to-instapaper.timer`. The service runs
`/usr/bin/python3 /path/to/reader-to-instapaper/sync.py` with that checkout as its
working directory and `UMask=0077`. The timer uses `OnCalendar=*:0/15` and
`Persistent=true`. Enable user lingering with `loginctl enable-linger "$USER"` if the schedule should run while logged out.
These units are installed locally; `install-launchd.sh` does not install them.

```sh
systemctl --user status reader-to-instapaper.timer
systemctl --user start reader-to-instapaper.service
journalctl --user -u reader-to-instapaper.service -n 30
# Pause or resume automatic syncing:
systemctl --user disable --now reader-to-instapaper.timer
systemctl --user enable --now reader-to-instapaper.timer
```

If the checkout moves, update the service paths and run `systemctl --user daemon-reload`.
The script reads `.env` on every run; credential changes need no service reload.

## How runs work

- A normal run checks only documents updated since the last run (with 10 min overlap).
- Once a day, a run checks the whole Library.
- If a send fails, the run keeps the old check time. The next run tries again.
- Exit codes: `0` ok, `1` some sends failed, `2` config/auth error.

## Limitations

- Kobo highlights on Instapaper articles don't sync anywhere. Kobo's Instapaper integration doesn't support highlights.
- Archiving an article in Readwise Reader archives its matching Instapaper bookmark on the next run. Only previously sent entries are included; deleted bookmarks are never recreated.
- With an Instapaper token, each run checks the Instapaper archive and archives matching Reader documents previously sent by this script (exact source URL match). Entries skipped with `--mark-existing` are excluded.
- Each successful archive in either direction is recorded locally and applied once. Unarchiving, reading progress, and highlights are not synced back. Reopening an article in Reader does not cause it to be archived again.
- `--dry-run` previews archive changes without writing; `--mark-existing` does not run archive sync. Failed updates retry on the next run.
- The script adds articles to Instapaper and mirrors archives in both directions. Explicit Instapaper deletions also delete their matching Reader documents (including their highlights and notes).

## Notes

- `synced.json` is local state. If you delete it, the script sends the whole Library again. Instapaper moves duplicates to the top of the list but doesn't create a second copy.
- Kobo shows only Instapaper's main list. It doesn't show articles in folders.

## Likes and deletions

Instapaper likes (including likes synced from Kobo) add a `liked` tag to the matching
Reader document. Existing tags are preserved. This is additive: unliking does not
remove the Reader tag. Only documents sent by this script are included.

Explicit Instapaper deleted IDs delete the matching Reader document, including its
highlights and notes. Bookmark IDs are recorded when observed, so deletions made
before the first ID mapping cannot be matched and are left alone. Missing URLs
alone never trigger deletion. Deleted entries remain in local state to prevent
resending. Failed writes retry; `--dry-run` previews likes and deletions without
changing local or remote state. `--mark-existing` skips these operations.
