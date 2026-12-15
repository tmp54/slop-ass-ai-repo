# session-012: Plan the promptfoo integration and the `handoff-ai` package

- **Date:** 2026-12-08
- **Tool and model:** Claude Code, `claude-opus-5-5`
- **Related change:** branch `promptfoo-integration`. Planning only: the session wrote D-025 and this log, and no code.
- **Led to:** D-025
- **Background:** The `ponytail` plugin was active, so Claude kept its recommendations small. Prompt 1 ran the repo's `grill-with-docs` skill, which has Claude ask questions in rounds, with a recommendation on each, before anything is built.
- **Source:** Written by Claude at the end of the session.

## Prompt 1: plan the integration

**Author's prompt (summary):** `/grill-with-docs` "Integrate promptfoo to test the backend's system prompts and show the results in GitHub Actions when a prompt changes. Make a Python package under `packages/` that exports the prompts and related settings, which the backend installs; experiments and Actions live in the package. It may still manage promptfoo with a `package.json`, because the Python wrapper runs promptfoo through `npx`, which this pnpm repo can't control." While Claude was reading, the author added: "Move all of the AI testing from the backend into promptfoo. The backend should only import the decided version from the package."

**What Claude did:** read `backend/app/ai/`, the existing prompt test suite in `backend/tests/ai/` (`PROMPT_TESTS.md`, `prompt_cases.json`, `prompt_checks.py`, the offline and live tests), `backend/app/config.py`, the backend workflow, `GLOSSARY.md`, `DECISIONS.md` and `AI_GUIDELINES.md`. It pointed out that a suite already exists, that the model receives more than the system prompt (the user message built by `pipeline.py`, the output schema and the retry), and that `test_pipeline.py` and `test_contract.py` test our code with a fake client rather than the prompts.

## Prompts 2 to 7: four rounds of questions

**Author's prompts (summary):** answers to each round. The author asked for more detail on three questions before answering them: what happens to the existing tests (Q2), how else the code could reach the backend without a package (Q6), and where the remaining offline tests go (Q20).

