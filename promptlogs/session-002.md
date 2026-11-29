# 2026-11-29 — Question and answer consistency

Tool/model: Codex (GPT-6).

User instruction: Fix question/answer inconsistencies by rejecting duplicate answers, displaying answered status, preventing questions after completion, and requiring non-blank answers. Subsequently requested four atomic commits.

Human modifications: none recorded; human review pending.

## Reject blank question answers

Retained assistance: Request and service validation, regression tests for empty and whitespace-only answers, and API documentation.
Validation: From backend, `timeout 60 .venv/bin/python -m pytest -q`: 84 passed, 1 skipped. Initial invocation from repository root failed to locate the migration configuration; rerunning from backend passed. `git diff --check` passed.

## Prevent overwriting question answers

Retained assistance: Atomic conditional update, duplicate-answer regression tests, API documentation, and design rationale.
Validation: From backend, `timeout 60 .venv/bin/python -m pytest -q`: 86 passed, 1 skipped. `git diff --check` passed.

## Display explicit question answer status

Retained assistance: Status badges, null-based answer rendering, component tests for status and blank/nonblank submission, and related documentation.
Validation from frontend, using `/home/currychang/.nvm/versions/node/v24.14.1/bin/node`:

- `node_modules/vitest/vitest.mjs run`: 28 passed, 1 skipped.
- `node_modules/vue-tsc/bin/vue-tsc.js --noEmit`: passed.
- `node_modules/vite/bin/vite.js build`: passed.

## Verify completed handoffs reject question changes

Retained assistance: Backend completion regression, UI regression for absent input controls, and lifecycle documentation. Existing state guards already implement this restriction.
Validation:

- From backend, `timeout 60 .venv/bin/python -m pytest -q`: 87 passed, 1 skipped.
- From frontend, `/home/currychang/.nvm/versions/node/v24.14.1/bin/node node_modules/vitest/vitest.mjs run`: 29 passed, 1 skipped.
- From frontend, `/home/currychang/.nvm/versions/node/v24.14.1/bin/node node_modules/vue-tsc/bin/vue-tsc.js --noEmit`: passed.
- `git diff --check`: passed. Final code matched the pre-split implementation; pre-existing user edits remained unchanged.
- Skips are the live AI and live-backend integration tests. No browser visual inspection or live AI integration was performed.

## 2026-11-30 — Verify integration with latest main

User instruction: Verify integration with the latest main updates and explain skipped live tests.

Verified origin/main at d65e6cb is an ancestor of the feature branch's merge commit e8d77e2. Installed locked backend dependencies in a temporary Python 3.15.2 environment and locked frontend/root dependencies with pinned Node 26.13.1 and pnpm 12.23.0.

Retained assistance: Added test type annotations, applied repository formatting, moved the frontend test helper to module scope and used Array<T> per lint rules. Replaced Result.rowcount with UPDATE RETURNING plus scalar_one_or_none to satisfy the new type checker while preserving the conditional atomic update.

Validation:

- Backend: /tmp/qa-backend-venv/bin/ruff check ., ruff format --check ., and ty check passed.
- Backend: /tmp/qa-backend-venv/bin/pytest -q -rs: 87 passed, 1 skipped.
- The real Anthropic smoke test explicitly skips unless RUN_LIVE_AI=1; it additionally requires an Anthropic API key. It was not enabled.
- Ran Alembic migrations against a temporary SQLite database and started Uvicorn with AI_PIPELINE=app.ai.stub:StubPipeline on 127.0.0.1:18765.
- Frontend: VITE_TEST_BACKEND_URL=http://127.0.0.1:18765 enabled the otherwise skipped frontend integration test; all 30 tests passed. This verifies real HTTP/backend integration using stub AI, not the external Anthropic API.
- Root oxlint --disable-nested-config and root/frontend oxfmt checks passed after fixes.
