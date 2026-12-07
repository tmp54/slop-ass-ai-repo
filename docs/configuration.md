# Configuration reference

Every setting the app reads. Nothing else is configurable: there are no config files besides these variables.

## Backend

The backend reads real environment variables and a `.env` file in its working directory (`backend/`, so start it from there). A real environment variable wins over the same name in `.env`. Copy `backend/.env.example` to `backend/.env` to start (`mise run setup` does this); `.env` is never committed.

| Variable                    | Default                    | What it does                                                                                                                                   |
| --------------------------- | -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| `DATABASE_URL`              | `sqlite:///./handoff.db`   | SQLAlchemy URL. A relative SQLite path is resolved from the directory you start the process in. Alembic reads the same variable.               |
| `CORS_ORIGINS`              | `http://localhost:5173`    | Comma-separated browser origins allowed to call the API. It must match the origin the frontend is served from exactly (scheme, host and port). |
| `AI_PIPELINE`               | `app.ai.stub:StubPipeline` | The AI implementation as `module:Class`. The stub returns canned `(stub)` text. Use `app.ai.pipeline:Pipeline` for the real one.               |
| `ANTHROPIC_API_KEY`         | empty                      | Needed only by `app.ai.pipeline:Pipeline`. If it is missing, drafting fails with 502 `ai_unavailable` and the handoff stays `submitted`.       |
| `ANTHROPIC_MODEL`           | `claude-sonnet-5-5`        | Model used by the real pipeline. Changing it needs a real call to check, because mocked tests cannot catch API-shape differences (D-005).      |
| `ANTHROPIC_TIMEOUT_SECONDS` | `60`                       | Longest one model call may wait. The SDK's own retries are off.                                                                                |
| `ANTHROPIC_MAX_TOKENS`      | `4096`                     | Output limit per model call. A reply cut off by this limit fails instead of being retried.                                                     |
| `GITHUB_TOKEN`              | empty                      | Read-only token the real pipeline uses to fetch PR and issue text. Optional: it avoids rate limits and allows private repos.                   |

`ANTHROPIC_*` and `GITHUB_TOKEN` have no effect while `AI_PIPELINE` is the stub.

## Frontend

| Variable                | Default                 | What it does                                                                                                                |
| ----------------------- | ----------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `VITE_API_BASE_URL`     | `http://localhost:8000` | Where the browser sends API requests. Vite writes it into the JavaScript at **build** time, so changing it needs a rebuild. |
| `VITE_TEST_BACKEND_URL` | unset                   | Tests only. When set, `pnpm test` also runs the integration test against that live backend.                                 |

Set them in the shell or in `frontend/.env`. `frontend/.env.example` shows the format.

## Test-only switches

| Variable      | What it does                                                                                                                                       |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `RUN_LIVE_AI` | `1` enables the opt-in live smoke tests in `backend/tests/ai/` (with `ANTHROPIC_API_KEY` set). They spend a little quota. See `backend/README.md`. |

Tests force the stub pipeline whatever `.env` says, so a normal `pytest` run never calls Anthropic.
