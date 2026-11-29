# Decisions Log

## 2026-09-21 — Initial code steward

**What:** tmp54 is the initial code steward for the team.
**Why:** try try see

## 2026-11-22 — Prototype software stack

**What:** Vue 3 (Vite, TypeScript, Pinia, Vue Router) frontend; Python FastAPI backend with Pydantic; SQLite via SQLAlchemy and Alembic; Anthropic SDK for the AI pipeline; `uv`, pytest and Vitest for tooling and tests.
**Why:** Python suits the LLM work, FastAPI generates an OpenAPI spec that keeps the frontend and backend contract in sync, and SQLite needs no separate server. The frontend never accesses the database directly; it only calls the backend API.
**AI involvement:** Claude suggested this stack and the gaps it did not cover. The team reviewed and accepted it.

## 2026-11-22 — Prototype scope: identity, notification, files, config, deployment

**What:**

- Identity: users pick a role (sender or receiver). No real authentication.
- Notification: the frontend polls for handoff status. No websockets.
- File uploads: skipped. The prototype is text-first.
- Secrets and config: `.env`, never committed.
- Evaluation data: log timestamps and clarification-question counts from the start.
- Deployment: deferred. Local app first.
  **Why:** Keeps the prototype small while still supporting the evaluation metrics (time to understand, number of clarification questions) in the Week 11-13 plan.
  **AI involvement:** Claude proposed the options; the team chose them.

## 2026-11-22 — GitHub integration: fetch PR/issue content

**What:** The backend fetches PR and issue title, description and comments through the GitHub REST API using a read-only token in `.env`, and feeds that text to the AI pipeline. Diffs are truncated or limited to file names. If a fetch fails, the link is stored as a plain reference and listed as a gap ("content not fetched"). Fetched text is treated as data to summarize, never as instructions to the AI.
**Why:** The AI drafts a more accurate brief from the real PR/issue content and the sender has less to explain, at the cost of one extra backend function. Storing links only would leave the AI with less context; reading full diffs is more work than the prototype needs.
**AI involvement:** Claude explained the options and recommended this one; the team accepted it.

## 2026-11-29 — Structured outputs for AI pipeline responses

**Title:** Use structured outputs instead of a forced tool call for the AI pipeline
**Context:** The pipeline originally forced a single tool call (`tool_choice` of type `tool`) to get schema-valid JSON for the brief and the restatement check. `claude-sonnet-5-5` rejects forced tool choice with a 400, so every real draft failed with `ai_unavailable`. This was not caught earlier because all AI tests mocked the LLM.
**Decision:** Request JSON through `output_config.format` (JSON schema generated from the existing Pydantic models) and validate the text reply with Pydantic. Keep the one-retry behavior. Force the stub pipeline in tests so they never call the live API.
**Status:** Accepted, pending PR review. The author ran the full flow manually and it worked; AI usage is recorded in `promptlogs/session-001.md`.
**Consequence:** The pipeline works with `claude-sonnet-5-5` and avoids tool definitions we did not need. Behavior still depends on the model supporting structured outputs, so changing `ANTHROPIC_MODEL` should be tested with a real call. Prompt files changed wording only. Mocked tests cannot catch API-shape problems like this one, so a real-API check stays a manual step.

## 2026-11-29 - code steward rotation

**What:** currychang13 is the code steward for the team.
**Why:** regular change

## 2026-11-30 — Fix the D1 check, not the prompt, after the first live prompt run

**Title:** Relax the D1 gap-count check instead of changing `draft_brief_v2`
**Context:** The first live run of the prompt test suite (PR #24) passed 9 of 10 cases. D1 (`D1_typical_complete_notes`) failed only the check `max_items gaps 4`: the model returned 5 gaps. The 5 gaps were reasonable questions (who in DevOps was asked for the S3 bucket name, which PR holds the endpoint, how pagination should work, where the API docs live, whether a non-production bucket exists). The limit of 4 was a number we picked without evidence.
**Decision:** Led by mace6728. Change the check, keep the prompt at v2. In `prompt_cases.json`, D1's limit became 8 (a sanity bound only), plus a check that fails if a gap asks why the BOM / UTF-8 choice was made, because the notes already state the reason. Rejected: adding `draft_brief_v3.md` that caps or ranks gaps, because that would tune the model to a threshold we made up and could hide useful questions.
**Status:** Accepted, pending review of PR #24. The re-run passed 10 of 10 (`backend/tests/ai/results/20261129T162625Z_draft_brief_v2_compare_restatement_v2.json`).
**Consequence:** The suite now has one recorded failure, fix and re-run, but the fix changed the test, not the prompt, so it shows our first expectation was wrong, not that the prompt improved. Each case ran once per version and only `claude-sonnet-5-5` was tried, so variance is not measured. If a later run shows gaps that really are too many or too vague for a receiver, revisit with a v3 prompt and user feedback.
**AI involvement:** Claude Code proposed the cases and both options (fix the check, or change the prompt) and recommended against the v3 change. The author made the choice. Log: `promptlogs/session-002.md`.

## 2026-11-30 — Code steward rotation

**What:** mace6728 is the code steward for the team. currychang13 handed the role over.
**Why:** Rotation. DECISIONS.md so far records only tmp54 and currychang13 as stewards, and CP2 requires every member to be steward at least once.
**Steward log (mace6728):**

- PR #10 (AI guidelines): [comment](https://github.com/tmp54/slop-ass-ai-repo/pull/10#issuecomment-7258616943). Asked whether the new Title / Context / Decision / Status / Consequence rule should be applied to the older DECISIONS entries, because the guideline and the log contradict each other.
- PR #11 (eval plan): [review comment](https://github.com/tmp54/slop-ass-ai-repo/pull/11#pullrequestreview-6103954046). The success definition should name the metrics we log (time to understand, clarification-question count) and the branch should be rebased after #10 so the diff shows only the eval plan. These two should be addressed before merge; the rest are suggestions.
- Both are comments, not approvals yet. An approval will be recorded here once the author answers.
