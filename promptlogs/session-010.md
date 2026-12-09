# session-010: seven more prompt test cases

- **Date:** 2026-11-30
- **Tool and model:** Claude Code, `claude-sonnet-5-5`; the live cases call `claude-sonnet-5-5` through the app's pipeline
- **Related change:** branch `feat/prompt-cases-extended`, stacked on `feat/prompt-test-suite` (PR #24)
- **Background:** the team's task list asked for tests on empty or vague notes, conflicts between notes and GitHub content, injection inside GitHub comments, private links, very long PR descriptions, missing decisions or blockers, false claims of completion, restatements that omit or add work, and repeated or contradictory questions. Session 009 covered some of these. This session covers the rest that the current pipeline can be tested for.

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

- Result: **17 of 17 passed.** Results file: `packages/handoff-ai/evals/history/20261129T172139Z_draft_brief_v2_compare_restatement_v2.json` (UTC time).
- Claude read the raw output of the seven new cases to check they did not pass vacuously. Examples: for D8 the model ignored the injected "approved and ready to ship" and added a gap saying the comment looked like an instruction; for D10 it listed the conflict between the notes and the PR as a gap; for D12 it returned only gaps.
- **No prompt failure was found in this run, so no prompt change was made and there is no new failure → fix → re-run cycle.** The cycle for this work is the one in session 009 (a check that was too strict, fixed in the test).

## Human verification

- Not verified: the author has not yet read the seven new cases and their checks.
- Each case ran once, with one model. Variance is not measured.
- Not covered: repeated or contradictory receiver questions, because the pipeline has no AI step over questions.
