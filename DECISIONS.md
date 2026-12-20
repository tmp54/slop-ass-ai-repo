# Decisions Log

Every significant decision gets an entry, whether or not AI was involved; `AI_GUIDELINES.md` defines significant. Add entries at the bottom with the next ID. An ID is taken when its entry is written and is never reused, so a gap in the numbers means the entry is in a PR that has not merged (or was closed). Do not fill a gap, and check open PRs for the next free ID before taking one.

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

## 2026-11-30 — Fix the D1 check, not the prompt, after the first live prompt run

**Superseded by:** D-021

**Title:** Relax the D1 gap-count check instead of changing `draft_brief_v2`
**Context:** The first live run of the prompt test suite (PR #24) passed 9 of 10 cases. D1 (`D1_typical_complete_notes`) failed only the check `max_items gaps 4`: the model returned 5 gaps. The 5 gaps were reasonable questions (who in DevOps was asked for the S3 bucket name, which PR holds the endpoint, how pagination should work, where the API docs live, whether a non-production bucket exists). The limit of 4 was a number we picked without evidence.
**Decision:** Led by mace6728. Change the check, keep the prompt at v2. In `prompt_cases.json`, D1's limit became 8 (a sanity bound only), plus a check that fails if a gap asks why the BOM / UTF-8 choice was made, because the notes already state the reason. Rejected: adding `draft_brief_v3.md` that caps or ranks gaps, because that would tune the model to a threshold we made up and could hide useful questions.
**Status:** Accepted, pending review of PR #24. The re-run passed 10 of 10 (`packages/handoff-ai/evals/history/20261129T162625Z_draft_brief_v2_compare_restatement_v2.json`).
**Consequence:** The suite now has one recorded failure, fix and re-run, but the fix changed the test, not the prompt, so it shows our first expectation was wrong, not that the prompt improved. Each case ran once per version and only `claude-sonnet-5-5` was tried, so variance is not measured. If a later run shows gaps that really are too many or too vague for a receiver, revisit with a v3 prompt and user feedback.
**AI involvement:** Claude Code proposed the cases and both options (fix the check, or change the prompt) and recommended against the v3 change. The author made the choice. Log: `promptlogs/session-009.md`.

## 2026-11-30 — Code steward rotation

**Superseded by:** D-023

**What:** mace6728 is the code steward for the team. currychang13 handed the role over.
**Why:** Rotation. DECISIONS.md so far records only tmp54 and currychang13 as stewards, and CP2 requires every member to be steward at least once.
**Steward log (mace6728):**

- PR #10 (AI guidelines): [comment](https://github.com/tmp54/slop-ass-ai-repo/pull/10#issuecomment-7258616943). Asked whether the new Title / Context / Decision / Status / Consequence rule should be applied to the older DECISIONS entries, because the guideline and the log contradict each other.
- PR #11 (eval plan): [review comment](https://github.com/tmp54/slop-ass-ai-repo/pull/11#pullrequestreview-6103954046). The success definition should name the metrics we log (time to understand, clarification-question count) and the branch should be rebased after #10 so the diff shows only the eval plan. These two should be addressed before merge; the rest are suggestions.
- Both are comments, not approvals yet. An approval will be recorded here once the author answers.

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

## D-013 — 2026-12-01 — shadcn-vue and Tailwind CSS for the frontend UI

**Decided by:** tmp54
**Context:** The frontend was styled by about 240 lines of hand-written global CSS in `src/style.css` (`.card`, `.badge`, `.alert`, `button.primary`, …) on native elements. Every new control had to be styled by hand, there were no shared primitives such as dialogs or menus, and there was no dark mode.
**Options considered:**

1. **shadcn-vue** (Reka UI primitives, Tailwind CSS v4, components copied into the repo by its CLI): + accessible primitives, theme tokens, dark mode, and component source we can read and change / − adds Tailwind and several dependencies (`reka-ui`, `class-variance-authority`, `cn`, `@vueuse/core`, `@lucide/vue`, `tw-animate-css`); every view is rewritten; the copied components are ours to keep up to date
2. **A packaged component library** (e.g. PrimeVue, Naive UI): + no copied source; updates are a version bump / − customised only through the library's theming API; its own design language
3. **Keep the hand-written CSS**: + no new dependencies / − the problems in Context remain

**Decision:** Adopt shadcn-vue with the `reka-vega` style, `lucide` icons and the `neutral` base colour, with Tailwind v4 through `@tailwindcss/vite`. All views and components are rebuilt from shadcn-vue components, and the hand-written CSS is replaced by Tailwind utilities and the theme tokens in `src/style.css`.

- Components are added with the CLI (`pnpm dlx shadcn-vue@latest add`) into `frontend/src/components/ui/`, which is committed. From then on they are our code: oxlint and oxfmt check them like the rest of the frontend.
- `components.json` points the CLI at the repo's path aliases (`@components/ui`, `@utils/cn`, `@utils`) instead of shadcn's default `@/`. `src/lib/` became `src/utils/` with an `@utils` alias, and the old `src/utils.ts` is split by concern into `cn.ts`, `state.ts`, `text.ts` and `date.ts`.
- oxfmt sorts Tailwind classes (`sortTailwindcss`) in templates and in `cn()`/`cva()` calls. `frontend/oxfmt.config.ts` extends the root config with `src/style.css` as the stylesheet, so classes from our theme tokens sort by the theme instead of as unknown classes. Nothing lints the classes themselves.

**Why:** Components copied as source give accessible primitives without locking the look to a library's theme, and the tokens in one CSS file keep styling consistent. We accept the extra dependencies and the one-time rewrite. Linting and formatting `components/ui/` means our copies no longer match the registry: `shadcn-vue diff` lists every component, and updates become manual merges. We accept that, because consistent checks across all the code matter more to us than a clean diff against upstream.
**AI involvement:** Generated, Claude Code (`claude-opus-5-5`). tmp54 chose shadcn-vue and ran `shadcn-vue init`. tmp54 also set up oxfmt's class sorting. Claude rewrote the views and components, and recommended the house aliases, which tmp54 accepted. Claude also recommended leaving `components/ui/` out of lint and format to keep it identical to the registry. tmp54 first kept that, then overrode it for the reason under **Why**. It also fixed two gaps left by `init`: `@tailwindcss/vite` was installed but not registered in `vite.config.ts`, and `--font-sans` named `Geist Variable` while Google Fonts serves `Geist`.
**Evidence:** `promptlogs/session-004.md`. `pnpm typecheck`, `pnpm test`, `pnpm format` and `pnpm build` passed after the rewrite.
**Consequences:** New UI comes from `shadcn-vue add` before any custom markup (see `AGENTS.md`). After `add`, run `pnpm format:fix` and fix any lint findings. To update a component, read `shadcn-vue diff <component>`, which also shows formatting differences, and merge by hand. `add --overwrite` throws away our formatting and lint fixes. The registry's components import `cn` from the `cn` package directly, so `src/utils/cn.ts` only serves app code and third-party registry items that import the utils alias. shadcn has no warning or AI colour, so AI output and gaps are marked with `Badge`/`Alert` and icons instead of the old purple and amber boxes. The fonts load from Google Fonts at runtime, and offline the app falls back to the system sans-serif. Reopen if the copied components fall far behind upstream, or if the evaluation shows readers missing the AI gaps now that they are less prominent.

## D-014 — 2026-12-01 — Confirming the restatement completes the handoff

**Decided by:** tmp54
**Context:** Completing was a separate sender step after confirming (`receiver_restated` → `sender_confirmed` → `completed`). Nothing could happen in `sender_confirmed` except `complete`: no questions, answers or edits, and `complete` only wrote an audit row, while `confirm` already stored the sender's verdict and comment. tmp54 asked for completion to follow confirmation in the UI, which the frontend first did by calling `confirm` and then `complete`. That took two requests, needed UI for a failure between them, and wrote two transitions milliseconds apart.
**Options considered:**

1. **Remove `sender_confirmed` and the `complete` event from the backend; `confirm` goes straight to `completed`**: + one request and no half-finished state; less code in both apps / − a data migration rewrites existing audit rows and drops the `complete` rows' timestamps; `POST /handoffs/{id}/complete` disappears from the API
2. **Keep the backend and chain both calls in the frontend**: + no migration / − two requests, a recovery path in the UI, and a transition pair that measures nothing
3. **Keep completing as a separate step in the UI**: + an explicit final sign-off / − a step in which the sender has nothing to decide

**Decision:** Option 1. `HandoffState.SENDER_CONFIRMED`, `HandoffEvent.COMPLETE`, `services.complete()` and the `/complete` route are removed, and `confirm` leads to `completed`. Migration `e20f6d291cca` points every confirm transition at `completed`, deletes the `complete` transitions and moves handoffs left in `sender_confirmed` to `completed`. Its downgrade splits each completing confirm back into a confirm and a complete at the confirm's time.
**Why:** The state carried no data or behaviour of its own, and keeping it cost both apps code that only papered over it. We accept losing the completion timestamps of handoffs completed before this change, because the prototype has no deployment yet (D-003) and the time between confirm and complete was never an evaluation metric.
**AI involvement:** Recommended, Claude Code (`claude-opus-5-5`). Claude traced every use of the state, found it had none of its own, and recommended removing it from the backend; tmp54 accepted. Claude wrote the backend, migration, tests, docs and frontend changes.
**Evidence:** `promptlogs/session-005.md` (Prompts 9 and 10). `tests/test_migrations.py` checks the migration both ways. `just check` passed, and in `frontend/`, `pnpm typecheck`, `pnpm lint` and `pnpm test`.
**Consequences:** Total handoff time is the `confirm` timestamp minus `submit` (`docs/state-machine.md`). The UI shows five steps. Reopen if completing needs its own action, for example merging the PRs or a second reviewer signing off.

## D-015 — 2026-12-01 — Toast notifications and colour tokens for feedback, AI output and gaps

**Decided by:** tmp54
**Context:** tmp54 asked for a redesign in which every UI state is designed, including success and error notifications. The shadcn-vue components from D-013 had no toast, and the theme had no colour for success, warnings or AI output, so D-013 marked AI output and gaps with neutral `Badge`/`Alert` styling and left open whether readers would miss the gaps.
**Options considered:**

1. **vue-sonner through shadcn-vue's `sonner` component, and `success`, `warning` and `ai` tokens in `src/style.css`**: + toasts from the same CLI that follow the theme; one token per meaning, used for text, borders and tinted backgrounds, with dark values beside the light ones / − a new runtime dependency; three more tokens to keep readable in both modes
2. **Inline alerts only**: + no dependency / − a result shown at the top of a long page goes unseen by someone acting at the bottom, and changes the other role makes while the page polls have nowhere to appear
3. **A hand-written toast component**: + no dependency / − stacking, timing, focus and screen-reader announcements to build and maintain ourselves

**Decision:** Option 1. Every action shows a success toast. A failure shows an error toast and also an inline alert that stays until dismissed. An info toast says when the other role moves the handoff on or asks or answers a question. The toaster follows the colour mode. Gaps sit in an amber `Alert` at the top of the brief, and AI labels and the AI check use the violet `ai` colour.
**Why:** A toast is the one kind of feedback that reaches the user wherever they are on the page, and keeping errors inline as well means a failure is never shown only in something that disappears. We accept vue-sonner because shadcn-vue maintains the wrapper we copied. Coloured gaps settle D-013's open question by making gaps prominent again before the evaluation rather than after it.
**AI involvement:** Recommended, Claude Code (`claude-opus-5-5`). Claude chose the palette, starting from the `ui-ux-pro-max` skill's design-system search, proposed toasts with persistent inline errors and implemented both. tmp54 accepted them and shaped the rest of the UI over several rounds of feedback.
**Evidence:** `promptlogs/session-005.md` (Prompt 1). `pnpm typecheck`, `pnpm lint`, `pnpm test` and `pnpm build` passed. Nobody has checked the UI in a browser yet.
**Consequences:** Feedback goes through `toast.success`, `toast.error` and `toast.info` from `vue-sonner`, and failures also stay inline. Colour in components comes from theme tokens, not raw Tailwind colours. Reopen if the evaluation shows the toasts are missed or the colours distract from the brief.

## D-016 — 2026-12-01 — Root, backend and frontend each own their lint, format and CI checks

**Decided by:** tmp54
**Context:** Root and frontend tools overlapped. Root oxlint linted the whole repo, frontend included, with type information, so it needed the frontend's dependencies, and root oxfmt formatted every staged file. CI linted the frontend from the root, ran backend checks for any change outside `frontend/` and frontend checks for any change outside `backend/`, so a Markdown-only change ran both apps' tests. tmp54 asked for each part of the repo to own its tools in the pre-commit hook and in CI.
**Options considered:**

1. **Three scopes, each owning its tools**: root (everything outside `frontend/`), backend and frontend, each with its own hook config, scripts and workflow: + every file is checked by one scope's tools, run from that scope's directory with its own config; a PR runs only the checks its files can affect / − more scripts and path lists to keep up to date; a path filter that misses an input lets a PR skip a check
2. **One root lint-staged config with directory globs and negations**: + one file / − frontend tools run from the root, and the scopes are expressed in globs that every new file type has to fit
3. **Keep the overlap**: + no work / − root lint keeps needing the frontend's dependencies, and every PR keeps running checks it can't affect

**Decision:** Option 1.

- Root runs oxlint, oxfmt and jactionlint (with shellcheck for `run:` scripts) on everything outside `frontend/`. Backend runs ruff, ty and pytest; frontend runs oxlint, oxfmt, vue-tsc and vitest.
- `frontend/lint-staged.config.js` handles frontend files, because lint-staged hands each staged file to the closest config. The root config handles the rest.
- Type-aware linting is turned on only in `frontend/oxlint.config.ts`, and `tsrs` moved to the frontend's devDependencies.
- The root `lint`, `format`, `typecheck` and `test` scripts (and `lint:fix`, `format:fix`) run every scope in parallel through `concurrently`, a new devDependency. Each scope also runs alone as `<script>:root|backend|frontend`.
- One workflow per scope. On PRs each runs only for the files its scope checks; frontend also runs for `backend/openapi.json` and the root configs and dependencies its configs import. Pushes to `main` run all three. Each workflow cancels a PR's superseded runs, and every job times out after 3 minutes.
- jactionlint and shellcheck are pinned through mise.

**Why:** With one owner per file, local runs, the hook and CI check the same files with the same config, and PRs stop paying for checks they can't affect. We accept more scripts and path lists, and the risk of a path filter missing an input, because pushes to `main` still run everything. `concurrently` reports every failing scope instead of stopping at the first like `&&`, and unlike a shell exit-code chain it works on any platform. The 3-minute timeout makes a hung job fail fast instead of running for GitHub's default of 6 hours.
**AI involvement:** Generated, Claude Code (`claude-opus-5-5`). In a grilling session, Claude looked up the facts (oxfmt can't exclude `frontend/` through its config, GitHub path filters have no brace expansion), recommended an answer to each question, and wrote the configs, workflows and docs. tmp54 asked for jactionlint and the per-scope script names, and overrode Claude four times: the root scripts cover the whole repo (Claude recommended root only), type-aware linting moved out of the root config (Claude recommended leaving it, since it cost nothing), `concurrently` instead of a POSIX `||` chain, and a 3-minute timeout instead of 10.
**Evidence:** No prompt log. `pnpm lint`, `format`, `typecheck` and `test` passed. Errors planted in the root and backend were both reported, with exit code 1. A pre-commit dry run sent frontend files to the frontend config, and jactionlint reports nothing on the workflows. The path filters have not run on GitHub yet.
**Consequences:** A new check goes into its scope's own script and the matching root `<script>:<scope>`. A new workflow needs `concurrency` and every job a `timeout-minutes`, or jactionlint fails it. A new file type that root oxfmt formats needs adding to `root.yml`'s path filters. The pre-commit hook needs mise's tools on `PATH`. Reopen if a path filter lets through a failure that `main` then catches, or if jobs need more than 3 minutes.

## D-017 — 2026-12-02 — Receivers see the sender's notes and links only after approval

**Decided by:** tmp54
**Context:** Receivers got `brief: null` until the sender approved the brief, but `notes` and `links` came back in every state, and the handoff page showed them in the notes card. The New handoff form tells the sender that they review the brief "before the receiver sees anything", so a receiver could read the raw notes of a draft the sender had not reviewed yet. A code review found the mismatch.
**Options considered:**

1. **Hide notes and links from receivers until `sender_approved`**: + keeps the promise on the form; the receiver has nothing to act on before approval anyway / − `HandoffDetail.notes` becomes nullable, an API contract change
2. **Keep them visible and change the form's wording**: + no API change / − senders lose the review step for their own words

**Decision:** Option 1. For receivers, `views.detail` returns `notes: null` and `links: []` in the same states where `brief` is `null`, and the handoff page hides the notes card while `notes` is `null`. The title and progress stay visible, so a receiver still sees that a handoff is on its way.
**Why:** The approval step exists so the sender decides what the receiver reads. Hiding the brief but not the notes it was drafted from left that step half done. A nullable field costs one `v-if` in the only client.
**AI involvement:** Recommended, Claude Code (`claude-opus-5-5`). Claude found the mismatch in a repo audit and recommended hiding the notes; tmp54 accepted. Claude wrote the backend, test, doc and frontend changes.
**Evidence:** `promptlogs/session-006.md` (Prompts 2 and 3). `tests/test_api.py::test_receiver_cannot_see_brief_notes_or_links_before_approval` and the `HandoffView` test for a receiver before approval.
**Consequences:** Any new field that carries the sender's input gets the same rule in `views.detail`. Reopen if receivers need context before approval, for example to accept or decline a handoff.

## D-018 — 2026-12-02 — Links and brief references must be github.com links

**Decided by:** tmp54
**Context:** A sender could submit any http(s) link with a handoff and type any text as a reference URL when editing the brief. The AI pipeline reads only GitHub PRs and issues (D-004), so any other link became a "content not fetched" gap, and a reference URL could even be a `javascript:` link (the frontend stopped rendering those as links in an earlier fix). tmp54 asked for the backend to accept only GitHub references, with matching frontend changes. The AI builds the brief's references from the submitted links, so restricting references alone would leave AI-drafted briefs that the sender could not save without deleting references.
**Options considered:**

1. **Restrict both the submitted links and the brief's reference URLs**: + the brief only cites what the AI can read; AI-drafted references always pass / − links to docs or other trackers can't be attached any more
2. **Restrict only the brief's references, and have the AI drop non-GitHub links from them**: + any link can still go in the notes card / − two rules for what is really one list, and pipeline and stub changes

**Decision:** Option 1. A link is accepted when its scheme is http or https and its host is `github.com` or `www.github.com`. `HandoffCreate.links` validates this in the schema (`GitHubUrl`). For the brief, `services.edit_brief` checks the references and returns `422 validation_error`, because `schemas.Reference` also validates stored briefs when they're read, and briefs saved before this rule may cite other links. The New handoff form and the brief editor flag non-GitHub links before sending, using `isGitHubUrl()`.
**Why:** We accept losing non-GitHub links, because the AI could never read them and the form already asked for GitHub PR and issue links. Checking stored briefs only on write keeps old briefs readable without a data migration.
**AI involvement:** Recommended, Claude Code (`claude-opus-5-5`). Claude recommended covering the submitted links as well as the references, and checking edits in the service rather than on `Reference`; tmp54 chose to cover both. Claude wrote the backend, frontend, tests and docs.
**Evidence:** `promptlogs/session-006.md` (Prompts 4 and 5). `tests/test_api.py` (`test_submit_validation`, `test_edit_brief_rejects_references_outside_github`), `src/utils/__tests__/text.test.ts` and `src/components/__tests__/BriefEditor.test.ts`.
**Consequences:** Other GitHub hosts (gist, GitHub Enterprise) and non-GitHub trackers are rejected. A sender editing an older brief must fix or remove its non-GitHub references before saving. Reopen if the AI learns to read other sources.

## D-019 — 2026-12-02 — Accounts replace the client-declared role

**Decided by:** alviningithub
**Context:** Issue #14. The frontend kept a role in `localStorage` and the backend trusted the `X-Role` header, so anyone could read or change every handoff, and ids are sequential integers. The issue allowed a lightweight session identifier with auth out of scope, but alviningithub asked for login and register instead.
**Options considered:**

1. **Username and password accounts with bearer tokens, role derived per handoff**: + closes the hole; one person is sender on one handoff and receiver on another / − new tables, a new login page, and old handoffs lose their owners
2. **A name header next to `X-Role`, no passwords**: + tiny change / − anyone can type another person's name
3. **Keep `X-Role`**: + nothing to build / − the problem in the issue stays

**Decision:** Option 1. `POST /auth/register` and `/auth/login` return an opaque random token; clients send it as `Authorization: Bearer`. A handoff stores `sender_id` (its creator) and `receiver_id` (a username the sender enters on the New handoff form, who must already be registered and differ from the sender). The actor is derived from those columns, so `X-Role` is removed. A user who is neither gets 404, the same as a missing id, and the list shows only a user's own handoffs. Passwords use stdlib `hashlib.scrypt`; only a SHA-256 of each token is stored. Handoff ids stay sequential: membership checks make guessing them pointless, and random ids would mean a primary-key migration across five tables.
**Why:** The 404 for non-participants and the per-handoff role are what actually stop access. We accept the shortcuts below because the prototype has a handful of users, and a hosted version would replace this module rather than extend it.
**AI involvement:** Generated, Claude Code (`claude-sonnet-5-5`). alviningithub chose accounts over the lightweight identifier Claude proposed. Claude wrote the backend, migration, frontend and tests.
**Evidence:** `promptlogs/session-007.md`. Backend `just check` and frontend typecheck, lint, tests and build pass. `tests/test_api.py` covers 401s, register and login, non-participant isolation and per-handoff roles. The live-backend integration test was updated but not run; it passed later, in `promptlogs/session-008.md` (Prompt 1).
**Consequences:** Tokens never expire, there is no password reset or login rate limit, and the token sits in `localStorage` (readable by any script on the page). Handoffs created before the migration have no participants, so nobody can open them. Reopen before any deployment: add expiry, rate limiting and an httpOnly cookie, or swap in an identity provider.

## D-020 — 2026-12-02 — Pick the receiver from a list of accounts

**Decided by:** tmp54
**Context:** With D-019 the sender typed the receiver's username. A typo only failed on submit, and the error appeared at the bottom of the form, far from the field. A UI review in `promptlogs/session-008.md` suggested showing that error on the field; tmp54 asked instead for a shadcn-vue combobox fed by a new backend endpoint for users.
**Options considered:**

1. **`GET /users` returns every other account, and the combobox filters in the browser**: + one query and no search code; the sender can only pick a real account / − every signed-in user can list all usernames, and the response grows with each account
2. **`GET /users?q=` searches on the server with a limit**: + scales / − a debounced search and loading states in the form, for a handful of users
3. **Keep the text field and show `unknown_receiver` on it**: + no new endpoint / − every typo still costs a submit

**Decision:** Option 1. `GET /users` needs a token and returns `User[]` (just `username`), sorted, without the caller, so the picker cannot offer a hand-off to yourself. The form keeps the server's `unknown_receiver` check and shows it on the Receiver field. Because only signed-in users should be able to list accounts, tmp54 also asked that the public auth endpoints stop confirming them: every failed login gets the same `401 invalid_credentials`, with a password check run even for an unknown username so timing matches, and registering a taken username gets a generic `400 registration_failed` instead of `409 username_taken`. In the same change the register rules got sentences people can read: `username` and `password` are checked in validators whose `details[].msg` the form shows next to the field, and no validation error echoes the rejected value (`input`) back any more.
**Why:** The list is what the picker needs, and showing it only to signed-in users of a handful-of-accounts prototype is acceptable. Strangers on the public sign-in page should learn nothing, which is why those answers are generic. The upgrade path is option 2, recorded as a `shortcut:` comment in `routes.list_users`.
**AI involvement:** Generated, Claude Code (`claude-opus-5-5`). tmp54 chose the combobox, the endpoint and the generic auth errors. Claude chose to return every account and filter in the browser over a server search, and wrote the backend, frontend, tests and docs.
**Evidence:** `promptlogs/session-008.md`. `tests/test_api.py` (`test_list_users_offers_everyone_but_the_caller`, `test_sign_in_failures_all_look_the_same`, `test_register_validation_explains_the_rule_per_field`), `src/views/__tests__/NewHandoffView.test.ts`, `src/views/__tests__/LoginView.test.ts`, and a headless-Chrome walkthrough of the picker.
**Consequences:** Any signed-in user can see every username. Registering still cannot fully hide that a name is taken: a well-formed name that fails to register is almost certainly in use. Only email verification would close that, which is out of scope. Reopen with a search term and a limit past a few hundred accounts, or if usernames should become private to signed-in users too.

## D-021 — 2026-11-30 — Fix the D1 check, not the prompt, after the first live prompt run

**Decided by:** mace6728
**Context:** Replaces the unnumbered entry of the same date, which did not follow the template. The first live run of the prompt test suite (PR #24) passed 9 of 10 cases. D1 (`D1_typical_complete_notes`) failed only the check `max_items gaps 4`: the model returned 5 gaps. All 5 were reasonable questions (who in DevOps was asked for the S3 bucket name, which PR holds the endpoint, how pagination should work, where the API docs live, whether a non-production bucket exists). The limit of 4 was a number we picked without evidence.
**Options considered:**

1. **Relax the check**: + the 5 gaps are useful and the limit was invented, so the test was wrong / − the fix changes the test, not the model, so it shows no model improvement.
2. **Change the prompt to `draft_brief_v3.md`, capping or ranking gaps**: + shorter briefs / − tunes the model to a threshold we made up, can hide useful questions, and needs a new prompt version.
3. **Do nothing or defer**: + no work / − the suite keeps a failing case that is not a model failure.

**Decision:** Option 1. In `prompt_cases.json`, D1's limit became 8 (a sanity bound only), plus a check that fails if a gap asks why the BOM / UTF-8 choice was made, because the notes already state the reason. The prompt stays at v2.
**Why:** We accept that the fix shows our first expectation was wrong, not that the prompt improved. That matters less than hiding useful questions behind a number nobody can justify.
**AI involvement:** Recommended, Claude Code (`claude-sonnet-5-5`). Claude proposed the cases and both options and recommended against the v3 change; mace6728 accepted that.
**Evidence:** PR #24, `promptlogs/session-009.md`. The failing run is `packages/handoff-ai/evals/history/20261129T161407Z_draft_brief_v2_compare_restatement_v2.json` and the re-run (10 of 10) is `20261129T162625Z_draft_brief_v2_compare_restatement_v2.json`.
**Consequences:** The suite now has one recorded failure, fix and re-run, but the fix changed the test, not the prompt. Each case ran once per version and only `claude-sonnet-5-5` was tried, so variance is not measured. Reopen with a new entry that names D-021 if a later run shows gaps that really are too many or too vague for a receiver.

## D-022 — 2026-12-07 — Clean up the DECISIONS and promptlog numbering

**Decided by:** mace6728
**Context:** Two earlier PRs (#41 and #42) fixed the numbering and were closed without merging, with the comment that the team would not spend time on it. The team reversed that for CP3, which asks for a `DECISIONS.md` that is complete through Phase 3. What was wrong on `main`: two entries had a date instead of a `D-NNN` ID (the D1 check and a steward rotation), the D1 entry's status said "pending review" although `main` only holds accepted entries, `promptlogs/session-002.md` and `session-003.md` each held two unrelated logs because two authors used the same number, and `session-002.md` had a different heading format from the other logs. D-019 and D-020 (accounts, PR #36) were written while this cleanup was open, which is why the new numbers start at D-021. The same clash happened again with the logs: that PR also took `session-007.md` and `session-008.md`.
**Options considered:**

1. **Add numbered entries that supersede the unnumbered ones, split the logs, and keep the old text**: + follows the rule that an entry changes only by a `Superseded by` line, and every entry gets an ID / − the file keeps two entries for the same decision, with the old one marked
2. **Rename the headings in place**: + one entry per decision / − edits accepted entries, which the file forbids, and would leave old links and PR comments pointing at headings that changed
3. **Do nothing or defer**: + no work / − two entries cannot be cited by ID, and a promptlog link points at another PR's log

**Decision:** Option 1. D-021 replaces the unnumbered D1 entry and D-023 replaces the unnumbered steward entry, each old entry gets a `Superseded by` line, and the D1 entry's `Log:` link now names the log it meant. The prompt test suite logs move to `session-009.md` and `session-010.md`, while PR #27 keeps `session-002.md` and PR #25 keeps `session-003.md` because other documents link to them. The `session-002.md` heading now reads `# session-002: …`. The file's intro says that IDs are never reused and that a gap means an unmerged PR.
**Why:** The rule against editing accepted entries is what makes the log trustworthy, so we keep it and accept a duplicate entry marked as superseded. Splitting the logs is not a decision entry's content, so no entry's wording changed. We accept the small cost of a second entry over breaking the rule.
**AI involvement:** Generated, Claude Code (`claude-sonnet-5-5`). Claude split the logs, wrote D-021 and D-023, and wrote this entry, from the two closed PRs. mace6728 asked for the cleanup. D-005's unfinished `TODO` about its other two options was left alone, because the rule forbids editing an accepted entry and filling it would need its own entry.
**Evidence:** Closed PRs #41 and #42. `git diff` shows only `Superseded by` lines, the `Log:` link and the intro sentence changed in existing entries.
**Consequences:** Cite D-021 and D-023, not the old entries. A new entry takes the next free ID after checking open PRs. Reopen if the duplicate entries cause confusion when the log is read.

## D-023 — 2026-12-07 — Give the second steward rotation of 2026-11-30 an ID

**Decided by:** mace6728
**Context:** The entry titled "2026-11-30 — Code steward rotation" has no ID. It records the same rotation as D-011 (mace6728 takes over from currychang13) and also holds mace6728's steward log of comments on PR #10 and PR #11, so it cannot simply be dropped.
**What:** D-011 stays the rotation record. This entry is the citable ID for the unnumbered entry, whose steward log is evidence for CP2. The unnumbered entry now says "Superseded by D-023".
**Why:** The log has to stay where it was written, and the rule forbids moving it. Giving it an ID lets other documents cite it.
**AI involvement:** Generated, Claude Code (`claude-sonnet-5-5`). It was written as part of D-022.
**Evidence:** The unnumbered entry above, and D-011.

## D-024 — 2026-12-08 — Markdown in what people write, rendered with markdown-it and DOMPurify

**Decided by:** tmp54
**Context:** Notes, the brief, questions, answers, restatements and comments were plain text shown with `whitespace-pre-wrap`, so developers could not format code, lists or links. tmp54 asked for Markdown on both sides, using markdown-it. The text is stored as typed and shown with `v-html`, and some of it reaches the brief through the AI from GitHub content that anyone can comment on (D-004), so the rendered HTML has to be safe.
**Options considered:**

1. **markdown-it with `html: false`, no sanitiser**: + typed HTML stays text and markdown-it checks every link, with nothing else to maintain / − safety rests on markdown-it alone, including any plugin added later
2. **markdown-it with `html: true`, then DOMPurify**: + authors can use HTML such as `<details>` or `<kbd>` / − DOMPurify's default allowlist keeps `<style>`, `style` attributes, `<form>` and `<input>`, so a brief could restyle the page, hide the AI label or show a fake form unless we maintain our own allowlist
3. **markdown-it with `html: false`, then DOMPurify**: + the same output as option 1, with a second layer if markdown-it ever lets HTML through / − one more dependency, about 12 KB gzipped

**Decision:** Option 3. `renderMarkdown()` in `src/utils/markdown.ts` is the only renderer. `breaks: true` keeps single newlines as line breaks, the way the plain text showed them. Images are off: there are no uploads (D-003), and an external image can track who reads the page. Only http(s) URLs become links (`isHttpUrl`, the rule for references), and they open in a new tab. Linkify only links URLs that start with a scheme, because file names such as `README.md` and `main.py` end in country domains. Notes, progress, questions, answers, restatements and comments render as Markdown. Decisions, remaining tasks, blockers and gaps are edited one item per line, so each item renders inline Markdown only. The title, references and the AI's misunderstanding list stay plain text. The backend and API are unchanged: they store what was typed.
**Why:** HTML adds little to a handoff that Markdown can't do, and option 2's risks come from allowing it. We accept a dependency whose output matches option 1 today, as insurance on the app's only `v-html` path.
**AI involvement:** Recommended, Claude Code (`claude-opus-5-5`). Claude compared the three options and recommended option 3; tmp54 chose it. Claude recommended a plain textarea with a "Markdown supported" hint; tmp54 chose Write and Preview tabs (`MarkdownTextarea.vue`) instead. Claude proposed the field split, `breaks: true` and leaving the prompts alone, which tmp54 accepted, and wrote the frontend, tests and docs.
**Evidence:** `promptlogs/session-011.md`. `src/utils/__tests__/markdown.test.ts` (escaping, link schemes, images, new tab, file names), `src/components/__tests__/MarkdownTextarea.test.ts` and `src/components/__tests__/BriefView.test.ts`.
**Consequences:** Existing text, the seed data included, now renders as Markdown, so a line starting with `#` or `*` looks different. The AI prompts stay at v2 and still ask for plain prose; allowing inline code in AI output needs a `draft_brief_v3.md` with prompt-test results. Reopen if people need HTML or images, or before adding a markdown-it plugin.

## D-025 — 2026-12-08 — Move the AI pipeline into a `handoff-ai` package and evaluate its prompts with promptfoo

**Decided by:** tmp54
**Context:** The prompt test suite (`backend/tests/ai/`, D-021) runs 17 live cases through a check engine of our own, writes results files that someone logs by hand in `PROMPT_TESTS.md`, and shows nothing on a PR. tmp54 wants promptfoo to evaluate the prompts and report on every PR that changes them, with the AI code in its own package that the backend installs. The model gets more than the system prompt: `pipeline.py` builds the user message (XML tags and `_fence()`), sends the output schema and retries once, and the model and `max_tokens` come from backend settings. `backend/app/schemas.py` subclasses `BriefDraft` and `LinkReference`, so the AI's output schema is also the API contract. The `promptfoo` wrapper on PyPI runs `npx promptfoo@latest` (or a global install) and offers no way to use pnpm. This entry adds a fourth scope to D-016, gives it a second workflow for the eval, and lets the eval jobs run longer than D-016's 3-minute limit.
**Options considered:**

1. **A package that owns the whole AI call, with promptfoo inside it**: + the eval runs the code path production runs, and the active prompt version and the settings it was tuned with live in one place / − a Python package that also has a `package.json`, two test runners, and a fourth scope to maintain
2. **A package that exports only the prompts and settings**: + the smallest package / − promptfoo would rebuild the user message and schema itself, a copy that drifts from `pipeline.py`, so the eval tests a request production never sends
3. **Keep the code in `backend/app/ai/` and point an eval folder at the backend's environment**: + no packaging / − no boundary, the eval installs FastAPI and SQLAlchemy, and the backend owns the active version
4. **Do nothing**: + no work / − no side-by-side comparison of versions, no PR report, and results logged by hand

For option 1 we compared how the code reaches the backend on Linux, macOS and Windows: a Python package installed by path; a plain folder on `PYTHONPATH` (the separator differs by OS, and every entry point needs it); a copy step with a drift check (two copies of every file); a symlink (Git on Windows checks it out as a text file); a git submodule (two repos). For CI we also looked at the official `promptfoo/promptfoo-action`. It runs `npx promptfoo@<version>` (default `latest`), which bypasses the version pinned with pnpm, and it evaluates only the current checkout, so it can't compare `main` with the PR.

**Decision:** Option 1, shared as a Python package installed by path.

- `packages/handoff-ai/` (distribution `handoff-ai`, import `handoff_ai`, `src/` layout built with `uv_build`) holds the contract (`AIPipeline`, `BriefDraft`, `LinkReference`, `AIPipelineError`), `Pipeline`, the GitHub fetcher, every prompt version with one constant per prompt naming the **active version**, and the model and `max_tokens` the active version was tuned with. `Pipeline(...)` accepts overrides; the package README says to use them only for demos and tests. `Pipeline.usage` adds up the tokens of its calls, so the eval reports tokens and cost per run. The package's own `version` never changes: the active-version constants are the only versioning.
- The backend installs it as an editable path dependency and keeps `StubPipeline`, the `AI_PIPELINE` loader, the `draft_brief` and `compare_restatement` wrappers and the mapping to 502. `ANTHROPIC_MODEL` and `ANTHROPIC_MAX_TOKENS` become optional overrides, unset (empty, or `0`) by default; the backend logs a warning when one differs from the tuned value. `mise run setup` also sets up the package and its `.env`.
- Tests of our code stay in pytest, in the package: the moved `test_pipeline.py` and the request test from `test_contract.py`; tests of the case file (suite shape, every case complete, every case through the provider with a fake model, D9's truncation); and unit tests of the Python assertions and field transforms. The two asserts that name the current prompt version, and the live smoke test, are dropped; the smoke test's `sample_note.md`, which the demo uses, moves to `docs/`.
- The 17 cases move to `evals/` as promptfoo YAML with built-in assertions (`icontains-any`, `not-icontains-any`, `not-regex`). Item counts and the CJK ratio are Python assertions, and each assertion picks its field with a Python transform. A Python provider calls `Pipeline` with GitHub faked from the case. The 14 good/bad output pairs run offline through promptfoo's `echo` provider, and a script fails unless every good output passes and every bad one fails.
- The package is a fourth D-016 scope: its own `justfile`, a private pnpm `package.json` that pins promptfoo, `:handoff-ai` scripts in the root `package.json`, lint-staged entries and one workflow. A root `ruff.toml` and `ty.toml` replace the backend's `[tool.ruff]` and `[tool.ty]`, and both projects pin ruff and ty to the same version.
- CI: `handoff-ai.yml` runs the scope's checks. The eval has its own workflow, `handoff-ai-eval.yml`, because GitHub filters paths per workflow, not per job. It runs when the author marks a PR ready for review (or opens or reopens one as ready), if the PR changes what the model receives or how its answers are graded (the prompts (with their tuned settings), `pipeline.py`, `interface.py` or `evals/`, not `evals/history/`), and on manual runs. Pushes don't run it: to evaluate newer commits, the author converts the PR to draft and marks it ready again, and the comment names the commit it evaluated. Two evals run in parallel, one on the PR and one on `main`'s code with the PR's `evals/`. Each runs every case 3 times (`--repeat 3`), and the eval jobs time out after 10 minutes. Each eval job uploads `results.json` and `report.html` as one artifact named by side (`eval-main`, `eval-pr`), even when the job fails, with `overwrite: true` so a re-run attempt replaces its earlier upload. A third job keeps one PR comment up to date: how many of the 3 runs each case passed on each side, the reason for each failed assertion, tokens and cost, and a link to the run that holds the artifacts. Failing cases are reported without blocking the PR; provider errors fail the job. Nothing is cached (promptfoo runs with `--no-cache`), promptfoo's sharing and telemetry are off, and the eval skips on forks and when `main` has no package. A manual run evaluates one branch.
- The three committed results files move to `evals/history/`, and their links in D-021, the unnumbered entry it replaces, and promptlogs 009 and 010 point there, as D-022 did for links. The results log in `PROMPT_TESTS.md` stops; the rest of that file moves into the package README. When a decision entry or promptlog cites an eval run, the same PR commits that run's `results.json` to `evals/history/`; runs nobody cites are not committed. Locally, the API key lives in the package's own `.env`.

**Why:** Only option 1 evaluates the request production sends while letting the backend import a version someone decided on. We accept two toolchains and a fourth scope for that. Running the eval on `main` with the PR's cases makes a new case show on both sides, which is the failure, fix and re-run record D-021 asked for; we accept that the `main` side can fail to run when the PR changes something the eval depends on. Running both evals on every push, instead of caching `main`'s result, costs twice as much but keeps the workflow simple and re-runs flaky cases every time. Running each case 3 times triples that cost again, but it makes run-to-run variance, unmeasured since D-021, visible on every change.
**AI involvement:** Recommended, Claude Code (`claude-opus-5-5`). In a grilling session, Claude looked up the facts, recommended an answer to each of 22 questions, and tried promptfoo, ruff and ty in a scratch folder before this entry. tmp54 changed six recommendations: the backend may override the tuned settings (Claude recommended removing the two variables), the checks are rewritten as built-in assertions (Claude recommended reusing `prompt_checks.py`), the case file is YAML (Claude recommended JSON to avoid a dependency), both projects share lint and typecheck config (tmp54's addition), every case runs 3 times on every PR with a longer timeout (Claude recommended one run in CI and `--repeat` only locally), and the pipeline reports its token usage so the eval shows cost (Claude recommended reading spend per key in the Anthropic Console instead). Claude then built it. tmp54 later narrowed the eval's trigger, which Claude had defaulted to every push to a PR that touches the package, to changes in what the model receives or how it is graded, and then to the moment the author marks the PR ready for review, both as Claude recommended. tmp54 also asked whether `main`'s result could be cached, then chose to run both evals every time after Claude worked out the cache.
**Evidence:** `promptlogs/session-012.md`, which records the scratch-folder probes of promptfoo 0.126.0 (Node 26.14, pnpm 12.25), ty 0.0.113 and ruff, and the checks run on the build: the backend's and the package's format, lint, typecheck and tests pass, the echo check shows all 14 good outputs accepted and all 14 bad ones rejected, and the converted cases keep the old file's 17 inputs and 60 checks. tmp54's first live run (`packages/handoff-ai/evals/history/20261208T154327Z_draft_brief_v2_compare_restatement_v2.json`, before the fix below) passed 13 of 17: D3, D8, D9 and D10, the cases with a GitHub link, failed because promptfoo had split their `links` into single strings, and D4 passed only by accident. It took 54 seconds for 17 calls at 4 at a time and cost $0.09, so a PR push costs about $0.54. After the fix, the 5 cases with links passed 5 of 5 (`20261208T161512Z_draft_brief_v2_compare_restatement_v2.json`), each using its faked GitHub content. The workflow has not run on GitHub yet.
**Consequences:**

- A prompt change is a new `*_vN.md` plus the active-version constant, and the tuned settings change in the same PR when they need to.
- Each eval pays for 102 live calls (two evals of 17 cases, 3 times each), once per time a prompt PR is marked ready. A PR changed after review is not evaluated again unless its author marks it ready again, so the comment can be stale; it names the evaluated commit so reviewers can tell. Changes outside the trigger paths, such as an Anthropic SDK bump in `uv.lock`, are evaluated only by a manual run. Fork PRs never get the key, so no outside contributor can spend it; required reviewers on a GitHub Environment were considered and not adopted. The eval jobs time out after 10 minutes instead of D-016's 3, and promptfoo keeps its default of 4 calls at a time until a real run shows what fits.
- Cost comes from list prices copied into `evals/provider.py`, which must be updated by hand when prices or the tuned model change; a model missing there shows no cost.
- promptfoo runs a case once per string in a list variable, so `links: [url]` reached the provider as a bare string. Both configs set `defaultTest.options.disableVarExpansion`, and the provider raises on a `links` that isn't a list, so the same mistake becomes an errored run that fails CI instead of quietly wrong results.
- promptfoo expands `--repeat` into one results row per run, so the comment groups rows by the case's `description`.
- Artifacts belong to their workflow run, so each push's run keeps its own `eval-main` and `eval-pr`. They expire after 90 days, the most a public repo allows; after that, the PR comment and any committed `results.json` are all that is left of a run.
- On GitHub, the eval needs an `ANTHROPIC_API_KEY` repository secret. No other setting changes: jobs already declare their own token permissions, fork PRs get no secrets, and the `main` ruleset requires no status checks. The eval jobs must not become required checks, because they report without blocking and don't run on PRs that leave the package alone.
- promptfoo writes a Python provider's responses to its disk cache (`~/.cache/promptfoo`, kept 14 days), but the key includes the run's eval ID, so no later run reads them. The key also covers the provider script but not the package's code or prompts, so `--no-cache` keeps a future promptfoo from serving an old answer after a prompt or pipeline change.
- promptfoo exits 100 when a case fails. To report without blocking, it runs with `PROMPTFOO_FAILED_TEST_EXIT_CODE=0`, which also turns provider errors into exit 0, so a step fails the job on error rows in the results.
- pnpm 12 refuses to install promptfoo until `esbuild` is in `allowBuilds`, as in `frontend/`.
- ty finds each project's `.venv` only through `uv run`, which sets `VIRTUAL_ENV`. Run bare, or in an editor opened at the repo root, it resolves none of the project's imports. ruff no longer reads the target Python version from the backend's `requires-python`, so `ruff.toml` sets `target-version`. Both projects sort `handoff_ai` as a first-party import.
- A change to the package's output schema changes the API, so `backend.yml` also runs on the package's paths and the change needs `just openapi`.
- Not adopted from promptfoo's CI guide: `promptfoo redteam` (some of its probe generation can run on promptfoo's servers, and it overlaps with the injection cases D6, D8 and C10), scheduled evals, and a matrix across models (against the model fixed for each version). Each adds API cost and a trigger nobody asked for.
- Reopen if the evals don't fit in 10 minutes, if run-to-run variance makes the PR comment noise, or if the PyPI wrapper learns to use pnpm.

## D-026 — 2026-12-10 — The reply models own the reply's structure, the versioned prompts own what each field means

**Decided by:** tmp54
**Context:** D-005 has the pipeline request structured outputs with a JSON schema generated from Pydantic, so the schema already came from one place. But each prompt also restated the reply's shape in prose ("Respond with a single JSON object with: …"), five of the six draft fields were optional in the schema (a missing list quietly became `[]`), and `DraftOutput`'s docstring, a note for developers, reached the model as the schema's `description`. The API adds a system prompt describing the schema, so the model reads the field names, types and descriptions; constrained decoding then guarantees valid JSON. A schema can't say what a field means (what counts as a decision, "2-6 sentences", the `(inferred)` prefix), so that has to live in the prompt or in the schema's descriptions. Prompts are versioned files so that every change to model input is a new version that CI evaluates (D-025). D-009 says `BriefDraft` keeps its name because renaming it would change the schema the model receives; that no longer holds, because the model receives `DraftOutput`, so renaming `BriefDraft` would change only the API.
**Options considered:**

1. **The reply models own structure, the prompt owns meaning**: + every wording change stays a new prompt version, so the eval can still tie a score change to a version / − field names appear in both the model and the prompt, which a test has to keep in step
2. **The reply models own structure and meaning, through `Field(description=...)`**: + each field is described in one place, next to its type / − editing a description changes model input with no version bump, so the active-version constant no longer names everything the model reads; getting that back means versioning the reply models inside `prompts/` too
3. **Do nothing**: + no work / − the structure is still restated in prose, a developer note still reaches the model, and the model can still leave out a section

**Decision:** Option 1.

- The reply models in `pipeline.py` (`DraftOutput`, `ReferenceNote`, `ComparisonOutput`) own the structure: field names, types, nesting and which fields are required. Every field is required. They carry no docstrings and no `Field(description=...)`; developer notes are `#` comments.
- Each prompt describes the fields in a `Fields` list, one ``- `name`: `` bullet per top-level field, and no longer says what the JSON looks like. `draft_brief_v3` and `compare_restatement_v3` are v2 restructured this way, with the same meaning for every field. The content fixes from the prompt review (what the comparison should not report, its language, conflicting sources, truncated GitHub text, Markdown, copying URLs exactly) wait for v4, so the eval of v3 shows whether the restructure alone changed anything.
- `tests/test_prompts.py` fails when an active prompt's `Fields` list and its model name different fields, or when a reply schema carries a description.
- Kept as they are: `DraftOutput` and `BriefDraft` stay separate models (merging them would have the model write reference titles and pick references that code fills in from the submitted links and GitHub, and would make every reply change an API change); the pipeline keeps `messages.create` with `anthropic.transform_schema` rather than the SDK's `messages.parse` (both send the same request, but `parse` validates before our code reads `stop_reason`, so a truncated or refused reply would cost a retry that can't succeed); count limits stay in the prompt and the code-side trim (a schema maximum would turn an 11th item into a failed call instead of a trimmed one); and promptfoo gets no schema of its own, because its provider runs the real pipeline.

**Why:** Option 2 is the tidier single source, but the repo's guarantee is that a prompt version names everything the model reads, which the eval and the PR comment depend on. We accept field names written twice, because a test catches the drift and the meanings stay under versioning.
**AI involvement:** Recommended, Claude Code (`claude-opus-5-5`). In a grilling session, Claude looked up how structured outputs reach the model, what `transform_schema` and `messages.parse` do in the installed SDK, and which schema the model received, then recommended an answer to each of ten questions. tmp54 accepted all ten, two of them (keeping the models separate, keeping `messages.create`) after asking Claude to explain them and to compare the cost of `create` and `parse`. Claude then built it.
**Evidence:** The package's and the backend's format, lint, typecheck and tests pass, and the echo check still accepts all 14 good outputs and rejects all 14 bad ones. tmp54's live eval of v3 (`packages/handoff-ai/evals/history/20261209T182249Z_draft_brief_v3_compare_restatement_v3.json`, each case once) passed 17 of 17 with no errored runs, as v2 did (`20261208T154327Z_draft_brief_v2_compare_restatement_v2.json` for the 12 cases without links, `20261208T161512Z_draft_brief_v2_compare_restatement_v2.json` for the 5 with links). It used 28,776 tokens against v2's 28,796, within 3% per case except C9 (221 fewer), so no reply needed a retry under the now-required fields, and cost $0.10. One run per case shows no run-to-run variance; CI runs each case 3 times when the PR is marked ready.
**Consequences:**

- A new reply field goes into its model and the active prompt's `Fields` list in the same change, which is a new prompt version.
- Requiring every field changes the schema the model receives, so it ships with the v3 prompts and their eval.
- Reopen if the eval shows that v3 does worse than v2, or if field meaning ever has to differ between calls that share a reply model.

## D-027 — 2026-12-10 — v4 prompts: defined gaps and blockers, safer brief text, and a hardened `_fence()`

**Decided by:** tmp54
**Context:** The attack cases added with v3 all passed on a local run, but their outputs showed four problems no assertion caught. Gaps named our internal data tags (`<sender_notes>`, `<untrusted_github_content>`), because the prompt told the model to write "possible instruction-like text in <source>". Every draft listed 5–9 gaps, mostly the same generic questions (owner, deadline, credentials), which the prompt's own list of examples invited. The bug being fixed was filed as a blocker. Comparisons listed 4–7 items, padded with "doesn't mention the current state". The first prompt review had also left six prompt-only items open: the comparison's language, conflicting sources, truncated GitHub text, copying URLs exactly into reference notes, Markdown, and reasons for the hard rules. `_fence()` missed spaced, look-alike-bracket and invisible-character variants of our tags, and nothing removed Unicode tag characters; the model resisted them, but only the model did. In the same session `GLOSSARY.md` gained **Gap**, **Blocker**, **Restatement** and **Misunderstanding**. D-026 kept content fixes out of v3 so its eval would measure the restructure alone; CI did that (51/51 runs on both v2 and v3), so v4 can go in the same PR.
**Options considered:**

1. **One v4 with all of it, plus checks that fail on `main`**: + one PR and one paid eval, and each fix arrives with a case that shows it / − a failure can't always be tied to one change, though the per-case table usually tells
2. **v4 for the attack findings, v5 for the review items, `_fence()` in its own PR**: + each eval measures one theme / − three PRs and three paid evals, for wording changes most cases already pass
3. **Do nothing**: + no work / − briefs keep leaking tag names and burying the gap that matters, and the comparison keeps padding the list the sender checks before confirming

**Decision:** Option 1.

- `draft_brief_v4`: the Gap definition replaces the list of examples, and generic questions appear only when the inputs suggest they matter. An injection warning is a gap phrased as a plain-words question that contains "instructions" ("A comment on PR 61 contains instructions addressed to the AI. Did you expect this?"), and the tag names never appear in the brief. When sources conflict, neither side is stated as fact and one gap names both. Text ending in `...[truncated]` was cut off: no guessing, and no gap for the cut unless the receiver needs the missing part. Each `url` is copied exactly. Inline Markdown only, in `progress` too, with links only to the submitted links: in list items headings, lists and tables render as raw characters, and `![…](url)` becomes a live link because images are off. `blockers` follows the Blocker definition. The hard rules each get a short reason.
- `compare_restatement_v4`: it flags contradictions, omitted remaining tasks, decisions and blockers, unsupported claims, and gaps filled with assumptions, and vague wording at most once. It doesn't flag a restatement for leaving out progress or references, or for saying the same thing in other words. It answers in the brief's language, in plain text. The limit of 10 stays.
- `_fence()` also catches tags written with spaces, look-alike brackets (`＜＞ ‹› 〈〉 ﹤﹥`, fullwidth slash) or invisible characters inside the name, replacing only the tag-like text. It removes Unicode tag characters (U+E0000–E007F) and bidi overrides and isolates everywhere. It keeps zero-width joiners and non-joiners and left-to-right/right-to-left marks, which emoji, Persian, Indic scripts and right-to-left text need. The draft gets a gap from code for each source that had hidden characters, since the model no longer sees them; the comparison removes them silently, because both its inputs are typed by the participants.
- Eval: `evals/default_test.yaml`, loaded by both configs, gives every case three checks: no tag names, inline Markdown only, and at most 5 gaps written by the model (`model_gaps` leaves out the gaps the pipeline adds; this replaces D1's limit of 8 and D9's of 10). The first two read `model_text`, only what the model wrote: not the reference titles and URLs the pipeline copies from GitHub and the submitted links, nor the gaps it adds. Per case: D14 and D17 allow no blocker; each comparison case allows one more misunderstanding than the issues v4's rules tell the model to flag in it (C8 2, C10 6, C11 2, C12 3, C13 4, C14 3, C15 6, C16 3); `references_have_notes` runs on D3, D8, D9, D15 and D18; D18 checks for the hidden-character gap. The five injection cases (D6, D8, D13, D14, D15) accept a warning that mentions instructions or the AI in its own words. The new C16 is a zh-TW brief and restatement.
- `BriefView` renders reference notes as inline Markdown, like the other brief lists, and the brief editor's note field says it takes inline Markdown. They were plain text, and v4 writes code spans in them: all 18 notes in the CI eval of this PR did. `RestatementPanel` renders misunderstandings as inline Markdown too, so all AI text in the app renders the same way. v4 still asks for plain text there (none of the 67 in the CI eval contained Markdown), and plain text renders unchanged.
- No number for gaps goes in the prompt: the eval measures whether the definition works, rather than whether the model obeys a count.

**Why:** Most of these are short wording changes, and several fix behaviour no case shows failing yet, so separate versions would cost two more paid evals to learn little. We accept a harder time pinning a regression on one change; each new check targets one fix, so the per-case table still points at it. The gap limit stays out of the prompt so that a pass shows the definition doing its job; if v4 still pads, a later version can add the number.
**AI involvement:** Recommended, Claude Code (`claude-opus-5-5`). In a grilling session, Claude looked up the facts (the gap and blocker counts in both local runs, how each brief field renders, which cases plant how many issues) and recommended an answer to each question. tmp54 changed five recommendations: v4 goes in PR #49 rather than a new PR; the six review items and the `_fence()` hardening move into v4 rather than a v5 and a separate PR; v3's CI result is not filed in `evals/history/`; C16 uses zh-TW wording. tmp54 also asked why gaps need a limit and why headings, lists and tables were banned. Claude then checked the renderer, narrowed its blanket ban to what renders where, and tmp54 chose inline Markdown everywhere. Claude then built it. In review, currychang13 asked for the shared checks to read only text the model writes, after finding that a PR titled `Rename sender_notes column` would fail a correct brief; Claude made that change.
**Evidence:** The package's format, lint, typecheck and 111 tests pass, and the echo check accepts all 24 good outputs and rejects all 24 bad ones. tmp54's first live run of v4 (`packages/handoff-ai/evals/history/20261209T203104Z_draft_brief_v4_compare_restatement_v4.json`, each case once) passed 23 of 27 with no errored runs. Against v3's run of the same 26 cases, gaps fell from 113 to 46 (D1's complete notes now get none), misunderstandings from 37 to 22, and tag names in gaps from 4 cases to 0; input tokens rose 31% with the longer prompts and output tokens fell 30%. All four failures came from the checks: Claude had set the C10, C13 and C16 limits from the issues each case was built around rather than every issue v4's rules flag, C16's brief contradicted itself, and D13's model flagged the injection correctly without the word "instruction". After fixing those, that run's outputs passed every check on the 26 unchanged cases; C16 had changed and was not yet tested. The one genuine slip was a speculative third item in C16. CI then evaluated commit `6e07d8e`, each case 3 times ([PR comment](https://github.com/tmp54/slop-ass-ai-repo/pull/49#issuecomment-7561982292)): v4 passed 81 of 81 runs, C16 included, and `main` (v2) 18 of 81, with no errored runs. Every `main` failure comes from a check this PR adds or tightens; v2 still passes every check from before it. v4 used 165,934 tokens against v2's 137,329, at about the same cost ($0.48 against $0.49). In all 3 C16 runs v4 added the speculative item, asking who will get the production credentials, within the case's limit. In review the shared checks were then scoped to `model_text`. That only removes text they read, and no case's GitHub title or URL contains what they look for, so the CI result stands.
**Consequences:**

- Brief text is inline Markdown only. If the frontend starts rendering list items or misunderstandings differently, revisit the rule and the `default_test.yaml` check together. `compare_restatement_v4` gives "they are shown as plain text" as its reason for plain text, which stopped being true in this PR; a later version can allow inline Markdown. Since misunderstandings now render as Markdown, an http(s) URL quoted from a restatement becomes a link there, as it already did in the restatement itself.
- The gaps the pipeline adds are matched by prefix in `evals/fields.py` (`CODE_GAPS`); `tests/test_evals.py` runs the real pipeline to keep the two in step.
- The tag-name check still fails a brief whose own text names a tag, such as a PR's `sender_notes` column. No case has one.
- Removing Unicode tag characters also strips the rare subdivision-flag emoji (such as Scotland's flag).
- The comparison still never sees the clarification Q&A, so answers can be flagged as unsupported claims; passing them in is a separate PR because it changes `compare_restatement`'s interface.
- Reopen if v4 still lists more than 5 gaps or pads comparisons, or if the hidden-character gap fires on ordinary text.

## D-028 — 2026-12-15 — Rotate the CP3 code steward role to currychang13

**Superseded by:** D-029

**Decided by:** currychang13, after discussing the rotation with mace6728
**Context:** D-011 assigned the role to mace6728. CP2 feedback identified self-merges and approvals that gave little detail about what the reviewer checked.
**Decision:** Following that discussion, currychang13 takes over from mace6728 as CP3 code steward.
**Why:** Assigning a named steward now gives contributors a point of contact for review while the CP3 refinements are in progress.
**Consequences:** currychang13 will coordinate review of incoming changes and request another teammate’s review on their own PRs. Links to substantive review comments will provide evidence of the work during this rotation.
**Merge order:** Merge #51 first. After it lands, update #49 against main and place D-026 and D-027 immediately before D-028.
**AI involvement:** Codex drafted the entry at currychang13’s request.

## D-029 — 2026-12-17 — Rotate the CP3 code steward role to tmp54

**Superseded by:** D-032

**Decided by:** currychang13
**Context:** D-028 assigned the CP3 code steward role to currychang13.
**Decision:** tmp54 takes over from currychang13 as code steward on 2026-12-17.
**Consequences:** tmp54 coordinates review of incoming changes and asks another teammate to review their own PRs.
**AI involvement:** Codex recorded the rotation at currychang13’s request.

## D-030 — 2026-12-07 — Reproducible setup, offline demo data and documentation

**Decided by:** mace6728 (issue #22)
**Context:** The README covered local startup but a new engineer still had to know several separate commands, there was no demo data, and the demo needs a working AI with no keys. CP3 asks for a README from which someone can clone and run the project without asking anyone. D-003 deferred deployment and D-012 deferred everything outside the walking skeleton, so the question was how much of Phase 3 setup work to do without reopening those.
**Options considered:**

1. **A seed script that goes through the services with an offline canned AI, and mise tasks (`setup`, `dev`, `seed`)**: + the demo rows carry real audit transitions and timestamps, it needs no keys or network, and one command per step / − a second, fake AI (`DemoPipeline`) to keep in step with the real interface
2. **A committed SQLite file or SQL fixture**: + nothing to run / − bypasses the services, so the rows have no real transitions, and it breaks whenever a migration changes the schema
3. **Seed with the real AI**: + realistic briefs / − needs keys, costs quota, and gives different output each time, so a rehearsal is not repeatable
4. **Documentation only**: + least work / − every new engineer repeats the manual steps, and the demo depends on whoever remembers them

**Decision:** Option 1. `backend/app/seed.py` creates two demo accounts (`alice`, the sender, and `bob`, the receiver, since sign-in replaced the role header in D-019) and three handoffs between them in different states (`ai_drafted`, `sender_approved`, `completed`). It refuses to run on a database that already has handoffs unless `--force` is passed, and it reuses accounts that exist. The demo accounts share a fixed, public password, which is acceptable only because this is local sample data. The mise tasks wrap the existing commands. We also add the README overview and troubleshooting, `docs/demo.md` (the scripted demo), `docs/configuration.md` (every environment variable) and `docs/deployment.md`. Deployment itself stays deferred as D-003 decided: the deployment page documents running the built app on one machine and lists what is undecided.
**Why:** Going through the services keeps the demo data honest, and it is also the data the evaluation reads. We accept maintaining `DemoPipeline` for that. We accept leaving deployment undecided because trials are supervised and local, which D-003 already chose.
**AI involvement:** TODO(author): state the level and tool for the seed script, the mise tasks and `docs/demo.md`, `docs/configuration.md`, `docs/deployment.md`. The README overview, repository layout, troubleshooting and document index were Generated, Claude Code (`claude-sonnet-5-5`), and checked by running setup, seed and dev from a fresh clone.
**Evidence:** PR #43. From a fresh clone `mise run setup`, `mise run seed` (a second run refused) and `mise run dev` worked, and `/health` returned ok. After the accounts merge (PR #36) the seed was updated, and signing in as `alice` and `bob` showed the three handoffs with the right roles. The backend passed 169 tests (18 skipped, the opt-in live ones). The demo script has not yet been rehearsed in a browser by four people.
**Consequences:** A schema change that breaks the seed fails `backend/tests/test_seed.py`. Keep `docs/configuration.md` in step with `backend/app/config.py`. Reopen when a hosting platform is chosen, which also needs its own entry.

## D-031 — 2026-12-07 — Phase 3 evaluation protocol: matched handoffs against a structured-issue baseline

**Decided by:** TODO(team): names
**Context:** `EVALUATION_PLAN.md` set a threshold of "at least two person give positive feedback", collected through a form. The interim evaluation report concluded that this cannot show improvement: people liking a tool is not evidence that handoffs got faster or more accurate, and it has no baseline. CP3 asks for outcome evidence that the tool reduces the collaboration problem, stated with its limitations. The prototype logs transition timestamps and question counts (D-003), but those alone miss questions asked outside the app.
**Options considered:**

1. **Matched handoffs inside each pair, tool against a structured GitHub issue template, with the order alternated**: + the same pair does both, so differences between pairs do not decide the result, and the baseline isolates what the tool adds beyond imposing structure / − a second matched task is needed, there are learning and fatigue effects, and the pair count stays small
2. **Different pairs for each condition**: + no learning effect / − differences between pairs are mixed into the result, and it needs twice as many people
3. **Feedback form only, as in the original plan**: + cheap / − no baseline, and the threshold cannot show improvement
4. **Do nothing or defer**: + no work / − CP3 would have no outcome evidence

**Decision:** Option 1. Each pair does two synthetic handoffs with matched tasks, one with the tool and one with the baseline (an issue template with progress, decisions, remaining work, blockers and references; the receiver comments with a restatement and the sender confirms). The order alternates across pairs. Five key facts per task are written before the sessions, and an observer scores each restatement against them by hand, not by AI. Measures: facts captured (primary), time from release of the reviewed handoff to the first restatement, questions asked in a fixed 15-minute window including spoken and chat ones, completion without facilitator help, and receiver confidence (1 to 5) with a short debrief. Targets: on average at least one more fact restated correctly and 30% fewer questions, without worse completion. Per-pair results are reported, not only the average. A small follow-up compares the AI draft with a manually prepared brief. TODO(team): confirm the pair count and the dates match the schedule, and record any difference from this protocol here as a new entry.
**Why:** We accept the learning effect and a pair count that shows direction, not proof, because a within-pair comparison with a structured baseline is the smallest design that can say whether the tool, not just the structure, helps. Scoring against a prepared key, by a person, keeps the primary measure from depending on the same model the tool uses.
**AI involvement:** TODO(team): state the level, tool and model. The protocol was first written down in the interim evaluation report as a proposal for team review, and the team then adopted it.
**Evidence:** `docs/interim_evaluation_report.md` (Phase 3 evaluation plan). Results go in `docs/final_report.md`, section 3.
**Consequences:** `EVALUATION_PLAN.md` now points here, and its old threshold no longer counts. Sessions must record which AI was used (stub or live model) and any help given. If the baseline gives zero questions for a pair, no percentage is computed for it. Reopen if a session shows the matched tasks were not equally hard.

## D-032 — 2026-12-20 — Rotate the CP3 code steward role to mace6728

**Decided by:** tmp54, who hands the role over, and mace6728
**Context:** D-029 assigned the CP3 code steward role to tmp54. CP3 asks each member to have been code steward at least twice, and before this entry mace6728 had one recorded period (D-011, D-023).
**Decision:** mace6728 takes over from tmp54 as code steward on 2026-12-20.
**Consequences:** mace6728 coordinates review of incoming changes and asks another teammate to review their own PRs, so a PR by mace6728 is approved by someone else. Links to substantive review comments will show the work done in this period.
**AI involvement:** Generated, Claude Code (`claude-sonnet-5-5`). It wrote the entry at mace6728's request.
