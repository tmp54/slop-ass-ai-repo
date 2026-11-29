# slop-ass-ai-repo

A bunch of slops...

## Setup

### 1. Tools

[mise](https://mise.jdx.dev) pins Node 26, pnpm 12, Python 3.15, uv and just in `mise.toml`. Install mise and [activate it in your shell](https://mise.jdx.dev/getting-started.html), then from the repo root:

```bash
mise trust      # allow this repo's mise.toml
mise install
```

### 2. Root

```bash
pnpm install    # oxlint, oxfmt, lint-staged, tsrs, and the husky pre-commit hook
```

The root and `frontend/` are separate pnpm projects (not a workspace), so each needs its own `pnpm install`.

### 3. Backend

FastAPI + SQLite (SQLAlchemy, Alembic), managed with `uv`. Uses a stub AI by default; see `backend/README.md` to enable the real pipeline.

```bash
cd backend
cp .env.example .env          # edit if needed
uv sync
uv run alembic upgrade head   # create the SQLite schema (required before first run)
uv run uvicorn app.main:app --reload --port 8000
uv run pytest
```

API docs at http://localhost:8000/docs. More in `backend/README.md`.

### 4. Frontend

Vue 3 + Vite + TypeScript, Pinia, Vue Router. Needs the backend on `http://localhost:8000` (override with `VITE_API_BASE_URL`).

```bash
cd frontend
pnpm install
pnpm dev         # http://localhost:5173
pnpm test        # Vitest (VITE_TEST_BACKEND_URL=http://localhost:8000 also runs a live-backend test)
pnpm build
```

## Git hooks, lint & format

The pre-commit hook runs lint-staged: oxlint and oxfmt on staged files, plus ruff and `just typecheck` (ty) when backend Python is staged, and `pnpm typecheck` (vue-tsc) when frontend TypeScript/Vue is staged.
The commit-msg hook runs commitlint: messages must follow [Conventional Commits](https://www.conventionalcommits.org), e.g. `feat: add restatement panel` or `fix(backend): reject empty notes`.

```bash
pnpm lint          # oxlint, whole repo (type-aware via tsrs)
pnpm format        # oxfmt --check, whole repo (lint:fix / format:fix to apply)
cd backend && just check   # ruff format/lint, ty, pytest (just fix to apply; just --list for all)
```

`pnpm lint` inside `frontend/` reuses the root config and the root's `tsrs`, so run the root `pnpm install` first.
