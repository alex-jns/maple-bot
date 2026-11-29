# Maple Bot

A Discord bot intended to help MapleStory Classic World players gather and compare data.

## Local setup

You’ll need Python 3.11 or newer and a Discord server where you have **Manage Server** permission. Clone or download this repository, then open a terminal in the folder containing `bot.py`.

### 1. Create a virtual environment and install dependencies

On Windows (PowerShell):

```powershell
# Create the project's Python environment.
py -m venv .venv

# Install the dependencies using Python from that environment.
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

On macOS or Linux:

```bash
# Create the project's Python environment.
python3 -m venv .venv

# Install the dependencies using Python from that environment.
.venv/bin/python -m pip install -r requirements.txt
```

### 2. Set up your Discord bot

1. Create an application and get its bot token from the **Bot** tab in the [Discord Developer Portal](https://discord.com/developers/applications).
2. Add the bot to your test server with the `bot` and `applications.commands` scopes. See the [Discord Installation Guide](https://docs.discord.com/developers/quick-start/getting-started#installing-your-app).
3. Create a `.env` file beside `bot.py` and replace the placeholder with your token:

   ```dotenv
   DISCORD_TOKEN=your_bot_token_here
   ```

Keep your token private. Git ignores `.env`.

### 3. Run and test the bot

On Windows (PowerShell):

```powershell
# Start the bot with the project's Python environment.
.\.venv\Scripts\python.exe bot.py
```

On macOS or Linux:

```bash
# Start the bot with the project's Python environment.
.venv/bin/python bot.py
```

Wait for `Connected as ...!` in the terminal, then run `/hello` in your test server. The bot should reply `Hello, world!`. Press **Ctrl+C** in the terminal to stop it.

## Commands

| Command           | What it does                                                                                                 |
| ----------------- | ------------------------------------------------------------------------------------------------------------ |
| `/hello`          | Replies with `Hello, world!` to check that the bot is responding.                                            |
| `/training start` | Starts a session with your training area, character level, current EXP, and current mesos.                   |
| `/training end`   | Ends your session using your final level, EXP, and mesos. Shows the duration, net changes, and hourly rates. |

The tracker currently supports sessions where your character stays at the same level. Restarting the bot clears active sessions.

## Sources

The `level_exp` table in `database.db` contains the MapleStory Classic World Grand Launch EXP curve. It covers levels 1–100, with no next-level requirement at the level cap.

- [NiaMeowDB’s MapleStory Classic EXP table](https://meowdb.com/msclassic/guides/exp-table-level-1-to-100) provided the formulas used to generate the level-up requirements.
- [MS-Classic’s Grand Launch EXP table](https://ms-classic.com/guides/exp-table-level-1-100) was used to cross-check key level requirements and cumulative EXP totals.

## License

Maple Bot is released under the [MIT License](LICENSE).
