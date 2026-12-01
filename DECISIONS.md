# Decisions Log

Every significant decision gets an entry, whether or not AI was involved; `AI_GUIDELINES.md` defines significant. Add entries at the bottom with the next ID.

An entry reaches `main` only when its PR merges, so every entry here is accepted; a proposed decision is discussed in its PR. When a decision changes, add a new entry whose Context names the one it replaces, and add `**Superseded by:** D-NNN` under the old entry's heading. That line is the only change an entry gets after merge.

## Entry template

```markdown
## D-NNN — YYYY-MM-DD — <decision>

**Decided by:** <names>
**Context:** The problem and the constraints that matter.
**Options considered:**

1. **<Option A>**: + <advantage> / − <disadvantage>
2. **<Option B>**: + … / − …
3. **Do nothing or defer**: + … / − …

**Decision:** The option chosen.
**Why:** The trade-off that settled it: which disadvantage we accept, and why it matters less here.
**AI involvement:** <level>, <tool and model>. What the AI produced or recommended, and why we chose differently if we did.
**Evidence:** Prompt log, PR or experiment, or "none".
**Consequences:** What this commits us to, and what would make us reopen it.
```

AI involvement levels (use the highest that applies):

| Level       | Meaning                                                                  |
| ----------- | ------------------------------------------------------------------------ |
| None        | No AI used                                                               |
| Explained   | AI explained concepts; humans came up with the options                   |
| Options     | AI listed options and trade-offs; humans compared them and chose         |
| Recommended | AI recommended one option; humans accepted it or overrode it (say which) |
| Generated   | AI wrote the result; humans reviewed and edited it                       |

## D-001 — 2026-09-21 — Initial code steward

**What:** tmp54 is the initial code steward for the team.
**Why:** try try see

## D-002 — 2026-11-22 — Prototype software stack

**What:** Vue 3 (Vite, TypeScript, Pinia, Vue Router) frontend; Python FastAPI backend with Pydantic; SQLite via SQLAlchemy and Alembic; Anthropic SDK for the AI pipeline; `uv`, pytest and Vitest for tooling and tests.
**Why:** Python suits the LLM work, FastAPI generates an OpenAPI spec that keeps the frontend and backend contract in sync, and SQLite needs no separate server. The frontend never accesses the database directly; it only calls the backend API.
**AI involvement:** Claude suggested this stack and the gaps it did not cover. The team reviewed and accepted it.

## D-003 — 2026-11-22 — Prototype scope: identity, notification, files, config, deployment

**What:**

- Identity: users pick a role (sender or receiver). No real authentication.
- Notification: the frontend polls for handoff status. No websockets.
- File uploads: skipped. The prototype is text-first.
- Secrets and config: `.env`, never committed.
- Evaluation data: log timestamps and clarification-question counts from the start.
- Deployment: deferred. Local app first.
  **Why:** Keeps the prototype small while still supporting the evaluation metrics (time to understand, number of clarification questions) in the Week 11-13 plan.
  **AI involvement:** Claude proposed the options; the team chose them.

## D-004 — 2026-11-22 — GitHub integration: fetch PR/issue content

**What:** The backend fetches PR and issue title, description and comments through the GitHub REST API using a read-only token in `.env`, and feeds that text to the AI pipeline. Diffs are truncated or limited to file names. If a fetch fails, the link is stored as a plain reference and listed as a gap ("content not fetched"). Fetched text is treated as data to summarize, never as instructions to the AI.
**Why:** The AI drafts a more accurate brief from the real PR/issue content and the sender has less to explain, at the cost of one extra backend function. Storing links only would leave the AI with less context; reading full diffs is more work than the prototype needs.
**AI involvement:** Claude explained the options and recommended this one; the team accepted it.

## D-005 — 2026-11-29 — Structured outputs for AI pipeline responses

**Title:** Use structured outputs instead of a forced tool call for the AI pipeline
**Context:** The pipeline originally forced a single tool call (`tool_choice` of type `tool`) to get schema-valid JSON for the brief and the restatement check. `claude-sonnet-5-5` rejects forced tool choice with a 400, so every real draft failed with `ai_unavailable`. This was not caught earlier because all AI tests mocked the LLM.
**Options considered:**

1. **Structured outputs (`output_config.format`)**: + the schema comes from the existing Pydantic models and no tool definitions are needed / − only works on models that support structured outputs

<!-- TODO: add the other two fixes Claude proposed in promptlogs/session-001.md, with their trade-offs. -->

**Decision:** Request JSON through `output_config.format` (JSON schema generated from the existing Pydantic models) and validate the text reply with Pydantic. Keep the one-retry behavior. Force the stub pipeline in tests so they never call the live API.
**Decided by:** Alvin Chen
**AI involvement:** Options, Claude Code (`claude-sonnet-5-5`). Claude diagnosed the 400 and proposed three fixes; the author chose structured outputs.
**Evidence:** `promptlogs/session-001.md`
**Consequence:** The pipeline works with `claude-sonnet-5-5` and avoids tool definitions we did not need. Behavior still depends on the model supporting structured outputs, so changing `ANTHROPIC_MODEL` should be tested with a real call. Prompt files changed wording only. Mocked tests cannot catch API-shape problems like this one, so a real-API check stays a manual step.

