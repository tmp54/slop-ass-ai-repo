# slop-ass-ai-repo

A bunch of slops...
[![Ask DeepWiki](https://deepwiki.com/badge.svg)](https://deepwiki.com/tmp54/slop-ass-ai-repo)

An AI-assisted developer handoff tool. A sender submits notes and GitHub links, an AI drafts a structured brief, and the sender edits and approves it. A receiver reads it, asks questions and restates it in their own words, the AI flags possible misunderstandings, and the sender confirms.

## Quick start

Install [mise](https://mise.jdx.dev) and [activate it in your shell](https://mise.jdx.dev/getting-started.html), then from the repo root:

```bash
mise trust && mise install   # the pinned tools (Node, pnpm, Python, uv, just, ...)
mise run setup               # install dependencies, create backend/.env, migrate the database
mise run seed                # optional: load three demo handoffs
mise run dev                 # backend on :8000, frontend on http://localhost:5173
```

No API keys are needed: the AI is a canned stub until you enable the real one (`backend/README.md`). The demo script is in [docs/demo.md](docs/demo.md). `mise run seed` refuses to run on a database that already has handoffs; delete `backend/handoff.db` and run `mise run setup` to start over.

## Setup

The detailed steps behind `mise run setup`, for working on one part at a time.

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

## Running and demoing it

- [Demo scenario](docs/demo.md): a scripted walk-through using the seed data
- [Configuration reference](docs/configuration.md): every environment variable
- [Deployment](docs/deployment.md): running the built app on one machine, and what is still undecided

## Known limitations

This is a prototype for supervised trials (see D-003 and D-012 in `DECISIONS.md`).

- No authentication. The role is a header the browser sends, so anyone who can reach the backend can act as sender or receiver.
- Not deployed. There is no hosting, HTTPS, backup routine or deploy pipeline yet ([deployment](docs/deployment.md)).
- SQLite in a single file, meant for one backend instance.
- Updates arrive by polling every 5 seconds, so another person's change can take that long to show. There are no push notifications.
- Text and links only, no file uploads. Only `github.com` PR and issue links are accepted, and the real AI reads their title, description, comments and changed file names, not full diffs.
- AI output can be wrong or incomplete. It is labelled, editable by the sender, and never decides anything: the sender alone approves the brief and confirms the restatement. Gaps are listed rather than guessed.
- The first answer to a question is final: answers cannot be edited afterwards (D-007).
- Tests never call the real AI. The real pipeline is checked only by an opt-in live test and by hand (`backend/README.md`).

## CP2 documentation

- [Design rationale](docs/design_rationale.md)
- [Prompt documentation card](docs/prompt_documentation_card.md)
- [AI usage guidelines](AI_GUIDELINES.md)
- [Interim evaluation report](docs/interim_evaluation_report.md)