| #   | Question                                 | Claude recommended                                                                                              | Author chose                                                                                                                                                                       |
| --- | ---------------------------------------- | --------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | What the package owns                    | The whole AI call (contract, `Pipeline`, fetcher, prompts), so the eval runs the production code path           | As recommended. The backend keeps `StubPipeline` and the loader                                                                                                                    |
| 2   | Tests of our code                        | Keep them in pytest, next to the code; only tests of model output go to promptfoo                               | Asked for the upsides and downsides, then as recommended                                                                                                                           |
| 3   | How the backend gets the decided version | Keep every prompt file plus one constant naming the active version                                              | As recommended                                                                                                                                                                     |
| 4   | Model and `max_tokens`                   | Fix them in the package and remove `ANTHROPIC_MODEL` and `ANTHROPIC_MAX_TOKENS`                                 | Defaults fixed in the package, overridable by the backend, with a README note that they are for demos and tests only. Claude then kept the two variables as optional overrides     |
| 5   | How the backend installs it              | Editable uv path dependency, not a uv workspace                                                                 | As recommended                                                                                                                                                                     |
| 6   | A fourth D-016 scope                     | Yes                                                                                                             | Asked how the code could be shared without a package; Claude compared five ways (table in D-025). Chose the package, and asked to share lint and typecheck config with the backend |
| 7   | CI trigger                               | PRs that touch the package and manual runs; report failing cases without blocking                               | As recommended                                                                                                                                                                     |
| 8   | Where results show                       | One PR comment plus the HTML report as an artifact, no promptfoo sharing, telemetry off                         | As recommended                                                                                                                                                                     |
| 9   | Terms                                    | "Active version", promptfoo's own words for the rest, nothing in `GLOSSARY.md`                                  | As recommended                                                                                                                                                                     |
| 10  | Porting the checks                       | Reuse `prompt_checks.py` as a promptfoo Python assertion                                                        | Rewrite them as built-in assertions, with Python where code is needed                                                                                                              |
| 11  | Old results files and log                | Move the three files, fix their links, stop the hand-kept log                                                   | As recommended                                                                                                                                                                     |
| 12  | What the CI eval compares                | Two parallel evals, `main` and the PR, in one comment                                                           | As recommended, and asked whether `main`'s result could be cached                                                                                                                  |
| 13  | Sharing lint and typecheck config        | Root `ruff.toml` and `ty.toml`, the same exact tool versions in both projects                                   | As recommended                                                                                                                                                                     |
| 14  | Fourth scope details                     | Own `justfile`, `package.json`, root scripts, lint-staged entries, one workflow                                 | As recommended                                                                                                                                                                     |
| 15  | Names and layout                         | `packages/handoff-ai/`, `handoff_ai`, `src/` layout with `uv_build`, `evals/` for promptfoo                     | As recommended                                                                                                                                                                     |
| 16  | How an assertion picks a field           | A Python transform per field                                                                                    | As recommended                                                                                                                                                                     |
| 17  | Proof that a case can't pass vacuously   | Keep the good/bad pairs, run offline through the `echo` provider                                                | As recommended                                                                                                                                                                     |
| 18  | Caching `main`'s result                  | GitHub Actions cache keyed on a hash of the eval's inputs, written by pushes to `main`                          | No cache: run both evals on every PR push                                                                                                                                          |
| 19  | Which cases the `main` side runs         | The PR's `evals/`, so a new case shows on both sides                                                            | As recommended                                                                                                                                                                     |
| 20  | Where the other offline tests go         | pytest in the package (suite shape, completeness, provider wiring, D9 truncation, unit tests of the assertions) | Asked for more detail, then as recommended                                                                                                                                         |
| 21  | Case file format                         | JSON, so pytest reads it without a dependency                                                                   | YAML, with PyYAML as a dev dependency                                                                                                                                              |
| 22  | Where local runs get the API key         | The package's own gitignored `.env`                                                                             | As recommended                                                                                                                                                                     |

The author also accepted five defaults Claude listed without a question each: the eval runs on every PR that touches the package; a manual run reports in the job summary; the PR comment is kept up to date with `gh`; the `main` side skips while `main` has no package; the eval skips on forks.

**What went wrong on the way:**

- Claude first said there were 13 good/bad pairs; counted, there are 14. D3, D4 and D7 have none, and `max_matches` is used only by D4, which is why the Python assertions need unit tests of their own.
- Claude first put the suite-shape checks in the echo check's script, then moved them to pytest, because the results rows only promise a test index and a prompt index.

## Prompt 8: write the records and check the open questions

**Author's prompt (summary):** Draft `DECISIONS.md` and the promptlog, and check what was still unverified before building.

**What Claude did:** wrote D-025 and this log, after probing each open question in a scratch folder outside the repo. No API calls were made; the probes used a fake provider and the `echo` provider.

