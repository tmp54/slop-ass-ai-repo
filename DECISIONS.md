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

## 2026-11-29 — Preserve the first answer to each question

**Title:** Make question answers write-once
**Context:** A repeated answer could overwrite the original clarification and timestamp. The requested fix permits rejecting duplicates or retaining answer versions.
**Decision:** Reject duplicate answers with HTTP 409 using a conditional database update.
**Status:** Implemented in PR #27; pending merge.
**Consequence:** The original answer and timestamp are preserved without a schema migration. Corrections require a future editing or versioning workflow.
**AI involvement:** Codex (GPT-6) proposed and implemented this approach and regression tests.

## 2026-11-29 — Derive question status from the answer

**Title:** Derive Answered/Unanswered status from answer nullability
**Context:** The UI did not prominently distinguish questions with answers from those awaiting answers.
**Decision:** Derive the Answered/Unanswered badge from answer nullability.
**Status:** Implemented in PR #27; pending merge.
**Consequence:** No second persisted status can drift from the answer. Existing non-null blank answers are still considered answered; historical data cleanup is outside this change.
**AI involvement:** Codex (GPT-6) implemented the badges and component tests.
