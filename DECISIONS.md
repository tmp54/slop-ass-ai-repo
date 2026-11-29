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

## 2026-11-30 — OpenAPI spec as the API contract, with orval and vue-query

**What:** FastAPI's OpenAPI spec is committed as `backend/openapi.json` and is the single source of truth for the data shapes the API exchanges. orval generates typed `@tanstack/vue-query` hooks from it into `frontend/src/api/generated/`, and that output is committed too. vue-query owns all server state, and Pinia keeps client state only (the chosen role). The frontend polls the handoff detail directly, so the `/status` endpoint is removed. The backend schemas are renamed and tightened so the spec carries the API's names and types: no `Out` suffix, `HandoffState`/`HandoffEvent`/`HandoffAction` enums, required brief-content fields, and `available_actions` split out of `available_events`.
**Why:** The hand-written `frontend/src/api/types.ts` drifted from the backend. Generating hooks rather than just types also removes the hand-written client methods, the polling timer and the store caches. Both generated files are committed so that frontend CI and `vue-tsc` work without Python, contract changes show up as reviewable diffs, and CI can fail on drift. The alternatives were openapi-typescript (types only, keeping the Pinia stores) and hey-api; the team chose orval for its vue-query integration. `BriefDraft`/`LinkReference` in `app/ai/` keep their names because renaming them changes the structured-output schema the model receives.
**AI involvement:** Claude compared the generators and walked the design tree with the team; the team made each decision.