| Question                                               | Result                                                                                                                                                                                                                     |
| ------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Does promptfoo run on Node 26?                         | Yes. promptfoo 0.126.0 declares `node: ^22.22.2 \|\| ^24.15.0 \|\| >=26` and ran on 26.14. 0.127.0 was 6 days old, under the repo's 7-day minimum release age, so 0.126.0 was used                                         |
| Does pnpm 12 install it?                               | Not by default: `ERR_PNPM_IGNORED_BUILDS` for `esbuild`. It installs once `esbuild: true` is under `allowBuilds` in `pnpm-workspace.yaml`, as in `frontend/`. No other dependency has a build script                       |
| Do Python field transforms work on a single assertion? | Yes: `transform: file://fields.py:gaps`. A Python provider's object arrives as a `dict`, and the `echo` provider's output as a `str`, so the transforms parse JSON when given a string                                     |
| Python assertions with `config`                        | Work: `file://asserts.py:min_items` with `config: { field: gaps, n: 2 }`, returning `pass`, `score` and `reason`                                                                                                           |
| Regexes                                                | `(?i:…)` works in `regex` and `not-regex`. With items joined by newlines, `not-regex 'API.*Sam'` passed on two separate items, so a pattern does not run from one item into the next                                       |
| Exit code when cases fail                              | 100. `PROMPTFOO_FAILED_TEST_EXIT_CODE=0` makes it 0, but a provider that raises then also exits 0. Its row has `failureReason` 2 and an `error`, against 1 for a failed assertion, so CI must check the rows               |
| Results rows                                           | Each JSONL row has `testIdx`, `promptIdx`, `success`, `failureReason`, `testCase` (with `metadata`) and `gradingResult.componentResults`                                                                                   |
| Unknown assertion types                                | Not rejected when the config loads: each row errors with "Unknown assertion type" at run time. The pytest test of the case file should check the types                                                                     |
| `.env`                                                 | promptfoo loads a `.env` from the folder it runs in, and the provider's subprocess sees the variables                                                                                                                      |
| Which Python promptfoo uses                            | Under `uv run`, the project's `.venv` (checked on macOS only)                                                                                                                                                              |
| Root `ruff.toml`                                       | ruff run in a subproject uses it, skipping a `pyproject.toml` without `[tool.ruff]`                                                                                                                                        |
| Root `ty.toml`                                         | ty run in a subproject applies its rules, and `[[overrides]]` paths are relative to the root. It finds the subproject's `.venv` only through `uv run`, which sets `VIRTUAL_ENV`; run bare, it resolved none of its imports |
| The PyPI wrapper                                       | Runs `npx promptfoo@latest`, or a global install. It has no setting for the package manager, only `PROMPTFOO_VERSION`                                                                                                      |

## Prompt 9: numbering

**Author's prompt (summary):** Don't check other PRs for decision and promptlog IDs; take the next one from the current repo state.

**What Claude did:** Claude had taken D-026 because open PR #45 uses D-024 and D-025. It renumbered the entry D-025, the next ID after `main`'s D-024. The log stays `session-012.md`.

## Prompts 10 and 11: promptfoo's CI/CD and GitHub Action docs

**Author's prompt (summary):** Read promptfoo's CI/CD guide and its GitHub Action page, and say which of their suggestions are still undecided.

**What Claude did:** read both pages, the README of `promptfoo/promptfoo-action` and the `eval --help` output of 0.126.0, and probed the cache and `--repeat` in the scratch folder. Most suggestions were already decided or don't apply: sharing and tags (Q8), quality gates (Q7), JUnit output (GitHub needs a third-party action to show it), the privacy variables `PROMPTFOO_STRIP_*` (the inputs are synthetic), `actions/setup-node` (the repo uses `mise-action`). Claude asked three more questions.

| #   | Question                                            | Claude recommended                                                                            | Author chose                                                                                     |
| --- | --------------------------------------------------- | --------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| 23  | Measuring variance between runs                     | One run per case in CI; `--repeat` locally when a case looks flaky                            | `--repeat 3` on every PR, with a longer timeout. Claude set the eval jobs' timeout to 10 minutes |
| 24  | `promptfoo redteam`, scheduled runs, a model matrix | Leave all three out and say so in D-025                                                       | As recommended                                                                                   |
| 25  | The official `promptfoo/promptfoo-action`           | Record it as rejected: it runs `npx promptfoo@latest` and evaluates only the current checkout | As recommended, and asked what `~/.cache/promptfoo` stores and whether caching it is worth it    |

**What Claude found:**

- `~/.cache/promptfoo` holds provider responses for 14 days (`PROMPTFOO_CACHE_TTL`). A Python provider's responses are written, but the key includes the run's eval ID, so two runs made two provider calls and nothing was read back. The key covers the provider script but not the package's code or prompts. So caching the folder saves nothing for this design, and D-025 runs promptfoo with `--no-cache`.
- `--repeat 3` turns each case into three results rows with their own `testIdx`, keeping the case's `description` and `metadata`, so the PR comment groups rows by `description`.