## D-006 — 2026-11-29 — Code steward rotation

**What:** currychang13 is the code steward for the team.
**Why:** regular change

## D-007 — 2026-11-29 — Preserve the first answer to each question

**Title:** Make question answers write-once
**Context:** A repeated answer could overwrite the original clarification and timestamp. The requested fix permits rejecting duplicates or retaining answer versions.
**Decision:** Reject duplicate answers with HTTP 409 using a conditional database update.
**Consequence:** The original answer and timestamp are preserved without a schema migration. Corrections require a future editing or versioning workflow.
**AI involvement:** Codex (GPT-6) proposed and implemented this approach and regression tests.
**Evidence:** PR #27, `promptlogs/session-002.md`

## D-008 — 2026-11-29 — Derive question status from the answer

**Title:** Derive Answered/Unanswered status from answer nullability
**Context:** The UI did not prominently distinguish questions with answers from those awaiting answers.
**Decision:** Derive the Answered/Unanswered badge from answer nullability.
**Consequence:** No second persisted status can drift from the answer. Existing non-null blank answers are still considered answered; historical data cleanup is outside this change.
**AI involvement:** Codex (GPT-6) implemented the badges and component tests.
**Evidence:** PR #27, `promptlogs/session-002.md`

## D-009 — 2026-11-30 — OpenAPI spec as the API contract, with orval and vue-query

**Decided by:** tmp54
**Context:** The frontend's API types (`frontend/src/api/types.ts`) were hand-written from `backend/docs/api-contract.md` and drifted from the backend schemas. The client methods, the polling timer and the store caches for server state were hand-written too. FastAPI already generates an OpenAPI spec, which D-002 gave as a reason for choosing it.
**Options considered:**

1. **orval, generating `@tanstack/vue-query` hooks**: + replaces the types, the client methods, the polling timer and the store caches with generated code / − adds orval and vue-query, and the Pinia handoff store and its tests are rewritten
2. **openapi-typescript** (Claude's recommendation): + generates types only, so the Pinia stores stay and the change is small / − the client methods, polling and caches stay hand-written
3. **Do nothing**: + no new tooling / − `types.ts` keeps drifting, and the mismatches show up only at runtime

**Decision:** Commit FastAPI's spec as `backend/openapi.json`, the single source of truth for the data shapes the API exchanges. orval generates typed vue-query hooks from it into `frontend/src/api/generated/`, and that output is committed too. vue-query owns all server state, and Pinia keeps client state only (the chosen role). The frontend polls the handoff detail directly, so the `/status` endpoint is removed. The backend schemas are renamed and tightened so the spec carries the API's names and types: no `Out` suffix, `HandoffState`/`HandoffEvent`/`HandoffAction` enums, required brief-content fields, and `available_actions` split out of `available_events`. `BriefDraft`/`LinkReference` in `app/ai/` keep their names, because renaming them changes the structured-output schema the model receives.
**Why:** Pinia should own only client state, so server state belongs in vue-query, and generating the hooks replaces the hand-written client methods, polling timer and store caches as well as the types. We accept the larger rewrite that needs over generating types only. We also accept committing generated files: frontend CI and `vue-tsc` then work without Python, contract changes show up as reviewable diffs, and CI can fail on drift.
**AI involvement:** Recommended, Claude Code (`claude-opus-5-5`). Claude recommended openapi-typescript; tmp54 overrode it and chose orval with vue-query, for the reason under **Why**. The other points where tmp54 went against Claude's recommendations are listed in the prompt log.
**Evidence:** PR #25, `promptlogs/session-003.md`
**Consequences:** Every API change edits `backend/app/schemas.py` and runs `just openapi`. `tests/test_openapi.py` fails while `openapi.json` is stale, and the frontend build job fails while the generated client is. Clients of the old API break: `GET /handoffs/{id}/status` is gone, `available_events` no longer lists actions, and `PUT /handoffs/{id}/brief` requires every brief-content section. Reopen if orval's output or its vue-query integration stops fitting how the frontend manages server state.

## D-010 — 2026-11-29 — Supplementary code steward record for D-005

**Context:** This entry supplements D-005 by recording the code steward at the time of that decision.
**What:** alviningithub was the code steward for the team.
**Why:** Record the historical rotation associated with D-005; this is not a new rotation after D-008.

## D-011 — 2026-11-30 — Code steward rotation

**What:** mace6728 is the code steward for the team.
**Why:** regular change

## D-012 — 2026-11-30 — Walking-skeleton scope

**Decision:** Focus on integrating and verifying the existing sender-to-receiver handoff workflow; defer authentication, notifications, deployment, and answer versioning so the session stays focused on one complete path.
