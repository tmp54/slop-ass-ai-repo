# slop-ass-ai-repo

A bunch of slops...

## Setup

### 1. Tools

[mise](https://mise.jdx.dev) pins Node 26, pnpm 12, Python 3.15, uv, just, jactionlint and shellcheck in `mise.toml`. Install mise and [activate it in your shell](https://mise.jdx.dev/getting-started.html), then from the repo root:

```bash
mise trust      # allow this repo's mise.toml
mise install
```

### 2. Root

```bash
pnpm install    # oxlint, oxfmt, lint-staged, concurrently, the skills CLI, and the husky pre-commit hook
pnpm exec skills experimental_install --agent claude-code codex   # shared AI agent skills, from skills-lock.json
```

The root and `frontend/` are separate pnpm projects (not a workspace), so each needs its own `pnpm install`.

The agent skills aren't committed, only pinned in `skills-lock.json`. Run the install again after the lock file changes. It puts them in `.agents/skills/` for Codex and links them into `.claude/skills/` for Claude Code (see `AI_GUIDELINES.md`).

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

The pre-commit hook runs lint-staged on staged files: oxlint, oxfmt and `pnpm typecheck` (vue-tsc) for `frontend/`; oxlint and oxfmt for everything else, jactionlint for GitHub workflows, plus ruff and `just typecheck` (ty) when backend Python is staged.
The commit-msg hook runs commitlint: messages must follow [Conventional Commits](https://www.conventionalcommits.org), e.g. `feat: add restatement panel` or `fix(backend): reject empty notes`.

```bash
pnpm lint          # whole repo: oxlint (root, frontend), jactionlint (workflows), ruff check (backend)
pnpm format        # whole repo: oxfmt --check (root, frontend), ruff format --check (backend)
pnpm typecheck     # vue-tsc (frontend), ty (backend)
pnpm test          # vitest (frontend), pytest (backend)
                   # lint:fix / format:fix to apply; append :root, :backend or :frontend for one scope (lint:backend:fix)
cd backend && just check   # ruff format/lint, ty, pytest (just fix to apply; just --list for all)
```

The root's oxlint, oxfmt and jactionlint cover everything outside `frontend/`. `frontend/` lints (type-aware via its own `tsrs`) and formats itself, with configs that import the root ones, so run the root `pnpm install` first.

## CP2 documentation

- [Design rationale](docs/design_rationale.md)
- [Prompt documentation card](docs/prompt_documentation_card.md)
- [AI usage guidelines](AI_GUIDELINES.md)
- [Interim evaluation report](docs/interim_evaluation_report.md)