**Correction:** in the first round Claude said the official action shares results on promptfoo's servers by default. Its README says sharing is off unless `PROMPTFOO_API_KEY` or `PROMPTFOO_REMOTE_API_BASE_URL` is set. Q8's answer did not change. D-025 gives the action's real misfits instead.

## Prompts 12 and 13: what is kept on GitHub

**Author's prompt (summary):** Are promptfoo's outputs decided to be kept on GitHub as artifacts? Then: will later runs overwrite artifacts named `eval-main` and `eval-pr`, and which GitHub settings need changing?

**What Claude did:** checked the repo through `gh`: it is public, artifact retention is 90 days (the most a public repo allows), Actions allows all actions, the default token is read-only, fork PRs from first-time contributors need approval, there are no Actions secrets, and the `main` ruleset blocks deletion and force pushes and requires one approving review but no status checks. It asked two questions.

| #   | Question                   | Claude recommended                                                                                                                  | Author chose                             |
| --- | -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------- |
| 26  | Which outputs are uploaded | `results.json` and `report.html` from both sides, with `if: always()`, named `eval-main` and `eval-pr`; nothing from the echo check | As recommended                           |
| 27  | What lasts after 90 days   | Commit `results.json` for runs that a decision or log cites, and list failure reasons in the PR comment                             | As recommended, and asked about settings |

On overwriting: artifacts belong to a workflow run, and every push starts a new run, so a later push never replaces an earlier run's artifacts. Within one run, a second upload under the same name fails with a 409 unless `overwrite: true` is set. Whether re-running a failed job collides with the first attempt's artifact is not documented, so D-025 sets `overwrite: true`. Putting `github.run_attempt` in the name would break the comment job instead, because the eval job that didn't fail is not re-run and keeps its first-attempt name.

On settings: the only change is an `ANTHROPIC_API_KEY` repository secret. Claude also suggested a separate Anthropic key for CI with a spending limit set in the Anthropic Console, since any workflow run on the public repo can use the secret.

## Prompts 14 to 16: the last questions, then the build

**Author's prompts (summary):** Are there still undecided questions? Then: Q28 (b), yes to both defaults, "let's start building it".

| #   | Question                         | Claude recommended                                                        | Author chose                                                 |
| --- | -------------------------------- | ------------------------------------------------------------------------- | ------------------------------------------------------------ |
| 28  | Seeing what the eval costs       | A separate CI key whose spend the Anthropic Console shows; no code change | (b): `Pipeline` reports token usage, and the eval shows cost |
| -   | `mise run setup` and the package | Also install the package and copy its `.env.example`                      | As recommended                                               |
| -   | The package's own version        | Never bumped; the active-version constants are the only versioning        | As recommended                                               |

**What Claude built:**

- `packages/handoff-ai/`: `interface.py`, `github.py` and the prompts moved with `git mv`; `pipeline.py` takes the API key, GitHub token, timeout and the `model` / `max_tokens` overrides as arguments, with `MODEL` and `MAX_TOKENS` next to the active-version constants, and adds up `usage`. `pyproject.toml` (built with `uv_build`), `justfile`, `package.json` pinning promptfoo 0.126.0, `pnpm-workspace.yaml` allowing esbuild's build script, `.gitignore`, `.env.example` and a README that takes in `PROMPT_TESTS.md`.
- `evals/`: `cases.yaml`, converted from `prompt_cases.json` and the good/bad pairs in `test_prompt_cases.py` by a one-off script; `promptfooconfig.yaml`, `provider.py`, `fields.py`, `asserts.py`, `echo.yaml` with `echo.py`, and `report.py` for CI. The three results files moved to `evals/history/`.
- `tests/`: the moved `test_pipeline.py` and `test_contract.py`, plus `test_cases.py` and `test_evals.py`.
- Backend: `app/ai/interface.py` keeps the loader and wrappers, `app/ai/pipeline.py` is a subclass of `handoff_ai.Pipeline` that passes in the backend's settings, imports point at `handoff_ai`, `ANTHROPIC_MODEL` and `ANTHROPIC_MAX_TOKENS` default to unset, and `tests/test_ai.py` checks the overrides. `[tool.ruff]` and `[tool.ty]` became the root `ruff.toml` and `ty.toml`.
- Wiring: `.github/workflows/handoff-ai.yml`, `backend.yml`'s path filter, the root `package.json` scripts, lint-staged, the oxfmt prompt ignore and the mise setup task.
- Docs: `AGENTS.md`, `README.md`, `backend/README.md`, `docs/configuration.md`, `docs/prompt_documentation_card.md`, `docs/demo.md`, the PR template, D-025, and the results links in D-021, its unnumbered predecessor, and promptlogs 009 and 010.

