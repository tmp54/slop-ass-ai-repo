# session-006: Review and audit the repo, fix what they found, and accept only GitHub links

- **Date:** 2026-12-02
- **Tool and model:** Claude Code, `claude-opus-5-5`
- **Related change:** PR #35
- **Led to:** D-017, D-018
- **Background:** PR #31 (session-005) was merged into the branch. The `ponytail` plugin was active, so the reviews used its `ponytail-review` and `ponytail-audit` skills. Commit messages came from the author's `commit` skill.
- **Source:** Written by Claude at the end of the session, at the author's request.

## Prompt 1: review the last commit

**Author's prompt (summary):** `/ponytail:ponytail-review` with no target, so the last commit: `a3c9d30`, which installs jactionlint through mise's `github:` backend instead of `packslip`.

**What Claude did:** read the diff, every reference to jactionlint (the root `lint:root` script, `lint-staged.config.js`, the workflows and docs) and the lockfile. It found nothing to fix.

**Verification (run by Claude):**

- The sha256 checksums for all seven platforms are the same before and after.
- `mise which jactionlint` finds the binary, and `mise exec -- jactionlint` passes on the workflows.
- `mise install --dry-run` and `mise lock --dry-run` report nothing missing.

## Prompt 2: review the whole codebase

**Author's prompt (summary):** "code review the whole codebase", which Claude ran as `/ponytail:ponytail-audit`.

**What Claude did**

- **Read:** the backend (routes, services, state machine, views, schemas, the AI pipeline and GitHub fetcher), the frontend's data layer, views and panels, the tests, and the docs. It assumed prototype load: one backend process and a handful of people.
- **Checks:** whole-repo lint, typecheck and tests all passed (86 backend and 55 frontend tests).
- **Findings:** eight, numbered, plus two smaller ones it left out of the list:
  - **Must fix:** (1) a reference URL in the brief could be `javascript:…` and rendered as a link.
  - **Should fix:**
    - (2) an unexpected error while drafting returned a 500 without CORS headers, so the UI said "Could not reach the backend" although the handoff was saved, which invited a duplicate
    - (3) receivers could read the sender's notes before approval, against the New handoff form's promise
    - (4) the blank-text validator was copied three times and missing on the revision comment
    - (5) the backend README still described forced tool calls
  - **Nice to have:**
    - (6) the SDK's two hidden retries turned the 60 s timeout into about three minutes
    - (7) unfetched links were turned into gap strings and back
    - (8) a second settings class existed only to avoid editing `config.py`
  - **Smaller ones:** the list endpoint ran one query per handoff, and a repeated link was fetched twice.
- **Interruptions:** plan mode was switched on and then off partway through; the audit only read code either way. A command that would have read `backend/.env.example` was denied, so Claude only checked that no `.env` or database file is tracked.

**Verification (run by Claude):**

- A script showed that `BriefContent` accepts `javascript:alert(document.domain)` as a reference URL.
- A script with a typo in `AI_PIPELINE` showed the plain 500, the missing CORS header, and the handoff already stored.
- The installed SDK (`anthropic` 2.12.0) has `DEFAULT_MAX_RETRIES = 2`.

## Prompt 3: fix all ten, one commit each

**Author's prompt (summary):** Fix all eight findings and the two smaller ones one by one. After each fix, stage the changed files and commit with a message from `/commit`.

**Question asked:** for finding 3, hide the notes until approval or change the form's wording. The author chose to hide them, as Claude recommended.

**What Claude did**

| Commit    | Fix                                                                                                                                                                              |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `cc31814` | `BriefView` renders a reference as a link only when `isHttpUrl()` accepts it. Validating `Reference.url` in the backend was rejected because that model also reads stored briefs |
| `20e61ec` | `create_handoff` catches any exception from the draft step, logs it and keeps the handoff `submitted`                                                                            |
| `f4bcdae` | Receivers get `notes: null` and `links: []` before approval; `HandoffDetail.notes` became nullable, so the commit is marked breaking. Wrote D-017                                |
| `82c79cc` | One `NonBlank` type for title, notes, text, answer and the revision comment                                                                                                      |
| `efb240e` | README describes structured outputs (D-005)                                                                                                                                      |
| `19c6bed` | The Anthropic client is created with `max_retries=0`                                                                                                                             |
| `62b45af` | Unfetched links are kept as URLs, and `links_unfetched()` is deleted                                                                                                             |
| `755fd5b` | The three Anthropic settings moved into `Settings`, and `AISettings` is deleted                                                                                                  |
| `d815298` | The handoff list loads questions with `selectinload`                                                                                                                             |
| `961501d` | Repeated links are dropped when a handoff is created                                                                                                                             |

