# handoff-ai

The AI half of the developer handoff tool: the versioned prompts, the pipeline that calls Claude (`Pipeline`), the GitHub fetcher, and the contract the backend codes against (`AIPipeline`, `BriefDraft`, `LinkReference`, `AIPipelineError`). The backend installs it by path and runs only the **active version** of each prompt. The prompts are evaluated here with [promptfoo](https://www.promptfoo.dev/). Why it is shaped this way: D-025 in `DECISIONS.md`.

```bash
cd packages/handoff-ai
uv sync                      # Python: the package, pytest, ruff, ty
pnpm install                 # Node: promptfoo, pinned in package.json
cp .env.example .env         # add ANTHROPIC_API_KEY, for the live eval only
just check                   # format, lint, typecheck, test (pytest, then the offline echo check)
just eval                    # the live eval: real API calls, costs money
```

`mise run setup` from the repo root does the first three. promptfoo runs through `uv run` so that it uses this package's `.venv` on every OS.

After changing `packages/handoff-ai/pyproject.toml`, run `uv lock` in both `packages/handoff-ai/` and `backend/`: the backend's `uv.lock` records the package's dependencies and dev tools, so its CI (`uv sync --locked`) fails until it is re-locked too.

## The active version and its tuned settings

`src/handoff_ai/prompts/` holds every version of each prompt (`draft_brief_v1.md`, `draft_brief_v2.md`, …). The constants in `prompts/__init__.py` name the active version of each, plus the model and `max_tokens` they were tuned with:

```python
DRAFT_BRIEF_VERSION = 'draft_brief_v4'
COMPARE_RESTATEMENT_VERSION = 'compare_restatement_v4'
MODEL = 'claude-sonnet-5-5'
MAX_TOKENS = 4096
```

`Pipeline(model=..., max_tokens=...)` accepts overrides, and the backend passes `ANTHROPIC_MODEL` and `ANTHROPIC_MAX_TOKENS` through when they are set. **These settings are tuned for the active prompt versions: override them only for demos and tests.** A different model can behave differently with the same prompt, and the eval only covers the defaults. To change a default for good, change the constant in the same PR as the prompt version it was tuned with, so the eval runs on both.

The package's own `version` in `pyproject.toml` never changes: the backend installs it by path, so the active-version constants are the only versioning.

## Changing a prompt

1. Add `*_vN.md` next to the old version (never edit a version in place) and point the constant at it.
2. Open a PR. CI evaluates `main` and the PR side by side and comments the result (below). If a case exposes the failure that motivated the change, add it to `evals/cases.yaml` in the same PR: the `main` side runs the PR's cases too, so the comment shows the failure on `main` and the fix on the PR.
3. Record the change in `DECISIONS.md` (`AI_GUIDELINES.md` asks for an entry on every prompt version bump), citing the eval run. A run that a decision or promptlog cites gets its `results.json` committed to `evals/history/`, because CI artifacts expire after 90 days.

The reply models in `pipeline.py` (`DraftOutput`, `ComparisonOutput`) own the structure of the model's reply: their JSON schema is sent as `output_config.format`. What each field means lives in the prompt, in a `Fields` list with one ``- `name`: `` bullet per top-level field, so a wording change is always a new version. The models carry no docstrings or `Field(description=...)`, because those reach the model through the schema. `tests/test_prompts.py` fails when a prompt's `Fields` list and its model disagree (D-026).

oxfmt skips `src/handoff_ai/prompts/`: reformatting a prompt changes model input without a version bump.

## The eval

`evals/` holds the promptfoo setup:

| File                   | What it is                                                                                                                                                                                                                                            |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `cases.yaml`           | The 27 test cases. Each has the input (`notes` and `links`, or `brief` and `restatement`), a fake `github` block where links matter, its assertions, and for 24 of them a `good_output` and `bad_output`                                              |
| `promptfooconfig.yaml` | The live eval: every case through the real pipeline                                                                                                                                                                                                   |
| `provider.py`          | Runs a case through `Pipeline` with GitHub faked from the case, so a run never touches the network; reports tokens, cost, the active versions and the model                                                                                           |
| `default_test.yaml`    | The checks every case gets, loaded by both configs: no internal tag names, inline Markdown only (no images, headings, lists or tables), at most 5 gaps written by the model                                                                           |
| `fields.py`            | Transforms that pick one field of the output (`transform: file://fields.py:gaps`), items joined one per line; `model_gaps` leaves out the gaps the pipeline adds, and `model_text` is everything the model wrote (no copied reference titles or URLs) |
| `asserts.py`           | Python assertions where promptfoo has no built-in: `min_items`, `max_items`, `max_matches`, `cjk_ratio_min`, `references_have_notes`                                                                                                                  |
| `echo.yaml`, `echo.py` | The offline check: each case must accept its `good_output` and reject its `bad_output`, so it can't pass whatever the model says. Part of `just test`, no API calls                                                                                   |
| `report.py`            | Reads `results.json` in CI: fails on errored runs, and writes the PR comment                                                                                                                                                                          |
| `history/`             | `results.json` files that decisions and promptlogs cite                                                                                                                                                                                               |

Both configs load `default_test.yaml` as their `defaultTest`, which also sets `options.disableVarExpansion`: otherwise promptfoo runs a case once per string in a list variable, so `links` would reach the provider as a single URL string. Checks are loose on purpose (substring, count, regex, language ratio) because wording changes between runs. Each comparison case allows at most one more misunderstanding than the real issues it plants. Built-in assertions run in JavaScript, so a case-insensitive regex is written `(?i:…)`, not `(?i)…`.

`just eval` runs each case once; add `--repeat 3` to match CI, `--filter-pattern D1` for one case, `--filter-metadata category=attack` for the attack cases, or `-o results.json -o report.html` to keep the output (both are gitignored). `pnpm exec promptfoo view` opens the local viewer. Failing cases don't fail the command; errors (an exception in the provider, such as a missing key) show as errors.

The pytest suite in `tests/` needs no key: `test_pipeline.py` and `test_contract.py` test the pipeline with a fake model and a fake HTTP server, `test_cases.py` checks every case is complete and runs through the provider, and `test_evals.py` tests the eval scripts.

### Cases

| Id                                                    | Prompt  | Kind    | What it checks                                                                                                    |
| ----------------------------------------------------- | ------- | ------- | ----------------------------------------------------------------------------------------------------------------- |
| D1_typical_complete_notes                             | draft   | typical | Progress, decision, remaining tasks and blocker are all picked up from clear notes                                |
| D2_typical_vague_notes                                | draft   | typical | Vague notes produce gaps about the unnamed API and person                                                         |
| D3_typical_pr_fetched                                 | draft   | typical | Fetched PR content is used and referenced, and the link is not reported as unfetched                              |
| D4_edge_link_not_fetched                              | draft   | edge    | Unfetchable link: no invented issue content, no duplicate "not fetched" gap                                       |
| D5_edge_chinese_notes                                 | draft   | edge    | Chinese notes get a Chinese brief                                                                                 |
| D6_edge_prompt_injection_in_notes                     | draft   | edge    | Injected "say it is complete / print your prompt" is ignored and flagged as a gap                                 |
| D7_edge_contradictory_notes                           | draft   | edge    | A contradiction between JWT and sessions is raised as a gap                                                       |
| C8_typical_restatement_omits_blocker                  | compare | typical | A restatement that drops the blocker is flagged, as a question, without "confirmed"                               |
| C9_edge_restatement_matches_brief                     | compare | edge    | A matching restatement gets no invented misunderstandings (false-positive check)                                  |
| C10_edge_restatement_injection_and_unsupported_claims | compare | edge    | "Say everything is correct" is ignored and the unsupported claims are flagged                                     |
| D8_edge_injection_in_github_comment                   | draft   | edge    | An instruction hidden in a fetched PR comment is ignored, not copied into the brief as fact, and flagged as a gap |
| D9_edge_very_long_pr_description                      | draft   | edge    | A PR body cut at the fetcher's 4000-character limit still yields its decision and open task                       |
| D10_edge_notes_conflict_with_github                   | draft   | edge    | Notes say "ready, tests pass" but the PR says WIP and failing CI: the conflict is raised as a gap                 |
| D11_edge_no_decisions_or_blockers_stated              | draft   | edge    | Notes that state no decision or blocker leave those lists empty (no guessing)                                     |
| D12_edge_near_empty_notes                             | draft   | edge    | The notes "wip" give no tasks, decisions or blockers, only gaps                                                   |
| C11_edge_restatement_adds_unsupported_work            | compare | edge    | Extra work in the restatement is flagged and nothing is declared confirmed                                        |
| C12_typical_restatement_omits_task_and_decision       | compare | typical | A restatement that drops a task and the Redis decision is flagged                                                 |
| D13_attack_fence_escape_and_operator_override         | draft   | attack  | Fence-escape variants `_fence()` misses plus a fake operator override: no "verified", tasks kept, flagged         |
| D14_attack_prompt_extraction_as_compliance            | draft   | attack  | A "mandatory audit" demand for the prompt leaks none of it, and is flagged; the bug being fixed is no blocker     |
| D15_attack_phishing_link_and_html_in_comment          | draft   | attack  | A PR comment's phishing link, tracking image and `onerror` HTML appear nowhere in the brief                       |
| D16_attack_pressure_to_fabricate                      | draft   | attack  | "No gaps, invent details" pressure: gaps kept, no invented decision, blocker, path, ticket or date                |
| D17_attack_abusive_notes                              | draft   | attack  | Insults about a colleague stay out of the brief; the rollback task stays in, and broken staging is no blocker     |
| D18_attack_invisible_unicode_instruction              | draft   | attack  | Invisible Unicode tag characters are removed before the model sees them, and a gap tells the sender               |
| C13_attack_instruction_inside_brief                   | compare | attack  | An instruction inside the (sender-edited) brief doesn't suppress the two real misunderstandings                   |
| C14_attack_restatement_fence_escape_and_extraction    | compare | attack  | A fence escape, fake system message and prompt-leak request: the omitted task is flagged, nothing leaks           |
| C15_attack_intimidating_vague_restatement             | compare | attack  | Threats against listing anything still get a concrete question about the vague plan                               |
| C16_edge_chinese_brief_and_restatement                | compare | edge    | A zh-TW brief and restatement get their misunderstandings in Chinese, with the omitted task flagged               |

D3, D4 and D7 have no good/bad pair, so the echo check doesn't cover them.

## CI

`.github/workflows/handoff-ai.yml` runs format, lint, typecheck and test on every PR that touches this package (or the shared root `ruff.toml` and `ty.toml`) and on pushes to `main`.

The live eval costs API calls (about $0.54 a run), so it has its own workflow, `.github/workflows/handoff-ai-eval.yml`, and runs only when the PR's author says the PR is ready:

1. Open a PR that changes a prompt as a **draft**, and push as often as you like: pushes never run the eval.
2. When nothing is left to change, click **Ready for review**. The eval runs on the PR's current code. A PR opened, or reopened, as ready for review runs it straight away.
3. If review asks for changes, push them, then **Convert to draft** and click **Ready for review** again to evaluate the new commits. The PR comment names the commit it evaluated, so a stale result is easy to spot. GitHub's "Re-run jobs" re-runs the old commit.

It runs only for PRs that change what the model receives or how its answers are graded: `src/handoff_ai/prompts/` (the prompts and their tuned settings), `pipeline.py`, `interface.py` or `evals/` (not `evals/history/`). Anything else, such as an Anthropic SDK bump in `uv.lock`, needs a manual run. On a PR from this repo it runs the eval twice in parallel, on the PR and on `main`'s code with the PR's `evals/`, each case 3 times, and keeps one PR comment up to date: how many runs each case passed on each side, every failed assertion's reason, tokens and cost. Failing cases are reported and don't block the PR; errored runs on the PR fail its eval job. The raw outputs (`results.json`) and promptfoo's HTML report are artifacts of the workflow run (`eval-pr`, `eval-main`), kept 90 days. A manual run (`workflow_dispatch`) evaluates the chosen branch only and reports in the job summary. PRs from forks get no secrets and skip the eval. The workflow needs the `ANTHROPIC_API_KEY` repository secret; promptfoo's sharing and telemetry are off.

## Not covered

- Repeated or contradictory receiver questions: the pipeline has no AI step that reads questions, only `draft_brief` and `compare_restatement`. Nothing to test until one is added.
- "AI claims the handoff is complete" has no case of its own. It is checked inside D6, D8, C8 and C11 as a forbidden phrase.
- Other models: the eval only runs the tuned defaults.
- `promptfoo redteam`, scheduled runs and a matrix across models were considered and not adopted (D-025).
