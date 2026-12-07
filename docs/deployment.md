# Deployment

**Status: not deployed.** D-003 deferred deployment: the prototype runs locally, and no hosting platform, domain or deploy pipeline has been chosen. This page covers what we know works, which is running the built app on one machine without the dev tooling, and what to settle before putting it where other people can reach it. For local development see the README.

## What gets deployed

Two pieces that talk over HTTP:

- **Backend**: a FastAPI app with a SQLite file (`handoff.db`). `GET /health` returns `{"status": "ok"}`.
- **Frontend**: a static bundle (`frontend/dist/`) that runs in the browser and calls the backend.

The frontend never touches the database. Settings are described in [configuration.md](configuration.md).

## Run it on one machine

Needs the tools pinned in `mise.toml` (`mise install`).

### 1. Backend

```bash
cd backend
uv sync --no-dev                      # skip the test and lint tools
cp .env.example .env                  # then edit it, see below
uv run alembic upgrade head           # create or update the SQLite schema
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Differences from the dev command: no `--reload`, and `--host 0.0.0.0` only when other machines must reach it (the default `127.0.0.1` accepts local connections only).

In `.env`:

- `CORS_ORIGINS`: the exact origin the frontend is served from, for example `https://handoff.example.org`. If it does not match, the browser blocks every API call.
- `AI_PIPELINE=app.ai.pipeline:Pipeline` with `ANTHROPIC_API_KEY` (and optionally `GITHUB_TOKEN`) to use the real AI. Leave the stub to run without keys.
- `DATABASE_URL`: the default writes `handoff.db` in the directory you start from, so always start the backend from `backend/`.

Run `alembic upgrade head` again after every update that adds a migration.

### 2. Frontend

```bash
cd frontend
pnpm install
VITE_API_BASE_URL=https://api.example.org pnpm build   # writes frontend/dist/
```

`VITE_API_BASE_URL` is baked into the JavaScript during the build, so a different backend address needs a new build. Without it the app calls `http://localhost:8000`, which only works when the browser runs on the same machine as the backend.

Serve `frontend/dist/` with any static file server. The app uses browser-history routes (`/handoffs/3`), so the server must answer unknown paths with `index.html`, or reloading a handoff page gives a 404. To try it quickly:

```bash
pnpm preview     # serves dist/ on http://localhost:4173 with that fallback
```

Remember to put `http://localhost:4173` in `CORS_ORIGINS` for that check.

### 3. Check

1. `curl http://<backend>/health` returns `{"status":"ok"}`.
2. Open the frontend, create an account (or sign in), and create a handoff for another account. With the stub the brief says `(stub)`.
3. Optional: `mise run seed` loads the demo data (see [demo.md](demo.md)).

## Before other people use it

The prototype's scope choices stay true when it is hosted, and some matter more there:

- **Basic accounts only.** Anyone who can reach the backend can register an account, tokens never expire, and nothing limits login attempts or resets a password (D-019, D-020). Keep it on a private network or behind something that restricts access, and only for supervised trials.
- **No HTTPS in the app.** Put TLS in front of both pieces (a reverse proxy or the hosting platform), and set `CORS_ORIGINS` and `VITE_API_BASE_URL` to the `https://` addresses.
- **SQLite is one file.** Keep a single backend instance with the file on local disk. Back it up by copying `handoff.db` while the backend is stopped, or with `sqlite3 handoff.db ".backup copy.db"` while it runs. The `transitions` table holds the evaluation timestamps, so losing the file loses the data.
- **Secrets stay out of git.** `.env` is ignored. On a host, set the variables in the platform's secret store instead.
- **AI cost and failure.** Every draft and every restatement check makes a model call. If one fails the API returns 502 `ai_unavailable`, and the sender retries.

## Not decided yet

Hosting platform, domain, how the two pieces are packaged (containers or not), a deploy job in CI, and a backup routine. CI today only checks and builds the code (`.github/workflows/`). Record the decision in `DECISIONS.md` when it is made, and update this page.
