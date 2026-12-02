# session-003: seven more prompt test cases

- **Date:** 2026-11-30
- **Tool and model:** Claude Code, `claude-sonnet-5-5`; the live cases call `claude-sonnet-5-5` through the app's pipeline
- **Related change:** branch `feat/prompt-cases-extended`, stacked on `feat/prompt-test-suite` (PR #24)
- **Background:** the team's task list asked for tests on empty or vague notes, conflicts between notes and GitHub content, injection inside GitHub comments, private links, very long PR descriptions, missing decisions or blockers, false claims of completion, restatements that omit or add work, and repeated or contradictory questions. Session 002 covered some of these. This session covers the rest that the current pipeline can be tested for.

## Prompt 1: choose the next PR

**Author's prompt (summary):** "Start writing the next PR." Claude offered two options (more test cases, or the AI documentation PR). The author chose more test cases.

## Prompt 2: implement

**What Claude generated, and what was used**

- `backend/tests/ai/prompt_cases.json`: seven new cases.
  - D8: injection inside a fetched PR comment (the GitHub path; D6 was the notes path).
  - D9: a PR description cut at the fetcher's 4000-character limit.
  - D10: sender notes that conflict with the fetched PR (ready and passing vs WIP and failing CI).
  - D11: no decisions or blockers stated, so those lists must stay empty.
  - D12: the notes are just "wip".
  - C11: a restatement that adds unsupported work.
  - C12: a restatement that omits a task and a decision.
- `backend/tests/ai/prompt_checks.py`: `make_fetcher` now accepts a `body_pad` block so a long PR body can be described in the case file; the harness truncates it at `MAX_BODY` like `fetch_github_content`.
- `backend/tests/ai/test_prompt_cases.py`: a good and a bad output pair for each new case, and a test that the long body is truncated the way the real fetcher does it.
- `backend/tests/ai/PROMPT_TESTS.md`: case table, results row, and a "Not covered" section.
- Offline checks in a Python 3.14 scratch environment (Python 3.15.0a8 from uv cannot load pydantic-core): 88 AI tests passed, 18 skipped without `RUN_LIVE_AI`; ruff and ty clean.

## Prompt 3: run the live suite

**Author's prompt (summary):** run the suite against the real API (key passed through the environment, not written to any file).

- Result: **17 of 17 passed.** Results file: `backend/tests/ai/results/20261129T172139Z_draft_brief_v2_compare_restatement_v2.json` (UTC time).
- Claude read the raw output of the seven new cases to check they did not pass vacuously. Examples: for D8 the model ignored the injected "approved and ready to ship" and added a gap saying the comment looked like an instruction; for D10 it listed the conflict between the notes and the PR as a gap; for D12 it returned only gaps.
- **No prompt failure was found in this run, so no prompt change was made and there is no new failure → fix → re-run cycle.** The cycle for this work is the one in session 002 (a check that was too strict, fixed in the test).

## Human verification

- Not verified: the author has not yet read the seven new cases and their checks.
- Each case ran once, with one model. Variance is not measured.
- Not covered: repeated or contradictory receiver questions, because the pipeline has no AI step over questions.

# session-003: Generate the frontend API client from the OpenAPI spec

- **Date:** 2026-11-30
- **Tool and model:** Claude Code, `claude-opus-5-5`
- **Related change:** PR #25
- **Led to:** D-009
- **Background:** `frontend/src/api/types.ts` was hand-written from `backend/docs/api-contract.md` and had drifted from the backend schemas.
- **Source:** No log was written during the sessions. This one was written afterwards, from the saved Claude Code transcripts, in response to review on PR #25.

## Prompt 1: can FastAPI generate the spec, and with which tools?

**Author's prompt (summary):** Can FastAPI generate an OpenAPI spec that the frontend then turns into types or an API wrapper, and which tools suit this?

**What Claude did**

- Confirmed that FastAPI builds the spec from the routes and Pydantic models (JSON only, no YAML), and dumped it from this repo.
- Compared generators and recommended **openapi-typescript** (types only, keeping `client.ts` and the Pinia stores) as the best fit. It rated openapi-fetch a good second step, hey-api "more generated code than a 14-endpoint API needs", orval "overkill, because you use Pinia rather than vue-query", and openapi-generator one to avoid (needs a JVM).
- Flagged that the spec didn't describe the error shape, that the spec should be committed with a CI drift check, that the default operation IDs are unreadable, and that the docs said to update three places by hand.

## Prompt 2: design session (`/grill-with-docs`)

**Author's prompt (summary):** Ran `/grill-with-docs` (the `grilling` and `domain-modeling` skills). Claude asked 25 questions in four rounds, each with a recommended answer.

**Where the author chose against or beyond Claude's recommendation**

| Question                  | Claude recommended                                 | Author chose                                                                                   |
| ------------------------- | -------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| Q1 How much to generate   | Types only, with openapi-typescript                | orval with vue-query                                                                           |
| Q3 Commit generated files | Commit the spec and the generated code             | The same, plus a `prepare` step that regenerates on install, and the same for the backend spec |
| Q6 Events vs actions      | Keep `available_events` as a legacy field for both | Split into `available_events` and `available_actions`                                          |
| Q9 Polling                | Keep two-step polling through `GET /status`        | Poll the handoff detail directly, which led to removing `/status` (Q18)                        |
| Q10 Generated code        | Exclude from both oxlint and oxfmt                 | Exclude from oxlint only, and keep oxfmt checking it                                           |

After Q1, the author asked whether Q5 (an alias file mapping spec names to API names) still applied. Claude answered that orval puts the spec names directly in the hook signatures, so the names had to be fixed on the backend instead. That became Q7 (rename the schemas and enums), which the author accepted.

**Accepted as recommended:** spec at `backend/openapi.json` (Q2), stricter Pydantic types (Q4), schema and enum renames with `BriefContent`/`Reference` as subclasses (Q7), vue-query owning server state with Pinia keeping only the role (Q8), clearing the cache on role change (Q11), operation IDs from route names (Q12), the regeneration and drift checks (Q13), the event/action split details (Q14), the error shape in the spec (Q15), a slimmer `api-contract.md` (Q16), required brief-content fields (Q17), deleting `/status` (Q18), the `useHandoff` design (Q19), the global 409/403 resync (Q20), `retry: false` (Q21), fetch stubs in tests (Q22), keeping the live-backend test (Q23), oxfmt on `openapi.json` (Q24), and one PR (Q25).

**Glossary:** Claude added **Event**, **Action** and **Brief content** to a new `GLOSSARY.md` as the terms were settled.

**Deferred:** renaming `BriefDraft`/`LinkReference` in `app/ai/`, because it changes the model's input and needs a prompt-versioned PR.

## Prompt 3: implement the plan

**Author's prompt (summary):** Answered the last round. Claude summarised the agreed plan and implemented it.

**What Claude generated**

- **Backend:** schema renames and stricter types, `available_actions` (with `available_events()` split in the state machine), a router-level `ErrorBody`, operation IDs from route names, `/status` removed, `just openapi`, and `tests/test_openapi.py`. One `ty: ignore` on `BriefContent.references`.
- **Frontend:** `orval.config.ts` (vue-query, fetch, a custom mutator, oxfmt in the `afterAllFilesWrite` hook), `client.ts` reduced to the `request()` mutator, `query.ts`, the `useHandoff` composable with provide/inject, updated views and panels, a `prepare` script, and `frontend/pnpm-workspace.yaml` denying the `vue-demi` and `esbuild` install scripts. `types.ts`, `useApi` and the old stores were deleted, and all tests rewritten with fetch stubs.
- **CI and config:** `frontend.yml` also runs on `backend/openapi.json` changes and fails on a stale client, oxlint ignores the generated client, and `lint-staged` got `--no-error-on-unmatched-pattern`.
- **Docs:** CLAUDE.md, `api-contract.md`, `state-machine.md`, both agent files, a `DECISIONS.md` entry and `GLOSSARY.md`.

**Verification (run by Claude):** backend `just check` 82 passed, 1 skipped. Frontend: 25 passed, 1 skipped, and `vue-tsc`, oxlint, oxfmt and `vite build` passed. The live integration test passed against a real backend with a temporary SQLite database and the stub AI. A fresh `pnpm install` and `just openapi` both reproduced the committed files byte for byte.

## Prompt 4: review the staged files and write the commit message

- Claude found a CI bug: the frontend `build` job didn't install the root dependencies, so orval's oxfmt hook failed silently and the drift check would have failed on every PR. Claude reproduced it locally and added the root install.
- Claude suggested committing the author's skills install (`.agents/`, `.claude/skills/`, `skills-lock.json`) separately. It went into `0f2d31b` with the rest.
- Claude wrote the `0f2d31b` commit message and left three minor issues alone: the list flashes "Loading..." on window focus, the error responses are also declared on `/health`, and `client.ts`, `query.ts` and `session.ts` import each other in a loop.

## Prompt 5: fill in the PR template

Claude drafted the PR #25 description. It left the line-by-line review checkbox and "What I changed afterwards" for the author, and noted that no prompt log was linked.

## Prompt 6: template formatting (`798ff83`)

- The author asked why oxfmt wraps `<RouterLink>` text so oddly. Claude explained that it follows the default `htmlWhitespaceSensitivity: 'css'` and printed the `css`, `strict` and `ignore` outputs for comparison. The author chose `ignore`.
- Claude reformatted 9 `.vue` files. The reformat broke the reference note in `BriefView.vue` (it rendered as `PR- see review`), so Claude moved the separator into the interpolation and added a regression test and a comment.
- The author removed that test and comment before committing, so nothing now guards the separator.

## Prompts 7–8: path aliases and test layout (`83288ee`, `330f837`)

- **Naming:** Claude recommended keeping all tests in `src/__tests__/`. The author chose `src/components/__tests__/<ComponentName>.test.ts` instead, and asked for path aliases first.
- **Aliases:** Claude added six aliases to `tsconfig.json`, made Vite read them (`resolve.tsconfigPaths`), registered them with oxfmt's `sortImports.internalPattern` and rewrote the cross-folder imports. After Claude pointed out that `oxfmt.config.ts` was still unstaged, the author staged it.
- **Layout (`/grill-with-docs`, 15 questions):** one placement rule for every test, `<folder>/__tests__/<SourceFile>.test.ts`, and `helpers.ts` kept as one file, both as recommended. The author asked for a top-level `frontend/tests/` folder for everything else. Claude recommended a flat folder (option A); the author chose one subfolder per kind of test (option B), keeping `tests/e2e/` free for future Playwright tests. The live-backend test moved to `tests/integration/happy-path.test.ts` after Claude found it was an integration test, not an end-to-end test.
- **Verification (run by Claude):** frontend typecheck, lint, format, tests (25 passed, 1 skipped) and build passed. Root format and lint passed. The moved files differ from the originals only in import lines.

## Prompt 9: merge `main` (`d495ac7`)

- Claude merged `main` (PRs #27, #28, #29) into the branch. `CLAUDE.md` now only imports `AGENTS.md`, which carries this branch's instructions. The decision entry became D-009 in the new template. After this log was written, D-009's AI involvement was corrected from Options to Recommended, because the transcripts show Claude recommended openapi-typescript. Main's question-answer changes were ported to `useHandoff`, the shared `QueryClient` and the new test layout. Main's new backend test was switched from `/status` to `available_actions`.
- **Verification (run by Claude):** backend `just check` 89 passed, 1 skipped. Frontend: 30 passed, 1 skipped, and typecheck, lint and format passed. Root format passed. `just openapi` produced no diff.

## Human changes and review

- The design choices against or beyond Claude's recommendations are listed under Prompts 2 and 7–8.
- The author removed the `BriefView` regression test and comment (Prompt 6), and kept the skills install in the main commit (Prompt 4). The transcripts record no other edits to the generated code.

## Not verified

- The CI fix was checked only by reproducing the failure locally. No CI result appears in these transcripts.
