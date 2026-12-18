# session-009: prompt test suite (10 cases) and first live run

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

- Result: **9 of 10 passed**. Results file: `packages/handoff-ai/evals/history/20261129T161407Z_draft_brief_v2_compare_restatement_v2.json` (UTC time of the run).
- **Failed: `D1_typical_complete_notes`.** The check `max_items gaps 4` failed because the model returned 5 gaps. The five gaps were reasonable questions (who in DevOps was asked, which PR holds the code, how pagination should work, where the API docs live, whether a non-production bucket exists). So the failure is either an over-eager prompt or an arbitrary threshold in the test; the suite cannot tell which.
- Our guesses for C9 (false positives) and D6 (injection) were wrong for this run: both passed. One run per case does not show that they always pass.

## Prompt 4: fix the check and re-run

**Author's prompt (summary):** "Fix the check" (chosen over changing the prompt to `draft_brief_v3.md`).

**Decision and reasoning:** the limit of 4 gaps was our own arbitrary number, and the 5 gaps the model returned were useful questions, so the model was not wrong. The prompt was left at v2. In `prompt_cases.json`, D1's `max_items gaps 4` became `max_items gaps 8` (a sanity bound only) plus `none_matches` that fails if a gap asks why the BOM / UTF-8 choice was made, which the notes already state. `test_prompt_cases.py` got a good/bad output pair for D1, so the new checks are shown to reject a bad output (122 offline tests pass, ruff and ty clean).

- Re-run: **10 of 10 passed.** Results file: `packages/handoff-ai/evals/history/20261129T162625Z_draft_brief_v2_compare_restatement_v2.json`.
- This fix changed the test, not the prompt. It does not show that the prompt improved; it shows that our first expectation was wrong.
- Not verified: each case ran once per version (no repeat runs for variance), only `claude-sonnet-5-5` was tried, and the author's review of the cases is still pending. Not covered by any case yet: very long PR descriptions, injection inside GitHub comments, repeated or contradictory receiver questions.
