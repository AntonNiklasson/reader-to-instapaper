# reader-to-instapaper

I use [Readwise Reader](https://readwise.io/read) for everything I read: articles, newsletters, videos. I use a Kobo for books. I want to read some articles on the Kobo too, but the Kobo integrates only with Instapaper, not with Readwise Reader.

So this script sends articles from Readwise Reader to Instapaper. I save everything to Readwise Reader only. Instapaper gets the articles the Kobo can show.

## What syncs

Articles and RSS items from Reader's Inbox, Later, and Shortlist are sent to Instapaper once. Feed and Archive are skipped; saving a Feed item to your Library makes it eligible.

- Archiving an article in either app archives its match in the other.
- Liking an article in Instapaper or on Kobo adds a `liked` tag in Reader.
- **Deleting an article in Instapaper deletes its match in Reader, including highlights and notes.**

Changes back to Reader apply only to articles this sync sent.

## Limitations

- PDFs, EPUBs, emails/newsletters, videos, tweets, highlights, and notes are skipped.
- Instapaper fetches each article again, so paywalled pages may arrive incomplete.
- Kobo shows Instapaper's main list, not folders. Its Instapaper integration doesn't support highlights.
- Reading progress and highlights aren't synced. Unarchiving isn't mirrored, and unliking doesn't remove the `liked` tag.
- Archive changes are applied once. Reopening an article doesn't reset its archive sync.
- Deletions made before the sync first identifies an Instapaper article can't be matched back to Reader.

## Setup

A free Instapaper account is enough. Open a coding agent (for example Claude Code) in this folder and paste this prompt:

```text
Set up reader-to-instapaper in this folder on this machine. Read README.md and sync.py first.

1. Check that this machine can run sync.py and resolve any missing prerequisites.
2. If .env doesn't exist, copy .env.example to .env.
3. Ask me to fill in .env myself in my editor: READWISE_TOKEN (from https://readwise.io/access_token),
   INSTAPAPER_ACCESS_TOKEN (generate at https://www.instapaper.com/developers/applications).
   Register an Owner Only application, then generate a personal access token. No OAuth login flow is needed.
   With a token, no Instapaper username or password is needed.
   Don't ask me to paste secrets into the chat. Wait until I confirm.
4. Tell me to disconnect Instapaper in Readwise Reader → Preferences → Integrations, if it is connected.
   Otherwise Readwise Reader imports the sent articles back. Wait until I confirm.
5. Run ./sync.py --dry-run. Show me the count and a few titles. Validate the Instapaper token
   with a read-only API request too. If either fails, fix the cause with me.
6. Ask me: send the whole Library backlog (./sync.py) or only new saves (./sync.py --mark-existing)?
   Run what I pick.
7. Schedule a run every 15 minutes using ./install-launchd.sh on macOS or a systemd user timer
   on Linux. On Linux, ensure it runs while logged out. Verify the schedule and show the latest run result.
8. Tell me to connect Instapaper on the Kobo (More → Instapaper) and sync it.

Never commit .env or synced.json.
```
