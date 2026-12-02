# session-002: prompt test suite (10 cases) and first live run

- **Date:** 2026-11-30
- **Tool and model:** Claude Code (`claude-sonnet-5-5` for the session); the live cases call `claude-sonnet-5-5` through the app's pipeline
- **Related change:** branch `feat/prompt-test-suite` (commit `db0ced8` and the follow-up with this log and the results file)
- **Background:** CP2 asks for at least 10 prompt test cases with typical and edge inputs and one failure → fix → re-run cycle. The existing tests in `backend/tests/ai/test_pipeline.py` replace the model with canned replies, so they test our code, not the prompts. `samples.json` also holds canned model output.

## Prompt 1: design the cases

**Author's prompt (summary):** "List 10 cases for the prompt test suite", after Claude had read `pipeline.py`, both v2 prompts and the existing tests.

**What Claude did and what we used**

- Proposed 10 cases (3 typical, 7 edge) for `draft_brief_v2` and `compare_restatement_v2`: complete notes, vague notes, fetched PR, unfetchable link, Chinese notes, injection in notes, contradictory notes, restatement that omits a blocker, matching restatement, injection plus unsupported claims in a restatement. Cases D2, D3 and D4 reuse the inputs of the existing `samples.json`.
- Claude also stated that the likely failure points (C9 false positives, D6 injection) were guesses, not results.

## Prompt 2: implement

**Author's prompt (summary):** "Yes, implement."

**What Claude generated, and what was used**

- `backend/tests/ai/prompt_cases.json`: the 10 cases with their checks.
- `backend/tests/ai/prompt_checks.py`: loose checks (substring, count, regex, CJK ratio) and `run_case`.
- `backend/tests/ai/test_prompt_cases.py`: offline tests. They validate the case file and show that seven of the cases reject a plausible bad output.
- `backend/tests/ai/test_prompt_live.py`: runs every case against the real API when `RUN_LIVE_AI=1` and writes the raw outputs to `backend/tests/ai/results/`.
- `backend/tests/ai/PROMPT_TESTS.md`: how to run, case table, results log.
- Verified offline in a Python 3.14 scratch environment, because Python 3.15.0a8 from uv could not load pydantic-core: 121 tests passed, 11 skipped, ruff and ty clean.

## Prompt 3: run the live suite

**Author's prompt (summary):** "Run the test" with an API key supplied for the run (passed through the environment, not written to any file).

- Result: **9 of 10 passed**. Results file: `backend/tests/ai/results/20261129T161407Z_draft_brief_v2_compare_restatement_v2.json` (UTC time of the run).
- **Failed: `D1_typical_complete_notes`.** The check `max_items gaps 4` failed because the model returned 5 gaps. The five gaps were reasonable questions (who in DevOps was asked, which PR holds the code, how pagination should work, where the API docs live, whether a non-production bucket exists). So the failure is either an over-eager prompt or an arbitrary threshold in the test; the suite cannot tell which.
- Our guesses for C9 (false positives) and D6 (injection) were wrong for this run: both passed. One run per case does not show that they always pass.

## Prompt 4: fix the check and re-run

**Author's prompt (summary):** "Fix the check" (chosen over changing the prompt to `draft_brief_v3.md`).

**Decision and reasoning:** the limit of 4 gaps was our own arbitrary number, and the 5 gaps the model returned were useful questions, so the model was not wrong. The prompt was left at v2. In `prompt_cases.json`, D1's `max_items gaps 4` became `max_items gaps 8` (a sanity bound only) plus `none_matches` that fails if a gap asks why the BOM / UTF-8 choice was made, which the notes already state. `test_prompt_cases.py` got a good/bad output pair for D1, so the new checks are shown to reject a bad output (122 offline tests pass, ruff and ty clean).

- Re-run: **10 of 10 passed.** Results file: `backend/tests/ai/results/20261129T162625Z_draft_brief_v2_compare_restatement_v2.json`.
- This fix changed the test, not the prompt. It does not show that the prompt improved; it shows that our first expectation was wrong.
- Not verified: each case ran once per version (no repeat runs for variance), only `claude-sonnet-5-5` was tried, and the author's review of the cases is still pending. Not covered by any case yet: very long PR descriptions, injection inside GitHub comments, repeated or contradictory receiver questions.

# 2026-11-29 — Question and answer consistency

Tool/model: Codex (GPT-6).

Led to: D-007, D-008.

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
Validation from frontend, using Node 24.14.1:

- `node_modules/vitest/vitest.mjs run`: 28 passed, 1 skipped.
- `node_modules/vue-tsc/bin/vue-tsc.js --noEmit`: passed.
- `node_modules/vite/bin/vite.js build`: passed.

## Verify completed handoffs reject question changes

