# Novograd RP Developer Tools

A modular Discord toolkit for managing roleplay communities. The project provides faction records, application tracking, moderation utilities, and basic server administration through Discord slash commands.

> **Project status:** Initial public development release. Features are intentionally small and transparent; see the roadmap for planned work.

## Features

- **Faction directory:** create, list, inspect, and remove faction records.
- **Applications:** submit applications and let moderators review, approve, or reject them.
- **Moderation:** slash commands for warnings and viewing a member's warning history.
- **SQLite storage:** data is stored locally in `data/novograd.db`.
- **Configuration:** environment variables keep credentials out of source control.

## Requirements

- Python 3.10+
- A Discord application and bot token
- Message/content intent is not required for the slash-command features.

## Quick start

1. Clone this repository.
2. Create and activate a virtual environment.
3. Install dependencies:

   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and set `DISCORD_TOKEN`.
5. Invite the bot with the `bot` and `applications.commands` scopes. Grant only the permissions it needs.
6. Start the bot:

   ```bash
   python main.py
   ```

Set `GUILD_ID` in `.env` during development to sync commands to one test server quickly. Leave it empty to sync globally (global command updates may take time).

## Commands

| Command | Purpose |
| --- | --- |
| `/ping` | Check bot latency |
| `/faction_add` | Add a faction to the directory |
| `/faction_list` | List registered factions |
| `/faction_remove` | Remove a faction |
| `/apply` | Submit a roleplay application |
| `/application_review` | Approve or reject an application |
| `/warn` | Add a moderation warning |
| `/warnings` | View a member's warning history |

Administrative commands require Discord's **Manage Server** permission. Moderation commands require **Moderate Members**.

## Configuration

See [`.env.example`](.env.example). Never commit your real `.env`, bot token, API keys, or private user data.

## Data and privacy

The bot stores faction records, application text, and moderation warnings in a local SQLite database. Server administrators are responsible for informing members about this storage and handling deletion requests appropriately. Back up the `data` directory securely.

## Development

Run a syntax check with:

```bash
python -m compileall .
```

Contributions and bug reports are welcome through GitHub Issues.

## Roadmap

- Configurable application questions and review channels
- Audit log channel integration
- Automated role assignment after approval
- Unit and integration tests

## License

This project is released under the MIT License. See [LICENSE](LICENSE).