- **Commit messages:** Claude loaded `/commit` once and followed it for every commit.
- **Hooks:** the pre-commit hook passed on every commit. Claude ran `git commit` through `mise exec`, because the session's shell has no mise tools on `PATH`.

**Verification (run by Claude):**

- Every fix except 5 and 6 added or extended a test. For fixes 2 and 10, Claude ran the new test against the old code and saw it fail.
- Fix 9 was measured: listing 20 handoffs went from 21 queries to 2.
- After the last commit, whole-repo lint, format, typecheck and tests passed (89 backend and 56 frontend tests).

## Prompt 4: accept only GitHub links for references

**Author's prompt (summary):** Make the backend support only the GitHub domain for references, with the necessary frontend changes.

**Question asked:** the AI builds the brief's references from the links submitted with a handoff, so should the rule cover those links too? The author chose links and references, as Claude recommended.

**What Claude did**

- **Backend:**
  - `is_github_url()` accepts http(s) on `github.com` or `www.github.com`.
  - `HandoffCreate.links` uses it through a `GitHubUrl` type.
  - `services.edit_brief` checks the reference URLs and returns `422 validation_error`, so briefs saved before the rule still load.
- **Frontend:**
  - `isGitHubUrl()` mirrors the backend check.
  - The New handoff form's link chips, error message and hint use it.
  - The brief editor flags a non-GitHub reference URL after a save attempt.
- **Docs:** `api-contract.md`, the backend README, and D-018.
- **vue-tsc bug:** a `placeholder="https://github.com/…"` on the reference URL input made vue-tsc report "Cannot find name 'i'/'r'" for the loop variables. Session-005 had met the same bug. Claude bisected it to the placeholder: removing it cleared the errors, and moving it to the end of the tag didn't help. Claude dropped the placeholder and added a "Links to github.com only." description instead.

**Verification (run by Claude):**

- Whole-repo checks passed (94 backend and 59 frontend tests), and `openapi.json` did not change.
- The new edit-brief test failed against the code without the service check.

## Prompt 5: the placeholder, three follow-ups

**Author's prompts (summary):**

1. "Revert the change to placeholder for the GitHub URL field". Claude read this as removing the description it had added instead, and removed it.
2. The author meant the input's `placeholder` attribute. Claude started typechecking several forms of the attribute. The author interrupted ("just add it back, I'll look at the vue-tsc problem myself"). The interrupted command had already left a bound `:placeholder="'…'"` in the file, which Claude replaced with the plain attribute.
3. The author identified a vue-tsc 3.3.14 bug, fixed upstream but not released yet, and asked for the URL to be a script variable bound to the input.

**What Claude did:** added `URL_PLACEHOLDER` in `BriefEditor.vue`, bound with `:placeholder`, under a `shortcut:` comment that says to inline it again once the vue-tsc fix is released.

**Verification (run by Claude):** `vue-tsc`, oxlint, oxfmt and the `BriefEditor` test passed.

## Prompt 7: this log

Claude wrote this log and linked it from D-017 and D-018, which had said "No prompt log".

## Human changes and review

- The author chose to hide the notes until approval (D-017) and to apply the GitHub rule to the submitted links as well as references (D-018).
- The author identified the vue-tsc 3.3.14 bug and chose the bound-constant workaround.

## Not verified

- **CI:** Claude saw no CI run for `a3c9d30` or this session's commits.
- **Audit gaps:** the audit didn't read the 121 vendored shadcn-vue files in `components/ui/` or the generated client.
- **Tests run against old code:** only for fixes 2 and 10 and the D-018 edit check. The other new tests were checked only by reading them.
- **Old briefs:** editing an older brief that cites non-GitHub links was covered only by the `BriefEditor` unit test, not tried in the app.
