# AGENTS.md

This file provides guidance to AI coding agents when working with code in this repository.

## What this is

A prototype AI-assisted developer handoff tool. A **sender** submits notes plus GitHub PR/issue links, an AI drafts a structured brief, and the sender edits and approves it. A **receiver** then reads it, asks questions and writes a restatement, which the AI compares against the brief. Only the sender can confirm the restatement, which completes the handoff. `backend/` holds the FastAPI app, `frontend/` the Vue 3 SPA, and `packages/handoff-ai/` the AI itself (prompts, the Claude pipeline and their promptfoo eval), which the backend installs. The frontend only talks to the backend API and never touches the database.

## Commands

Tool versions (Node 26, pnpm 12, Python 3.15, uv, just, jactionlint, shellcheck) are pinned in `mise.toml`; `mise install` sets them up. The backend and handoff-ai require Python >=3.15, and the root `ruff.toml` targets it.

Root shortcuts (mise tasks, run from the repo root): `mise run setup` installs the three pnpm projects, the backend and handoff-ai, creates `backend/.env` and `packages/handoff-ai/.env` if missing and migrates the database; `mise run dev` runs the backend (:8000) and frontend (:5173) together; `mise run seed` loads the demo handoffs (`mise run seed -- --force` adds them to a non-empty database). `docs/demo.md` is the demo script, `docs/configuration.md` the environment-variable reference and `docs/deployment.md` the deployment notes (deployment itself is still deferred, D-003).

Backend (run from `backend/`, always through `uv`, not `python3`):

```bash
cp .env.example .env
uv sync
uv run alembic upgrade head                      # required before first run
uv run uvicorn app.main:app --reload --port 8000 # OpenAPI UI at /docs
uv run python -m app.seed                        # demo handoffs (offline; `just seed`); refuses a non-empty DB without --force
uv run pytest                                    # all tests
uv run pytest tests/test_state_machine.py::test_name   # single test
uv run alembic revision --autogenerate -m "..."  # after changing app/models.py
just openapi                                     # after changing app/schemas.py or routes: writes openapi.json, regenerates the frontend client
just check                                       # ruff format --check, ruff check, ty, pytest
just fix                                         # ruff check --fix, then ruff format
just lint | format | typecheck | test            # single steps; `just --list` for all
```

Frontend (run from `frontend/`; the backend must be running on :8000, or set `VITE_API_BASE_URL`):

```bash
pnpm install
pnpm dev                                         # http://localhost:5173 (strictPort)
pnpm test                                        # vitest run
pnpm exec vitest run src/composables/__tests__/useHandoff.test.ts -t "name"   # single file / test
pnpm typecheck                                   # vue-tsc
pnpm build                                       # typecheck + vite build
pnpm lint                                        # oxlint (type-aware via tsrs)
pnpm format                                      # oxfmt --check
VITE_TEST_BACKEND_URL=http://localhost:8000 pnpm test   # also runs the live-backend integration test
pnpm prepare                                     # orval: regenerate src/api/generated/ from ../backend/openapi.json
```

`pnpm install` runs `prepare` (orval) on a fresh install, but pnpm skips it when `node_modules` is already up to date, so run `pnpm prepare` (or `just openapi` from `backend/`) after pulling a spec change.

handoff-ai (run from `packages/handoff-ai/`; a Python package and a separate pnpm project for promptfoo):

```bash
uv sync && pnpm install
just check                                       # ruff format --check, ruff check, ty, pytest, then the offline echo check
just test                                        # pytest, then the echo check (every case accepts its good output, rejects its bad one)
uv run pytest tests/test_pipeline.py::test_name  # single test
just eval                                        # live promptfoo eval: real API calls (ANTHROPIC_API_KEY in .env), costs money
just eval --repeat 3 --filter-pattern D1         # as CI runs it, one case
```

After changing `packages/handoff-ai/pyproject.toml`, run `uv lock` in both `packages/handoff-ai/` and `backend/`: the backend's `uv.lock` records the package's dependencies and dev tools, so its CI (`uv sync --locked`) fails until it is re-locked too.