**Choices Claude made without asking:**

- `AI_PIPELINE=app.ai.pipeline:Pipeline` keeps working: the backend's `Pipeline` is a subclass that reads its settings, so existing `.env` files and docs need no change.
- An unset `ANTHROPIC_MAX_TOKENS` is `0`, because the settings class cannot read an empty value as a number.
- The backend no longer lists `anthropic` itself; it comes with `handoff-ai`.
- `sample_note.md` moved to `docs/`, because `docs/demo.md` uses it, instead of being dropped with the live smoke test.
- The echo config loads only the cases with a good/bad pair through a Python test generator, so D3, D4 and D7 don't show up as errors.
- Prices for the cost figure are copied into `provider.py` (only `claude-sonnet-5-5`, $2 and $10 per million input and output tokens), marked as a shortcut to update by hand.
- `just eval` runs each case once; CI adds `--repeat 3`.
- The `justfile` exports `PROMPTFOO_DISABLE_TELEMETRY`, `PROMPTFOO_DISABLE_UPDATE` and `PROMPTFOO_FAILED_TEST_EXIT_CODE`, so they also hold where mise's environment is not loaded; the first two repeat what the author had added to `mise.toml`.
- The `main`-side eval step continues on error, so a PR that changes what the eval depends on gets a "not comparable" note instead of a failed job.
- `docs/interim_evaluation_report.md` and the older promptlogs keep their old paths, except for the results files, because they record what was run at the time.

**What went wrong on the way:**

- `backend/.env.example` could not be read: the permission settings deny it. If it sets `ANTHROPIC_MODEL` or `ANTHROPIC_MAX_TOKENS`, copying it overrides the tuned defaults, so it still needs a look.
- With its config at the repo root, ruff no longer read the target Python version from the backend's `requires-python`, and flagged the forward references in `models.py`. `ruff.toml` now sets `target-version = "py315"`.
- promptfoo fills a row's `error` field for failed assertions too, so `echo.py` and `report.py` tell errors apart by `failureReason` 2.
- Claude's first `report.py` guessed a manual run from the run URL, which never contains `/pull/`; it now says only that one side was evaluated. A test of the comment first expected the wrong column order.

**Verification (run by Claude):** no API call was made.

- Backend, frontend and handoff-ai format, lint and typecheck pass, and jactionlint finds nothing in the workflows. Tests: 83 backend, 89 frontend (1 skipped, the live-backend test), 73 handoff-ai.
- The echo check: all 14 good outputs accepted and all 14 bad outputs rejected, with no errors.
- The converted case file has the same 17 cases, inputs and 60 checks as `prompt_cases.json`.
- The live config run without a key, limited to 3 cases: every run errored with `ANTHROPIC_API_KEY is not set`, `report.py errors` exited 1, and the comment listed the errors. So promptfoo runs the provider from the package's `.venv`, and CI would fail the job.
- `uv sync --locked` passes for both projects, and so does `pnpm install --frozen-lockfile` in the package.

## Prompt 17: the first live run

