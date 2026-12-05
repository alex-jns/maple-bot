<h1 align="center">MapleStory Classic World Helper</h1>

<p align="center">Track your MapleStory Classic World training in Discord! Save your character profile and see your net EXP and mesos per session and per hour!</p>

<p align="center">
  <img src="./banner.png" alt="Pixel art of a MapleStory character in a forest clearing"><br>
  <sub>Banner image from <a href="https://msclassicfashion.com/en">MapleStory Classic Fashion</a>.</sub>
</p>

## Local setup

You’ll need Python 3.11 or newer and a Discord server where you have **Manage Server** permission. Clone or download this repository, then open a terminal in the folder containing `bot.py`.

The Discord bot and the local API run in separate terminals and use the same virtual environment. `/profile show` calls the API to read your saved profile from SQLite.

### 1. Create a virtual environment and install dependencies

The dependencies in `requirements.txt` include FastAPI for the API, Uvicorn to run it, and HTTPX so the bot can call it.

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

### 3. Start the local API

On Windows (PowerShell):

```powershell
# Run the FastAPI app defined in api.py.
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000
```

On macOS or Linux:

```bash
# Run the FastAPI app defined in api.py.
.venv/bin/python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Open the [local API docs](http://127.0.0.1:8000/docs) to check that the server is running. Leave this terminal open.

### 4. Run and test the bot

Open a second terminal in the project folder.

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

Wait for `Connected as ...!` in the terminal. In your test server, run `/hello` to check the bot connection. Then set up a profile with `/profile edit` and run `/profile show`. The bot should show your profile, and the API terminal should log a `GET /profiles/...` request. Press **Ctrl+C** in each terminal to stop the bot and API.

## Commands

| Command           | What it does                                                                                                                                    |
| ----------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| `/hello`          | Replies with `Hello, world!` to check that the bot is responding.                                                                               |
| `/profile edit`   | Creates or updates your profile. Enter your level, then choose your character’s class.                                                          |
| `/profile show`   | Shows your saved level and class privately.                                                                                                     |
| `/training start` | Enter your training area, current EXP, and current mesos. The bot uses the level and class from your saved profile.                             |
| `/training end`   | Enter your ending level, EXP, and mesos. The bot shows the duration, net changes, and hourly rates, and updates your saved level if it changed. |
| `/party join`     | Choose a world and quest to join a queue in your Discord server. The bot announces a match in the channel when the queue fills.                 |
| `/party leave`    | Remove yourself from the queue in the current Discord server.                                                                                   |
| `/party status`   | Privately check your queued world, quest, and how many players are waiting, including you.                                                      |

Training sessions can span level-ups. Profiles are saved in the local `player_data.db` file. Active training sessions are cleared when the bot restarts.

## API endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/profiles/{user_id}` | Read a saved profile |
| `PUT` | `/profiles/{user_id}` | Create or update a profile |
| `GET` | `/levels/{level}/exp` | Look up EXP requirements for a level |
| `PATCH` | `/profiles/{user_id}/level` | Save a level-up if the profile still matches the start of the session |
| `POST` | `/party/queue` | Add a player to the selected queue and return the matched user IDs when enough players are waiting |
| `GET` | `/party/queue/{server_id}/{user_id}` | Read a player's queue entry and count players waiting in the same server, world, and quest |
| `DELETE` | `/party/queue/{server_id}/{user_id}` | Remove a player's waiting entry from the specified Discord server |

Once the API is running, use the [interactive API docs](http://127.0.0.1:8000/docs) to see the request fields and try the endpoints.

## Sources

The `level_exp` table in `classic_exp.db` contains the MapleStory Classic World Grand Launch EXP curve. It covers levels 1–100, with no next-level requirement at the level cap.

- [NiaMeowDB’s MapleStory Classic EXP table](https://meowdb.com/msclassic/guides/exp-table-level-1-to-100) provided the formulas used to generate the level-up requirements.
- [MS-Classic’s Grand Launch EXP table](https://ms-classic.com/guides/exp-table-level-1-100) was used to cross-check key level requirements and cumulative EXP totals.

## License

This project is released under the [MIT License](LICENSE).
