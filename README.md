# nostalgic-arcade — Full-stack release

A Flask-powered arcade website with a real backend and database. The existing arcade UI and game mechanics are served by Flask; accounts, favourites, game scores, per-game progress, play counts and the global leaderboards are stored server-side.

## What's included

- Responsive arcade frontend and the playable mini-games from the browser build.
- Flask backend with JSON API routes.
- Signup and login with salted password hashes (Werkzeug); passwords are never stored in plain text.
- 30-day persistent login sessions.
- SQLite database created automatically on first run.
- PostgreSQL support for hosted deployment through `DATABASE_URL`.
- Server-side favourites, game scores, best score, games played and playtime.
- Global overall leaderboard and per-game leaderboards (shared by every account on the same deployed server/database).
- Password show/hide control, welcome popup, randomized win/loss reactions and original synthesized sound effects.

The Skribbl-style game remains removed, as requested.

## Run locally on Windows

1. Install Python 3.10+ (during installation, enable **Add Python to PATH**).
2. Extract the ZIP and open the `nostalgic-arcade-fullstack` folder in VS Code.
3. Double-click `run_windows.bat`, or open the VS Code terminal and run:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

4. Open **http://127.0.0.1:5000** in your browser.
5. The first run automatically creates `nostalgic_arcade.db` (SQLite). No MySQL setup is needed.

Keep the terminal running while you play. Stop the local server with Ctrl+C.

## Run locally on macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000.

## Publish it online (Render + PostgreSQL)

The ZIP is deployment-ready, but it is **not already hosted**. To make it public and let friends use the same accounts and leaderboard, you need to deploy it to a hosting provider and attach a PostgreSQL database.

1. Create a GitHub account/repository and upload the contents of this project folder (do not upload `.env`, `.venv`, or any `.db` file).
2. In Render, create a new **PostgreSQL** database. Copy its **Internal Database URL** for a web service in the same Render region (or the External URL if required by your hosting setup).
3. Create a new **Web Service** from the GitHub repository. Render can detect `render.yaml`; alternatively set:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app --bind 0.0.0.0:$PORT`
4. Add environment variables to the web service:
   - `SECRET_KEY`: a long random secret (do not reuse the example value).
   - `DATABASE_URL`: the PostgreSQL connection URL from step 2.
   - `COOKIE_SECURE`: `1`
5. Deploy. Open the generated `https://...onrender.com` address and create an account. Other players can register on that same website and share the global leaderboards.

**Important:** Do not use SQLite on an ephemeral cloud filesystem for a public deployment; use the PostgreSQL database URL. Hosting and database providers may charge for service tiers, so check the plan and billing before confirming deployment.

## API overview

- `POST /api/auth/signup` — create an account
- `POST /api/auth/login` — sign in
- `POST /api/auth/logout` — sign out
- `GET /api/me` — current player
- `GET /api/state` — current player's favourites
- `POST /api/favourites/<game_id>` — toggle a favourite
- `POST /api/scores` — save a completed game score and update progress
- `GET /api/progress` — current player's per-game progress
- `GET /api/leaderboard` — global overall and per-game leaderboards
- `GET /health` — health check

## Notes

- Local SQLite data is stored in `nostalgic_arcade.db` in the Flask instance directory. Back it up if you need to preserve local test accounts.
- Online accounts and leaderboards are shared only when all players visit the same deployed URL backed by the same PostgreSQL database.
- Scores are submitted by the browser after a game ends. This is suitable for a student arcade project/demo; a competitive public release would need server-authoritative game validation and abuse/rate-limit protections.
- This is a full-stack app package, not a domain registration or a hosting subscription. You control the hosting account and deployment.
