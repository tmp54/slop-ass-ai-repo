# Configuration reference

Every setting the app reads. Nothing else is configurable: there are no config files besides these variables.

## Backend

The backend reads real environment variables and a `.env` file in its working directory (`backend/`, so start it from there). A real environment variable wins over the same name in `.env`. Copy `backend/.env.example` to `backend/.env` to start (`mise run setup` does this); `.env` is never committed.

| Variable                    | Default                    | What it does                                                                                                                                                                                                                                                                                                                       |
| --------------------------- | -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `DATABASE_URL`              | `sqlite:///./handoff.db`   | SQLAlchemy URL. A relative SQLite path is resolved from the directory you start the process in. Alembic reads the same variable.                                                                                                                                                                                                   |
| `CORS_ORIGINS`              | `http://localhost:5173`    | Comma-separated browser origins allowed to call the API. It must match the origin the frontend is served from exactly (scheme, host and port).                                                                                                                                                                                     |
| `AI_PIPELINE`               | `app.ai.stub:StubPipeline` | The AI implementation as `module:Class`. The stub returns canned `(stub)` text. Use `app.ai.pipeline:Pipeline` for the real one (the `handoff-ai` package).                                                                                                                                                                        |
| `ANTHROPIC_API_KEY`         | empty                      | Needed only by `app.ai.pipeline:Pipeline`. If it is missing, drafting fails with 502 `ai_unavailable` and the handoff stays `submitted`.                                                                                                                                                                                           |
| `ANTHROPIC_MODEL`           | unset                      | Overrides the model the prompts were tuned with (`MODEL` in `packages/handoff-ai/src/handoff_ai/prompts/__init__.py`, now `claude-sonnet-5-5`). For demos and tests only: see `packages/handoff-ai/README.md`. A different model also needs a real call to check, because mocked tests cannot catch API-shape differences (D-005). |
| `ANTHROPIC_TIMEOUT_SECONDS` | `60`                       | Longest one model call may wait. The SDK's own retries are off.                                                                                                                                                                                                                                                                    |
| `ANTHROPIC_MAX_TOKENS`      | unset (`0`)                | Overrides the output limit per model call the prompts were tuned with (`MAX_TOKENS`, now `4096`). For demos and tests only. A reply cut off by the limit fails instead of being retried.                                                                                                                                           |
| `GITHUB_TOKEN`              | empty                      | Read-only token the real pipeline uses to fetch PR and issue text. Optional: it avoids rate limits and allows private repos.                                                                                                                                                                                                       |

`ANTHROPIC_*` and `GITHUB_TOKEN` have no effect while `AI_PIPELINE` is the stub. When the real pipeline is first used, the backend logs a warning for `ANTHROPIC_MODEL` or `ANTHROPIC_MAX_TOKENS` if it differs from the tuned value. A value equal to the tuned one is quiet, but it still pins that value: leave both unset unless you are running a demo or a test.

## Frontend

| Variable                | Default                 | What it does                                                                                                                |
| ----------------------- | ----------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `VITE_API_BASE_URL`     | `http://localhost:8000` | Where the browser sends API requests. Vite writes it into the JavaScript at **build** time, so changing it needs a rebuild. |
| `VITE_TEST_BACKEND_URL` | unset                   | Tests only. When set, `pnpm test` also runs the integration test against that live backend.                                 |

Set them in the shell or in `frontend/.env`. `frontend/.env.example` shows the format.

## handoff-ai eval

The live eval in `packages/handoff-ai/` reads `ANTHROPIC_API_KEY` from `packages/handoff-ai/.env` (copy `.env.example`; `mise run setup` does this) or the environment. Nothing else in the package is configured by environment: the backend passes its settings in. In CI the key is the `ANTHROPIC_API_KEY` repository secret. See `packages/handoff-ai/README.md`.

Backend tests force the stub pipeline whatever `.env` says, so a normal `pytest` run never calls Anthropic.