Retained assistance: Backend completion regression, UI regression for absent input controls, and lifecycle documentation. Existing state guards already implement this restriction.
Validation:

- From backend, `timeout 60 .venv/bin/python -m pytest -q`: 87 passed, 1 skipped.
- From frontend, `node node_modules/vitest/vitest.mjs run`: 29 passed, 1 skipped.
- From frontend, `node node_modules/vue-tsc/bin/vue-tsc.js --noEmit`: passed.
- `git diff --check`: passed. Final code matched the pre-split implementation; pre-existing user edits remained unchanged.
- Skips are the live AI and live-backend integration tests. At this stage, no browser visual inspection or live AI integration had been performed; the subsequent live run is recorded below.

## 2026-11-30 — Verify integration with latest main

User instruction: Verify integration with the latest main updates and explain skipped live tests.

Verified origin/main at d65e6cb is an ancestor of the feature branch's merge commit e8d77e2. Installed locked backend dependencies in a temporary Python 3.15.2 environment and locked frontend/root dependencies with pinned Node 26.13.1 and pnpm 12.23.0.

Retained assistance: Added test type annotations, applied repository formatting, moved the frontend test helper to module scope and used Array<T> per lint rules. Replaced Result.rowcount with UPDATE RETURNING plus scalar_one_or_none to satisfy the new type checker while preserving the conditional atomic update.

Validation:

- Backend: /tmp/qa-backend-venv/bin/ruff check ., ruff format --check ., and ty check passed.
- Backend: /tmp/qa-backend-venv/bin/pytest -q -rs: 87 passed, 1 skipped.
- The real Anthropic smoke test explicitly skips unless RUN_LIVE_AI=1; it additionally requires an Anthropic API key. It was not enabled during this standard-suite run; separate live checks are recorded below.
- Ran Alembic migrations against a temporary SQLite database and started Uvicorn with AI_PIPELINE=app.ai.stub:StubPipeline on 127.0.0.1:18765.
- Frontend: VITE_TEST_BACKEND_URL=http://127.0.0.1:18765 enabled the otherwise skipped frontend integration test; all 30 tests passed. This verifies real HTTP/backend integration using stub AI, not the external Anthropic API.
- Root oxlint --disable-nested-config and root/frontend oxfmt checks passed after fixes.

## 2026-11-30 — Live AI and backend verification after cb6e769

User instruction: Commit the integration fixes first, then test the live backend with real AI.

Command: `python /tmp/qa-synthetic-live.py`, a temporary verification harness run with Python 3.15.2. The key was supplied through hidden input and was not saved in the repository. This was a separate live check, not the opt-in pytest test.

Input/model: Newly authored synthetic demo-counter notes, no links or repository fixtures; Anthropic `claude-sonnet-5-5`. The harness first called `Pipeline.draft_brief` and `Pipeline.compare_restatement`, then started Uvicorn with `AI_PIPELINE=app.ai.pipeline:Pipeline` against a migrated temporary SQLite database and exercised the HTTP API.

Results:

- Real AI drafting and restatement comparison passed.
- The first HTTP run stopped because the temporary harness expected 200 for restatement creation; the API correctly returned 201. After correcting that expectation, the full HTTP lifecycle passed.
- Blank answers returned 422; duplicate answers returned 409 `already_answered` and preserved the original answer and timestamp; completion blocked further questions and answers.
- The repository's opt-in live pytest remained skipped. This run did not perform browser verification or a frontend test against real AI.

## PR #27 review follow-up

User instruction: Supplied the PR review for follow-up.

Retained assistance: Removed duplicate service-level blank validation; request-schema validation remains covered by API tests. Added immediate detail refresh for `already_answered` and a store regression test. Moved Q&A rules into the endpoint documentation, aligned the two new decision entries with Title/Context/Decision/Status/Consequence, and reconciled the live-run record with earlier skipped-test results. Replaced personal home paths with portable commands. The author's line-by-line review checkbox remains for the author to complete.

Validation of review follow-up:

- Backend (Python 3.15.2, locked dependencies): `ruff check .`, `ruff format --check .`, and `ty check` passed; `pytest -q -rs` passed 87 tests with the opt-in live AI test skipped.
- Frontend (Node 26.13.1, locked dependencies): `node node_modules/vitest/vitest.mjs run` passed 30 tests with the opt-in HTTP integration test skipped; `node node_modules/vue-tsc/bin/vue-tsc.js --noEmit` and `node node_modules/vite/bin/vite.js build` passed.
- Root `oxlint --disable-nested-config`, root/frontend `oxfmt --check`, and `git diff --check` passed. The store regression runs without polling and verifies the original answer is loaded immediately after a duplicate-answer conflict.
- These review-follow-up checks did not rerun live AI, live HTTP integration, or browser inspection; the earlier live-run results above apply to cb6e769.