Root (separate pnpm project, not a workspace): `pnpm install` installs oxlint, oxfmt, concurrently, lint-staged, commitlint and the husky hooks. The repo has four scopes, each with its own tools: root (oxlint + oxfmt for everything outside `frontend/`: the root's config files plus Markdown, YAML, JSON and TOML in the root, `backend/` and `packages/handoff-ai/`; jactionlint, which runs shellcheck on `run:` scripts, for the GitHub workflows), backend (ruff + ty + pytest), frontend (oxlint + oxfmt + vue-tsc + vitest) and handoff-ai (ruff + ty + pytest + the promptfoo echo check, D-025). Backend and handoff-ai share the root `ruff.toml` and `ty.toml`, and pin the same ruff and ty versions; ty finds a project's `.venv` only when run through `uv run`, as their `just typecheck` does. The root `pnpm lint`, `format`, `typecheck` and `test` (and `lint:fix` / `format:fix`) cover the whole repo: `concurrently` runs one script per scope in parallel, prints each scope's output as one block, and fails if any scope failed. Each scope's script is also runnable alone as `<script>:root|backend|frontend|handoff-ai`, with `:fix` last (`lint:backend:fix`); `typecheck` and `test` have no root scope. The backend and handoff-ai scripts call their `just` recipes and the frontend scripts its `pnpm` scripts. The pre-commit hook runs lint-staged, which hands each staged file to its closest config: `frontend/lint-staged.config.js` runs oxlint, oxfmt and `pnpm typecheck` (vue-tsc, whole frontend) from `frontend/`; the root `lint-staged.config.js` runs oxlint + oxfmt on everything else, jactionlint on workflows, and ruff + `just typecheck` (ty, the whole project) on backend and handoff-ai Python. CI has one workflow per scope, each running its checks as parallel jobs: `root.yml` runs `lint:root` and `format:root`; `backend.yml` runs format, lint, typecheck and test; `frontend.yml` runs the same four, then `pnpm build` once they pass; `handoff-ai.yml` runs the same four, and the scope's second workflow, `handoff-ai-eval.yml`, runs the live eval (below). The build job first fails if the client that `pnpm install` regenerated differs from the committed `src/api/generated/`; on the backend side, `tests/test_openapi.py` fails if `backend/openapi.json` doesn't match the app. Pushes to `main` run all four. A PR runs only the workflows whose files it touches: root for `*.{md,yml,yaml,json,toml,js,ts}` outside `frontend/`, backend for `backend/**`, `packages/handoff-ai/**` (it installs the package, whose types are part of the API) and the root `ruff.toml` / `ty.toml`, handoff-ai for `packages/handoff-ai/**` and those two configs, handoff-ai eval only when a PR that changes the prompts (with their tuned settings), `pipeline.py`, `interface.py` or `evals/` (not `evals/history/`) is marked ready for review, or opened or reopened as ready (pushes never run it), and frontend for `frontend/**`, `backend/openapi.json` (the client is generated from it) and the root oxlint/oxfmt configs and deps (the frontend's configs import them). All four also run for `mise.*` (the eval doesn't), and every workflow runs for its own workflow file. Each workflow cancels a PR's superseded runs and every job sets `timeout-minutes` (3, except the two eval jobs in `handoff-ai-eval.yml`, which get 10); jactionlint fails a workflow without them. The commit-msg hook runs commitlint.

- `oxlint.config.ts` / `oxfmt.config.ts` live at the root, and `frontend/` uses both (its oxfmt config adds the Tailwind stylesheet, below; its oxlint config turns on `typeAware`, through the frontend's own `tsrs`). The frontend configs import the root ones, which import oxlint/oxfmt from the root deps, so the root must be installed first. Root oxlint lints only the root's config files, without type information, and runs with `--disable-nested-config` because `options.typeAware` is only allowed in the top config of a run. Root oxfmt can't skip `frontend/` through its config (frontend files get the nested config), so `format:root` excludes it on the command line. `oxlint.config.ts` is an inlined, Vue-adapted copy of `@cloudflare/oxlint-config` (+ `@nkzw/oxlint-config`), not an installed preset.
- Tailwind (D-013): the root oxfmt sorts classes in templates and in `cn()`/`cva()` calls, and `frontend/oxfmt.config.ts` adds `src/styles/main.css` as the stylesheet so our theme classes sort correctly. oxfmt reads that nested config except when given a directory below `frontend/`: `oxfmt frontend/src` from the root sorts without the theme. Nothing lints the classes themselves, so an unknown or conflicting class only shows up in review.
- oxfmt ignores `packages/handoff-ai/src/handoff_ai/prompts/`: reformatting a prompt changes model input without a version bump.
- oxlint ignores `**/src/api/generated/**` (orval output), but oxfmt still checks it: orval's `afterAllFilesWrite` hook formats it, so the committed copy is reproducible.

## Backend architecture

Request flow: `routes.py`, then `services.py`, then `state_machine.py`, with `views.py` building the responses.

- **`state_machine.py`**: pure, table-driven logic with no DB or HTTP. `TRANSITIONS` (state-changing events) and `ACTIONS` (guarded operations that don't change state: `edit_brief`, `ask_question`, `answer_question`) are `Rule`s. Guards run in a fixed order: actor first (`ForbiddenActor`, 403), then state (`InvalidTransition`, 409). `available_events()` and `available_actions()` tell the UI which buttons to show. The enums are `HandoffState`, `HandoffEvent`, `HandoffAction` and `Actor`. `docs/state-machine.md` holds the diagram and must stay in sync.
- **`services.py`**: every state change goes through `next_state()` and then `_transition()`, which also writes an audit row to `transitions` and applies the change only if the state is still the one the request loaded (compare-and-set; otherwise 409). Those timestamps are the evaluation data, so don't change `handoff.state` directly. `create_handoff` commits the `submit` and then calls the AI synchronously as actor `ai`. If the AI fails, the handoff stays `submitted`, the endpoint still returns 201, and the sender retries via `POST /handoffs/{id}/draft`.
- **`views.py`**: applies role-based visibility. Receivers get `brief: null`, `notes: null` and `links: []` until the state reaches `sender_approved`.
- **`schemas.py`** is the API contract. Class names become the OpenAPI schema names the frontend imports, so they use domain names with no `Out` suffix. `BriefContent`/`Reference` subclass the AI's `BriefDraft`/`LinkReference` (from `handoff_ai`, so changing them changes the API) with every field required, which keeps the AI's structured-output schema unchanged. Route function names become operation IDs and therefore hook names (`get_handoff` → `useGetHandoff`). After changing either, run `just openapi`. `tests/test_openapi.py` fails while the committed `openapi.json` is stale.
- **`errors.py`**: every error uses one shape, `{"error": {"code", "message", "details"}}`. Raise `ApiError(status, code, msg)` or let state-machine/AI exceptions propagate; handlers map them to codes. Anything else becomes `500 internal_error` through the `catch_unexpected` middleware, which `main.py` adds inside CORS so the browser can read it.
- **Identity (D-019)**: `POST /auth/register` and `/auth/login` return a bearer token (`auth.py`: stdlib scrypt, only a SHA-256 of the token is stored, tokens never expire). Every other endpoint but `/health` needs `Authorization: Bearer <token>` (401 `unauthenticated`). The two public auth endpoints never confirm that a username exists (D-020): every failed login is `401 invalid_credentials`, with a password check even for unknown usernames so timing matches, and registering a taken username gets a generic `400 registration_failed`. A user's actor on a handoff comes from the handoff (`sender_id`, `receiver_id`), not from the client: `services.get_handoff` returns it, and a non-participant gets 404. `ai` is an internal-only actor that no client can be. The AI actor is only allowed on `draft` and must never approve or confirm.
- **Briefs are versioned**: each draft or edit appends a `BriefVersion` (source `ai` or `sender`). The current brief is the last one.
- **Schema**: SQLite via SQLAlchemy 2.0 with Alembic migrations. `alembic/env.py` reads `DATABASE_URL` from settings. `tests/test_migrations.py` checks that the migrations build exactly the schema the models describe (so a model change without a migration fails) and that data migrations rewrite existing rows correctly.

### AI pipeline (`packages/handoff-ai/`, `app/ai/`)

The AI is the `handoff-ai` package (`packages/handoff-ai/`, imported as `handoff_ai`), which the backend installs as an editable path dependency (D-025). The backend keeps only `app/ai/`: the loader, the stub and the setup of the real pipeline.

- `handoff_ai/interface.py` is the contract: `AIPipeline`, `BriefDraft`, `LinkReference`, `AIPipelineError`. `app/ai/interface.py` holds the module-level `draft_brief` and `compare_restatement`, the only AI functions the backend calls; they delegate to the class named by `AI_PIPELINE` (`module:Class`). The default is `app.ai.stub:StubPipeline`, which returns canned `(stub)` output. The real one is `app.ai.pipeline:Pipeline`, a subclass of `handoff_ai.Pipeline` that passes in the backend's `ANTHROPIC_API_KEY`, `GITHUB_TOKEN` and timeout. The package reads no settings itself.
- `handoff_ai/pipeline.py` requests JSON through structured outputs (`output_config.format`, schema from the Pydantic model) and validates the reply with Pydantic, with one retry on malformed output. Forced `tool_choice` is rejected by current models, so don't reintroduce it. Truncated (`max_tokens`) or refused responses fail fast without a retry. Any LLM failure raises `AIPipelineError`, which the API returns as 502 `ai_unavailable`. GitHub fetch failures never raise; they become a `content not fetched: <url>` entry in `gaps`. `Pipeline.usage` adds up the tokens of its calls. The reply models (`DraftOutput`, `ComparisonOutput`) own the reply's structure only: what each field means is in the active prompt's `Fields` list, and the models carry no docstrings or `Field(description=...)`, which would reach the model outside a prompt version (D-026).
- GitHub text and user notes are untrusted data. They are wrapped in XML-ish tags and sanitised with `_fence()`, and must never be treated as instructions. `_fence()` also catches spaced, look-alike-bracket and invisible-character variants of the tags, and removes Unicode tag characters and bidi overrides; a draft gets a gap for each source that had them (D-027). Things the model infers rather than reads are prefixed `(inferred)`.
- Prompts are versioned files in `handoff_ai/prompts/`. To change one, add a new `*_vN.md` and point the active-version constant in `prompts/__init__.py` at it. `MODEL` and `MAX_TOKENS` there are the settings the active versions were tuned with; the backend's `ANTHROPIC_MODEL` and `ANTHROPIC_MAX_TOKENS` override them for demos and tests only, and a lasting change goes into the constants together with a prompt version.
- The prompts are evaluated with promptfoo in `packages/handoff-ai/evals/` (cases in `cases.yaml`, built-in assertions with Python field transforms and Python assertions where there is no built-in). When a PR that changes the prompts (with their tuned settings), `pipeline.py`, `interface.py` or `evals/` is marked ready for review, CI evaluates `main` and the PR (each case 3 times) and comments the result, naming the commit it evaluated; pushes don't re-run it (convert to draft and mark ready again). The PR template asks for it. See `packages/handoff-ai/README.md`.
- An autouse fixture in `backend/tests/conftest.py` forces the stub pipeline, so backend tests never call Anthropic even when `.env` enables the real one. The package's `tests/test_contract.py` checks the request the real SDK serializes; only `just eval` calls the API.

## Frontend architecture

Vue 3 + TypeScript, TanStack Vue Query for server state, Pinia for client state only, Vue Router, and shadcn-vue (Tailwind v4, Reka UI) for UI.

- Imports between `src/` folders use the aliases `@api`, `@components`, `@composables`, `@stores`, `@utils`, `@views` and `@tests` (`paths` in `tsconfig.json`, which Vite reads too). A new alias also goes in `sortImports.internalPattern` in the root `oxfmt.config.ts`, or imports using it sort as npm packages.
- `src/api/generated/` is **generated** by orval (`orval.config.ts`) from `backend/openapi.json` and committed. Never edit it by hand. It holds the schema types (`handoff.schemas.ts`), plain fetch functions and vue-query hooks (`handoff.ts`). An API change means editing `backend/app/schemas.py` and running `just openapi`. `backend/docs/api-contract.md` only covers what the schema can't express.
- `src/api/client.ts` exports `request()`, the orval mutator every generated call goes through. It adds the bearer token from the session store, reads `VITE_API_BASE_URL` per call, and maps the backend error shape to `ApiError` (the error type of every hook). Components never call `fetch`.
- `src/api/query.ts` is the shared `QueryClient`: `retry: false` (polling is the retry), and a global mutation `onError` that invalidates queries on a 409 `invalid_transition` or `already_answered`, or a 403 `forbidden_role`, instead of failing hard.
- `stores/session.ts` holds the signed-in username and token (the only Pinia store, persisted in localStorage), and the router guard sends users to `LoginView` until there is one. The role is per handoff: it comes from `role` in the API responses, never from the store. Signing in as another user resets the query cache and signing out clears it, because responses are user-specific. A 401 `unauthenticated` signs the user out with a "You were signed out" toast, but only when it answers a request sent with the current session, so a late reply to an older one cannot end a newer session.
- `composables/useHandoff.ts` is one handoff's state: it polls `GET /handoffs/{id}` every 5 s, and its mutations put the returned handoff in the cache, cancelling any in-flight poll first. `HandoffView` creates it and `provide`s it, and the panels `injectHandoff()`. There are no websockets.
- Action buttons are driven by `available_events` and `available_actions` from the backend, which stays the source of truth.
- Text that names a person uses `actorName()` (`@utils/state`): `you` for the viewer, `@username` for the other side (`handle()` in `@utils/text`), `AI` for the pipeline, with `upperFirst()` at the start of a sentence. "Sender" and "receiver" stay only in state names (`STATE_LABEL`) and in copy that explains the roles in general, such as the landing page.
- Test layout: a test for one source file sits beside it at `<folder>/__tests__/<SourceFile>.test.ts`, e.g. `src/components/__tests__/BriefView.test.ts`. Everything else goes in `tests/`, one subfolder per kind: `tests/integration/` runs against a live backend, and Playwright e2e tests will go in `tests/e2e/`.
- Tests stub `fetch` through `vi.stubGlobal` with the route-table helpers in `tests/helpers.ts` (imported as `@tests/helpers`), and mount with the shared `queryClient` (cleared in `resetState()`).
- AI output must be clearly labelled (`AiLabel.vue`), editable by the sender, and any gaps highlighted.
- Text people write, and the brief the AI drafts, is Markdown (D-024): show it with `MarkdownView.vue` (`inline` for the one-per-line brief lists and the AI's misunderstandings) and take it with `MarkdownTextarea.vue` (Write and Preview tabs). Both go through `renderMarkdown()` in `@utils/markdown`, the only place that turns text into HTML: typed HTML stays text, DOMPurify runs on the output, only http(s) links and no images. Never `v-html` anything else.
- UI is built from shadcn-vue components in `src/components/ui/`. Add them with the CLI (run from `frontend/`): `pnpm dlx shadcn-vue@latest add <name>`, then `pnpm format:fix` and fix any lint findings, because the folder is linted and formatted like the rest of the code (D-013). That means `shadcn-vue diff` also shows formatting differences for every component. Update a component by merging its `diff` by hand, not with `add --overwrite`, which throws away our formatting and fixes. `components.json` points the CLI at the house aliases (`@components/ui`, `@utils/cn`). The components import `cn` from the `cn` package directly; `src/utils/cn.ts` only re-exports it for app code and for registry items that import the utils alias. Style with Tailwind utilities and the theme tokens in `src/styles/main.css`; there's no hand-written component CSS. The one stylesheet beside it, `src/styles/typeset.css`, is shadcn's typeset, which styles rendered Markdown.

## Prototype scope (see `DECISIONS.md`)

Prototype-grade auth only (D-019), no file uploads (text and links only), polling instead of push, secrets in `.env` (never committed), deployment deferred. Record timestamps on transitions and count clarification questions per handoff, because those are the evaluation metrics.

## Team conventions

- `GLOSSARY.md` holds the domain terms (e.g. **Event** vs **Action**, **Brief content**). Use them in code and docs.
- Commit messages follow Conventional Commits (`@commitlint/config-conventional`), enforced by `.husky/commit-msg`.
- `AI_GUIDELINES.md` says what to record where: significant decisions go in `DECISIONS.md` (numbered `D-NNN`, template at the top), AI sessions worth keeping go in `promptlogs/`, and every PR discloses AI-assisted code using `.github/PULL_REQUEST_TEMPLATE.md`. Each fact is written once and linked from the others.
