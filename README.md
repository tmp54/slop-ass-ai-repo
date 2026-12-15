# Developer handoff tool

A bunch of slops...
[![Ask DeepWiki](https://deepwiki.com/badge.svg)](https://deepwiki.com/tmp54/slop-ass-ai-repo)

A prototype that helps a developer hand unfinished work to a teammate. The sender submits notes and GitHub links, an AI drafts a structured brief, and the sender edits and approves it. The receiver reads it, asks questions and restates it in their own words, the AI flags possible misunderstandings, and the sender confirms. Built for the NYCU course CSIC30216, _AI-in-the-Loop in Software Project Cycle_ (Fall 2026).

The repository is a FastAPI backend (`backend/`) and a Vue 3 single-page app (`frontend/`). The frontend only talks to the backend API.

## How it works

Two roles take part, and everyone signs in with an account. A person is the **sender** of the handoffs they create and the **receiver** of the ones sent to them, so the same account can be both on different handoffs. See [Known limitations](#known-limitations) for what the accounts do and do not protect.

1. **Sender** creates a handoff with notes and GitHub PR or issue links. The AI drafts a brief with six sections: progress, decisions, remaining tasks, blockers, references and gaps (what the AI could not find out). The sender can edit it, as many times as needed, then approves it.
2. **Receiver** sees nothing until approval. After that they read the brief, ask questions (the sender answers) and write a restatement of the next steps in their own words.
3. **AI** compares the restatement with the brief and lists possible mismatches for the sender.
4. **Sender** either requests a revision (the receiver restates again) or confirms, which completes the handoff.

The AI only drafts and compares. It never approves or confirms, and the backend enforces that independently of the prompt.

| State               | Meaning                                                |
| ------------------- | ------------------------------------------------------ |
| `submitted`         | Notes saved. No brief yet, or the AI draft failed.     |
| `ai_drafted`        | The AI produced a brief for the sender to review.      |
| `sender_approved`   | The receiver can now see the brief, ask and restate.   |
| `receiver_restated` | A restatement is waiting for the sender's decision.    |
| `completed`         | The sender confirmed the restatement. The final state. |

The diagram and the rules for each transition are in [backend/docs/state-machine.md](backend/docs/state-machine.md). Every transition is stored with a timestamp, and questions are counted per handoff: these are the evaluation metrics ([EVALUATION_PLAN.md](EVALUATION_PLAN.md)).

## Quick start

You need `git` and a POSIX shell (macOS, Linux or WSL). Everything else is installed by [mise](https://mise.jdx.dev), which pins the exact versions in `mise.toml`. Install mise and [activate it in your shell](https://mise.jdx.dev/getting-started.html), then clone the repository and, from its root:

```bash
mise trust && mise install   # the pinned tools (Node, pnpm, Python, uv, just, ...)
mise run setup               # install dependencies, create the .env files, migrate the database
mise run seed                # optional: load two demo accounts (alice, bob) and three demo handoffs
mise run dev                 # backend on :8000, frontend on http://localhost:5173
```

No API keys are needed: the AI is a canned stub until you enable the real one (see [Using the real AI](#using-the-real-ai)). The demo script is in [docs/demo.md](docs/demo.md). `mise run seed` refuses to run on a database that already has handoffs; delete `backend/handoff.db` and run `mise run setup` to start over.

### Check that it works

With `mise run dev` running:

- `curl http://localhost:8000/health` returns `{"status":"ok"}`, and the API docs are at http://localhost:8000/docs.
- http://localhost:5173 shows the sign-in page. After `mise run seed`, sign in as `alice` (password `demo-password`) and the list shows three demo handoffs. `bob` is the receiver of the same handoffs. Without the seed, choose **Create an account** instead.
- In a second terminal, `pnpm test` from the repo root runs the backend, frontend and handoff-ai tests. They never call the real AI and need no keys.

## Repository layout

| Path                                 | What is there                                                                                                                                                      |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `backend/app/`                       | FastAPI app: `routes.py` → `services.py` → `state_machine.py`, `views.py` (role-based visibility), `schemas.py`, `models.py`                                       |
| `backend/app/ai/`                    | The backend's side of the AI: `interface.py` (picks the pipeline from `AI_PIPELINE`), `stub.py`, `pipeline.py` (the real one, set up from backend settings)        |
| `packages/handoff-ai/`               | The AI itself, installed by the backend: the versioned prompts, the Claude pipeline, the GitHub fetcher, the contract, and the promptfoo eval of the prompts       |
| `backend/alembic/`, `backend/tests/` | Database migrations, and the pytest suite (the AI pipeline's tests are in `packages/handoff-ai/`)                                                                  |
| `backend/openapi.json`               | The API contract. The frontend client is generated from it; regenerate with `just openapi` in `backend/` after an API change                                       |
| `frontend/src/`                      | Vue app: `views/`, `components/` (shadcn-vue in `components/ui/`), `composables/`, `stores/`, `api/` (`generated/` is orval output)                                |
| `docs/`                              | Demo script, configuration, deployment and the course documents                                                                                                    |
| `DECISIONS.md`, `GLOSSARY.md`        | Numbered design decisions (D-NNN) and the domain terms used in code and docs                                                                                       |
| `promptlogs/`, `AI_GUIDELINES.md`    | Logs of AI-assisted sessions and the rules for recording them                                                                                                      |
| `.github/workflows/`                 | CI: one workflow each for the root, backend, frontend and handoff-ai, plus `handoff-ai-eval.yml`, the prompt eval, run when a prompt PR is marked ready for review |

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

The root, `frontend/` and `packages/handoff-ai/` are separate pnpm projects (not a workspace), so each needs its own `pnpm install`.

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

### 5. handoff-ai

The AI package the backend installs: prompts, the Claude pipeline, and the promptfoo eval of the prompts. `backend`'s `uv sync` already installs it; this is for working on it.

```bash
cd packages/handoff-ai
uv sync
pnpm install       # promptfoo
just check         # format, lint, typecheck, pytest and the offline eval check
just eval          # the live eval: needs ANTHROPIC_API_KEY in packages/handoff-ai/.env, costs money
```

More in `packages/handoff-ai/README.md`.

## Using the real AI

By default the backend returns canned `(stub)` text. To use the Anthropic-backed pipeline, set these in `backend/.env` and restart the backend:

```bash
AI_PIPELINE=app.ai.pipeline:Pipeline
ANTHROPIC_API_KEY=<your key>
GITHUB_TOKEN=<optional: read-only token; avoids rate limits and allows private repos>
```

If the key is missing or the call fails, drafting returns 502 `ai_unavailable`, the handoff stays `submitted`, and the sender can retry. Nothing is lost. Details and every other variable: [backend/README.md](backend/README.md) and [docs/configuration.md](docs/configuration.md). Never commit `.env`.

## Troubleshooting

| Symptom                                                 | Cause and fix                                                                                                                             |
| ------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `mise: command not found`, or `uv` / `pnpm` not found   | mise is not installed or not activated in your shell. Follow its getting-started page, open a new terminal, then `mise install`.          |
| `mise` refuses to read `mise.toml`                      | Run `mise trust` once in the repo root.                                                                                                   |
| `mise run dev` fails with `Port 5173 is already in use` | The frontend port is fixed. Stop the other Vite server (or whatever uses :5173) and run it again.                                         |
| The frontend loads but every request fails              | The backend is not running, or `CORS_ORIGINS` in `backend/.env` does not match the address in the browser exactly.                        |
| The backend fails with `no such table`                  | The schema is missing. Run `mise run setup`, or `uv run alembic upgrade head` in `backend/`.                                              |
| The handoff list is empty                               | Nothing seeded yet, or you signed in as an account that is not part of the handoffs. Run `mise run seed` and sign in as `alice` or `bob`. |
| An API change does not show up in the frontend          | Run `pnpm prepare` in `frontend/` to regenerate the client from `backend/openapi.json`.                                                   |
| The commit is rejected                                  | The commit-msg hook needs a [Conventional Commits](https://www.conventionalcommits.org) message such as `fix: ...`.                       |

More demo-specific problems are in [docs/demo.md](docs/demo.md).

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

## Working on the code

- [AGENTS.md](AGENTS.md): architecture, commands, CI and conventions (also read by AI coding agents)
- [DECISIONS.md](DECISIONS.md) and [GLOSSARY.md](GLOSSARY.md): why things are the way they are, and the terms to use
- [backend/docs/api-contract.md](backend/docs/api-contract.md) and the OpenAPI UI at `/docs`: the API
- [AI_GUIDELINES.md](AI_GUIDELINES.md) and [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md): recording AI use in each PR

## Known limitations

This is a prototype for supervised trials (see D-003 and D-012 in `DECISIONS.md`).

- Basic accounts only (D-019, D-020). Passwords are hashed, but sign-in tokens never expire, there is no password reset and no limit on login attempts, and there is no email verification. Fine for supervised trials, not a production sign-in.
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