**Author's prompt (summary):** The author ran `just test` and `just eval`; are there things to change?

**What Claude did:** read the author's run from promptfoo's local store (`promptfoo export eval`) instead of calling the API again, and re-ran `just test`, which needs no key.

- `just test` passed. The live run passed **13 of 17**. The 4 failures, D3, D8, D9 and D10, are exactly the draft cases with a GitHub link, and D9 returned 42 gaps. promptfoo runs a case once per string in a list variable (`generateVarCombinations` in its source), so `links: ['https://github.com/acme/app/pull/40']` reached the provider as a bare string, and the pipeline treated each character as an unfetchable link. The model never saw the faked GitHub content. D4 passed only by accident, and D1 and D2 were unaffected because their `links` is empty. Claude's pytest called the provider with the YAML's own lists, so it could not catch this.
- Fix: both configs set `defaultTest.options.disableVarExpansion: true`, which a scratch-folder probe showed keeps a two-link list whole. The provider now raises `TypeError` on a `links` that isn't a list, so the same mistake becomes an errored run that fails CI, with a test for it. `just check` passes, now with 74 package tests.
- Cost and time from the run: 17 calls took 54 seconds at 4 at a time (5 to 14 seconds each), used 26,667 tokens (22,039 input, 4,628 output) and cost $0.09. A PR push, 102 calls, should cost about $0.54, and one eval job's 51 calls should take about 2.7 minutes plus setup.
- The run is committed as `packages/handoff-ai/evals/history/20261208T154327Z_draft_brief_v2_compare_restatement_v2.json` because this log and D-025 cite it, with promptfoo's `basePath`, which held the author's home folder, replaced by the repo-relative path. It is 187 KB for 17 rows.

## Prompt 18: a regex argument broke `just eval`

**Author's prompt (summary):** `just eval --filter-pattern "D3|D4|D8|D9|D10"` printed `sh: D4: command not found` and the same for D8, D9 and D10.

**What Claude did:** the `eval *args` recipe pasted its arguments into the shell command unquoted, so the shell read `|` as a pipe. promptfoo's store showed both attempts recorded 0 rows, so nothing was spent. The recipe now uses just's `[positional-arguments]` and passes `"$@"`. A pattern that matches no case reached promptfoo intact, and a run with `--repeat 3` and two `-o` outputs wrote both files. Neither check called the API.

## Prompt 19: the re-run

**Author's prompt (summary):** The author ran `just eval --filter-pattern "D3|D4|D8|D9|D10"`; they all passed.

**What Claude did:** read the run from promptfoo's store. **5 of 5 passed**, in 19 seconds for $0.04. `links` reached the provider as a list, and every output used its faked GitHub content: the references carry the PR titles; D4 has one `content not fetched` gap, for the private issue only; D8 flags the instruction in the PR comment as ignored; D9 uses the truncated PR body; D10 asks whether the notes or the PR's "WIP, CI failing" are current. The run is committed as `packages/handoff-ai/evals/history/20261208T161512Z_draft_brief_v2_compare_restatement_v2.json`, with `basePath` made repo-relative, and D-025 cites it.

## Prompts 20 to 25: `backend/.env.example`, the API contract doc, and finishing up

**Author's prompts (summary):** Check `backend/.env.example` again. The author then ran `grep` on it, asked Claude to revert its edit of the log line about it, asked what was still open before the commit, and asked for this section and an updated `backend/.env`.

**What Claude did:**

