# pickle-bridge 🥒

**Give your phone's Pickle (피클) AI assistant tasks from your terminal and AI agents.**

Pickle is mobile-only: there is no PC app and no public API. This tool builds a
**mailbox out of a Google Sheet** so your computer can hand work to the Pickle app
already running on your phone.

```
terminal / AI agent
   │  pickle ask "..."
   ▼
Apps Script web app (HTTP API)
   │  appends a row (Status=pending)
   ▼
Google Sheet  ◀── polls every 5 min ──  Pickle app on the phone
   │                                     └ writes Reply / Result, Status=done
   ▼
the CLI polls and prints the answer
```

- No Google OAuth, service account, or credentials on the PC — just a web-app URL + token.
- Uses the Pickle account you already have on the phone.
- Latency: usually under 5 minutes (Pickle's polling interval).

## Install

```bash
pipx install pickle-bridge        # simplest
uv tool install pickle-bridge     # uv users
pip install pickle-bridge         # inside a virtualenv
```

Two commands are installed: `pickle` and `pickle-mcp`.
PyPI: https://pypi.org/project/pickle-bridge/

## Quick start (4 steps, ~5 min)

```bash
pickle setup
```

The wizard generates a token, writes a ready-to-paste `Code.gs`, and walks you through:

1. Create a spreadsheet at https://sheets.new (a `Tasks` tab is created automatically)
2. **Extensions → Apps Script** → replace the default code with `Code.gs`
3. **Deploy → New deployment → Web app** / Execute as: *Me* / Access: **Anyone** → copy the `.../exec` URL
4. Paste that URL into the wizard → connection check → it prints (and copies) the
   instruction text to send to the Pickle app

Send that text to Pickle on your phone; Pickle then checks the sheet every 5 minutes.
(If Google is not connected in the Pickle app, tell it "connect my Google account" first.)

Verify:
```bash
pickle ping
pickle ask "What's the weather in Seoul today?" --wait 900
```

## Commands

| Command | What it does |
|---|---|
| `pickle setup` | Wizard: generates `Code.gs`, token, verifies the deployment |
| `pickle ask "..."` | Hand off a task and wait for the result (900 s default) |
| `pickle ask "..." --no-wait` | Submit only, print the task id |
| `pickle list` / `pickle show <id>` | Recent tasks / one task in detail |
| `pickle cancel <id>` | Mark a pending task as cancelled |
| `pickle ping` | Check the connection |
| `pickle doctor` | Check config, connection, and a backlog of pending tasks |
| `pickle prompt --sheet <url> --copy` | Print/copy the instruction text for Pickle |
| `pickle config` | Show current config (token masked) |
| `pickle mcp` / `pickle-mcp` | Run the MCP server (agent integration) |

Exit codes: `0` done · `2` Pickle reported failure/needs confirmation · `3` timed out · `1` error

Config file: `~/.config/pickle-bridge/config.json` (Linux), `~/Library/Application Support/pickle-bridge/config.json` (macOS), `%APPDATA%\pickle-bridge\config.json` (Windows).
Set `PICKLE_BRIDGE_HOME` to override.

## Use from an AI agent (MCP)

`pickle-mcp` is a stdio MCP server exposing three tools:

| Tool | Arguments | Behaviour |
|---|---|---|
| `pickle_ask` | `task`, `wait_seconds` (600), `category` | Hand off and wait for the result |
| `pickle_status` | `id?`, `limit?` | One task, or the recent list |
| `pickle_cancel` | `id` | Mark a pending task as cancelled |

```json
{
  "mcpServers": {
    "pickle": { "command": "pickle-mcp" }
  }
}
```

Then simply tell the agent: *"Ask Pickle to book a dentist appointment."*

## Security

- The web app is deployed with "Anyone" access. **The URL plus the token is the password.**
- If it leaks: change `TOKEN` in `Code.gs`, redeploy, then `pickle config --token '<new token>'`.
- Payments, identity verification, and final confirmations are never performed by Pickle
  on its own; the bundled prompt tells it to leave those for you.
- Requests and replies are stored in your sheet — don't put sensitive personal data there.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `unauthorized` | The `TOKEN` in `Code.gs` and in the config file differ |
| `JSON 이 아닌 응답` / "Access denied" | Open the deployment URL once in a browser and click *Allow*; access must be "Anyone" |
| Tasks stay `pending` | Re-send the instruction text to the Pickle app so it registers the 5-minute schedule; check `pickle doctor` |
| After editing `Code.gs` | Paste the new code, then **Deploy → Manage deployments → Edit → New version** |

## Development

```bash
uv venv && uv pip install -e . pytest
.venv/bin/python -m pytest -q
```

## License

MIT
