# AI Hub · Run a team of AI bots from one Telegram group

[한국어](README.md) · MIT License · Python 3.8+ · zero dependencies

Write `Gemini: find 3 winter snack trends` in a Telegram group and the hub hands a short task card to that AI bot, collects the answer into a file, and posts a 3-line summary back.
If nobody is named, the hub routes by keywords, then asks a manager bot, then shows buttons.
A local dashboard shows what every bot is doing right now.

- Python standard library only, nothing to `pip install`
- If your AIs are already Telegram bots, the hub itself costs nothing (API keys are optional)
- Runs on your own computer and only takes orders from your own account

> The hub's chat messages and setup screens are in Korean for now. English UI strings are a welcome contribution (see [CONTRIBUTING.md](CONTRIBUTING.md)).


## Who it is for

Good fit
- You already use several AIs as Telegram bots (a Grok bot, a Gemini bot, Claude Code connected to Telegram, your own bots)
- You are a solo creator or one-person business that wants to split work across AIs and keep one record

Not a fit
- You have no AI bots yet. The hub does not create AIs; without bots you can only use the "manual" adapter and paste cards yourself
- You cannot keep a computer on. When the computer sleeps, the hub stops

Each AI bot's own program must be running, and it must be allowed to answer messages from other bots.


## How it works

```
You ──► Telegram group ──► Hub (your computer)
                              │  1. name / keyword / manager bot → pick an agent
                              │  2. send a ≤400-char task card
                              ▼
                         AI bot answers in the group
                              │
                              ▼
                 Hub saves results/, posts a summary,
                 updates hub.db and the dashboard
```

Guard rails
- Bot-to-bot hand-offs stop after 3 hops (`max_depth`) and come back to you
- Each agent has a daily call cap (default 50) and duplicates within 10 minutes are skipped
- Anything like publishing, paying or deleting comes up as an approval button only you can press


## Quick start

1. Install Python 3.8+ (Windows: tick "Add python.exe to PATH")
2. In Telegram, create a hub bot with @BotFather, then
   - `/setprivacy` → Disable
   - turn on Bot-to-Bot Communication Mode in the bot's settings
3. Make a group with you, the hub bot and your AI bots, and make all bots admins
4. Download this repo (Code → Download ZIP, or Releases), unzip it
5. Run the first-time setup
   - macOS: double-click `1_처음설정_맥.command` (first-time setup)
   - Windows: double-click `1_처음설정_윈도우.bat`
   - or in a terminal: `python3 hub.py --setup`
   The token is saved only to `.env`. Send any message in the group and the hub finds your user ID and the group ID by itself.
6. Start the hub
   - macOS: `2_허브켜기_맥.command` (start hub), Windows: `2_허브켜기_윈도우.bat`
   - or `python3 hub.py --open`

Optional on macOS: `3_자동실행_켜기_맥.command` starts the hub at login and restarts it if it stops (`4_…` turns it off).

Other commands
```
python3 hub.py --check   # check token, group and bots
python3 hub.py --test    # offline self-test, no token or internet needed
```


## Using it

| You write | What happens |
|---|---|
| `Gemini: winter snack trends` | Card goes straight to that agent (no AI cost for routing) |
| plain text | Keyword match, otherwise the manager bot or buttons decide |
| `@botname do X` or a reply to a bot | The hub stays out of it |

Commands: `/board`, `/done <id> [result]`, `/ok <id>`, `/redo <id>`, `/retry <id>`, `/stop`, `/go`, `/help`

Bots can end their answer with
- `넘김: Name: task` to hand off to another agent (max 3 hops)
- `승인 필요: what` to ask you for approval with buttons


## Dashboard

`http://localhost:8765` (bound to 127.0.0.1 only)
- health, uptime, alerts (call caps, stale cards, failures, unmatched replies, Telegram disconnects)
- KPIs, hourly throughput, card flow, 7-day trend, response-time distribution
- per-bot status table, searchable card list, event log, light/dark theme
- `/api/status` (JSON) and `/api/health` (200 / 503)

Alerts are also posted to the group (max 10 per day, `alerts_per_day`).


## Configuration

`config.example.json` shows every field. Per agent you can set `aliases`, `keywords`, `role` and an `adapter`:
- `telegram_bot` (default, free)
- `manual` (you paste the card yourself)
- `openai_compat`, `gemini`, `anthropic` (API, billed by the provider; keys go in `.env`)

Optional: `notion_import.py` imports a read-only snapshot of a Notion task database into the dashboard. See [examples/notion_snapshot.example.json](examples/notion_snapshot.example.json).


## Files the hub creates

`config.json`, `.env`, `hub.db`, `logs/`, `results/`, `backups/` — all in `.gitignore`. Never share them; they hold your token and your records.


## Contributing and license

Issues and pull requests are welcome. Both `python3 hub.py --test` and `python3 notion_import.py --test` must pass. See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

MIT — see [LICENSE](LICENSE).