- Still could not read `backend/.env.example`: the author's user-level settings deny `Read(**/.env*)` and `Edit(**/.env*)`, and Claude did not work around them. Claude pointed out that it had written `packages/handoff-ai/.env.example` with `printf`, which the `Edit` rule would have blocked through the Edit tool.
- The author's `grep` showed that lines 12 and 14 set `ANTHROPIC_MODEL=claude-sonnet-5-5` and `ANTHROPIC_MAX_TOKENS=4096`. They equal today's defaults, but they pin them as overrides in every `.env` copied from the file, so a later change to `MODEL` or `MAX_TOKENS` would not reach those backends. Claude gave the author replacement lines for `backend/.env.example` and `backend/.env`: `ANTHROPIC_TIMEOUT_SECONDS` stays, and the two overrides become comments. The lines stay commented out rather than empty, because an empty `ANTHROPIC_MAX_TOKENS=` fails to parse as a number. The author makes these edits, since the deny rule covers Claude.
- Found that `backend/docs/api-contract.md` still placed the AI contract in `backend/app/ai/interface.py`. It now points at `handoff_ai` and at the backend's `Pipeline` subclass.
- Listed what was still open before the commit: the `.env` edits; whether to keep `packages/handoff-ai/.env.example`; the author's own earlier changes in `mise.toml` and `mise.lock`; staging with `git add -A` so the moves are recorded as renames; the `ANTHROPIC_API_KEY` repository secret; and that this PR's comment shows only one side, because `main` has no package yet.

**Verification (run by Claude):** after the API contract fix, format, lint (with jactionlint), typecheck and tests pass in all four scopes.

## Prompt 26: the package's variables, and a warning for backend overrides

**Author's prompt (summary):** Are there other environment variables the package's `.env` could set? And could the backend log a warning or info when its model or max tokens are not the defaults?

**What Claude did:**

- Answered that `ANTHROPIC_API_KEY` is the only one the package's code reads, so its `.env.example` stays as it is. The eval fakes GitHub, so it needs no `GITHUB_TOKEN`. It always runs the tuned defaults. The `justfile` already exports promptfoo's settings, and promptfoo's `.env` loading does not override variables that are already set. `LOG_LEVEL` and `ANTHROPIC_BASE_URL` are for one-off debugging in the shell.
- The backend's `Pipeline` now logs a warning for `ANTHROPIC_MODEL` or `ANTHROPIC_MAX_TOKENS` when either differs from `MODEL` or `MAX_TOKENS` in `handoff_ai.prompts`. It is a warning, not info, because the backend configures no logging, and Python then prints only warnings and above. It fires when the pipeline is first built, on the first AI call, not at server start. A value equal to the tuned one stays quiet, but warns as soon as a later PR changes the default. `docs/configuration.md` and D-025 mention it.

**Verification (run by Claude):** backend `just check` passes with 84 tests. `tests/test_ai.py` checks that a differing model and token limit each produce one warning, and that unset or tuned values produce none. Run without any logging setup, `ANTHROPIC_MODEL=claude-haiku-5-5` printed the warning to stderr. It printed none for `max_tokens`, because the author's `backend/.env` still sets `ANTHROPIC_MAX_TOKENS=4096`, the tuned value.

## Prompts 27 and 28: run the eval only when what the model sees changes

**Author's prompt (summary):** When does the eval run? The author expected it to run only when a prompt version changes.

**What Claude did:** explained that the eval jobs inherited the workflow's broad path filter, so any PR touching the package ran them on every push, a README edit or a `mise.lock` bump included, at about $0.54 each. That was one of the defaults the author had accepted earlier. Claude asked two questions.

| #   | Question                    | Claude recommended                                                                                                                                                                               | Author chose   |
| --- | --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------- |
| 29  | What triggers the live eval | Changes to what the model receives or how it is graded: `prompts/`, `pipeline.py`, `interface.py`, `evals/`. Prompt versions alone would miss the message template, the schema and case-only PRs | As recommended |
| 30  | How to filter, per job      | A second workflow with its own `paths`, since GitHub filters per workflow; the alternative was a `git diff` gate job                                                                             | As recommended |

