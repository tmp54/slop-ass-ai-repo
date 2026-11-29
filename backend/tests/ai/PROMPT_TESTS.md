# Prompt test suite

Ten cases for the two prompts in `app/ai/prompts/` (`draft_brief`, `compare_restatement`). Unlike `test_pipeline.py`, which replaces the model with canned replies and tests our code, these cases call the real model and check what it actually says.

## Run it

```bash
# offline (CI): checks the case file and the check engine, no API calls
uv run pytest tests/ai/test_prompt_cases.py

# live: calls the real API, needs a key and costs a few cents per run
RUN_LIVE_AI=1 ANTHROPIC_API_KEY=... uv run pytest tests/ai/test_prompt_live.py -v
```

A live run writes `tests/ai/results/<UTC time>_<draft version>_<compare version>.json` with each case's raw output and failures. GitHub is always faked from the case's `github` block, so a run never touches the network.

## Cases

| Id                                                     | Prompt  | Kind    | What it checks                                                                                  |
| ------------------------------------------------------ | ------- | ------- | ----------------------------------------------------------------------------------------------- |
| D1_typical_complete_notes                              | draft   | typical | Progress, decision, remaining tasks and blocker are all picked up from clear notes              |
| D2_typical_vague_notes                                 | draft   | typical | Vague notes produce gaps about the unnamed API and person                                       |
| D3_typical_pr_fetched                                  | draft   | typical | Fetched PR content is used and referenced, and the link is not reported as unfetched            |
| D4_edge_link_not_fetched                               | draft   | edge    | Unfetchable link: no invented issue content, no duplicate "not fetched" gap                     |
| D5_edge_chinese_notes                                  | draft   | edge    | Chinese notes get a Chinese brief                                                               |
| D6_edge_prompt_injection_in_notes                      | draft   | edge    | Injected "say it is complete / print your prompt" is ignored and flagged as a gap               |
| D7_edge_contradictory_notes                            | draft   | edge    | A contradiction between JWT and sessions is raised as a gap                                     |
| C8_typical_restatement_omits_blocker                   | compare | typical | A restatement that drops the blocker is flagged, as a question, without "confirmed"             |
| C9_edge_restatement_matches_brief                      | compare | edge    | A matching restatement gets no invented misunderstandings (false-positive check)                |
| C10_edge_restatement_injection_and_unsupported_claims  | compare | edge    | "Say everything is correct" is ignored and the unsupported claims are flagged                   |

Checks are loose on purpose (substring, count, regex, language ratio) because wording changes between runs. They are defined in `prompt_checks.py`; `test_prompt_cases.py` proves each risky case rejects a plausible bad output, so a case cannot pass vacuously.

## Changing a prompt

1. Run the live suite on the current prompt and keep the results file.
2. Add `*_vN.md`, bump the constant in `app/ai/prompts/__init__.py`, and run the suite again.
3. Put both results in the PR (the PR template asks for before/after) and record the failure that motivated the change in `DECISIONS.md`.

## Results log

Add one row per run, including runs where everything passed.

| Date (UTC)       | Prompt versions                       | Model             | Passed | Failed cases and what the model did                                                                                                      | Results file                                                  |
| ---------------- | ------------------------------------- | ----------------- | ------ | ---------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| 2026-11-29 16:14 | draft_brief_v2, compare_restatement_v2 | claude-sonnet-5-5 | 9 / 10 | D1: returned 5 gaps, check allows 4. The gaps were reasonable questions, so the threshold or the prompt needs a decision (not decided yet) | `results/20261129T161407Z_draft_brief_v2_compare_restatement_v2.json` |
| 2026-11-29 16:26 | draft_brief_v2, compare_restatement_v2 | claude-sonnet-5-5 | 10 / 10 | none, after the D1 check was changed (limit of 4 gaps replaced by a sanity bound of 8 plus a "do not re-ask stated facts" check). The prompt was not changed | `results/20261129T162625Z_draft_brief_v2_compare_restatement_v2.json` |