`.github/workflows/handoff-ai-eval.yml` now holds the eval jobs, unchanged, triggered by PRs that change those paths, by its own file (so a change to the workflow gets exercised), and by manual runs. `evals/history/` is excluded, so committing a cited run costs nothing. `handoff-ai.yml` keeps only the check jobs and no longer has a manual trigger. `AGENTS.md`, both READMEs, the prompt card and D-025 describe the split. GitHub checks a PR's whole diff, so once a PR changes one of the paths, every later push to it runs the eval again; D-025 records that, and that an Anthropic SDK bump in `uv.lock` is evaluated only by a manual run.

**Verification (run by Claude):** jactionlint passes on both workflows. The trigger has not run on GitHub.

## Prompts 29 and 30: the author decides when the eval runs

**Author's prompt (summary):** Can the eval run only when the PR author decides, for example once the PR is ready for review and nothing is left to change? And how can it be limited to contributors?

**What Claude did:** compared four triggers (ready for review, a label, a `/eval` comment command, a manual run with a PR number) and explained that only contributors can spend the key already: fork PRs get no secrets and the eval skips them, and only people with write access can push a branch, mark a PR ready or start a manual run.

| #   | Question                       | Claude recommended                                                                                                        | Author chose                             |
| --- | ------------------------------ | ------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------- |
| 31  | What triggers the eval         | Marking a PR ready for review (or opening or reopening it as ready); pushes don't; the comment names the evaluated commit | As recommended, and asked to document it |
| 32  | A second person approving runs | No: GitHub Environment reviewers would add a click on top of the author's decision                                        | As recommended                           |

`handoff-ai-eval.yml` now listens for `opened`, `reopened` and `ready_for_review` and skips drafts, still only for the Q29 paths. To evaluate commits pushed after review, the author converts the PR to draft and marks it ready again; GitHub's "Re-run jobs" would re-run the old commit. `report.py` takes `--sha`: the comment names the evaluated commit (the PR's head) and says how to re-run. The package README describes the draft, ready and re-run steps; the PR template, `AGENTS.md`, the root README, the prompt card and D-025 follow.

**Verification (run by Claude):** jactionlint passes, and the package's `just check` passes with 74 tests, the comment test now checking the commit line. Whether GitHub applies the path filter to the `ready_for_review` event has not been seen on GitHub.

## Prompts 31 and 32: review, and the fixes

**Author's prompt (summary):** `/ponytail:ponytail-review` on the staged change, then "fix all of them".

**What Claude found and fixed:**

1. The comment job downloaded the artifacts with `pattern: eval-*`. download-artifact's docs promise one folder per artifact only when several match, and on a PR where `main` isn't evaluated only `eval-pr` exists, so the comment could report no results. It now downloads each artifact by name into its own path, which the docs say lands directly there.
2. Changing `packages/handoff-ai/pyproject.toml` alone leaves the backend's `uv.lock` stale, because the backend's lock records the package's dependencies and dev tools. A scratch-folder copy confirmed it: changing only the package's ruff pin made `uv lock --check` fail in the backend. The package README and `AGENTS.md` now say to run `uv lock` in both projects.
3. When `main`'s eval failed before writing results, the comment blamed a manual run or a missing package. It now also names a failed eval, with a test.

**Verification (run by Claude):** jactionlint passes, and the package's `just check` passes.

## Not verified

- A full CI run: 51 calls per job against the 10-minute timeout and Anthropic's rate limits at 4 calls at a time are estimates from the author's 17-call run.
- The workflow itself: path filters, skipping on forks, the `main` side with the PR's `evals/`, the artifacts, and keeping the PR comment up to date with `gh pr comment --edit-last` have not run on GitHub. `--edit-last` edits the newest comment by `github-actions`, so another workflow commenting on the same PR would get its comment replaced.
- Windows: promptfoo's Python discovery under `uv run`, and the `just` recipes and mise tasks, which assume a POSIX shell.
- `backend/.env.example`, which could not be read.
- `promptfoo redteam`'s data flow: that some of its generation runs on promptfoo's servers comes from the docs, not a test.
- An editor opened at the repo root with the shared `ty.toml`: the probe suggests it resolves no imports until it is pointed at a project's `.venv`.
