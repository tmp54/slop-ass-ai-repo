# Developer handoff tool: final report

Checkpoint 3, CSIC30216 AI-in-the-Loop in Software Project Cycle, Fall 2026.

> **Draft status.** Sections 1 and 2 are drafted from the repository and can be reviewed now. Section 3 holds the evaluation protocol and the results of a small pilot; the comparison with a GitHub issue template has not been run. Section 4 states the facts of how we worked, and the retrospective needs the team's own words. Every `TODO` marks something only the team can supply. Delete this note and every `TODO` before submitting.

## Summary

**Collaboration problem.** When a developer hands unfinished work to a teammate, a branch and a chat message show what changed but not what is left, what is settled or what blocks the next step. The receiver then reads the GitHub history, a long document, or asks the sender over chat.

**The tool, in one sentence.** The sender's notes and GitHub links become an AI-drafted brief that the sender approves, and the handoff is complete only when the receiver's own restatement has been checked against it and confirmed by the sender.

**What we claim.** The workflow runs end to end, the sender keeps every decision, and an AI failure does not lose the sender's input. **What we do not yet claim** is that it makes handoffs faster or more accurate than a structured template, or that the AI draft is what helps. Our pilot of six people did not test either (section 3): that is what section 3 tests, and the comparison covers the whole workflow, so it does not on its own show that the AI drafting is what helps (see section 3).

## 1. Technical

### What was built

A FastAPI backend (`backend/`) and a Vue 3 single-page app (`frontend/`). The frontend only calls the backend API and never touches the database. Setup, commands and the repository layout are in the [README](../README.md).

| Part     | Technology                                                                                                              |
| -------- | ----------------------------------------------------------------------------------------------------------------------- |
| Backend  | Python 3.15, FastAPI, Pydantic, SQLite through SQLAlchemy 2.0, Alembic migrations, managed with `uv`                    |
| Frontend | Vue 3, TypeScript, Vite, TanStack Vue Query for server state, Pinia for client state, shadcn-vue and Tailwind v4        |
| AI       | Anthropic Messages API (`claude-sonnet-5-5` by default) with JSON-schema structured output, GitHub REST API reads       |
| Tooling  | mise pins the tool versions; oxlint, oxfmt, ruff, ty, vue-tsc, pytest, Vitest, promptfoo; five GitHub Actions workflows |

### How it works

```text
routes.py → services.py → state_machine.py        views.py builds the responses
                  │
                  └→ app/ai (stub, loader) → packages/handoff-ai: Pipeline, prompts
```

1. **State machine** (`state_machine.py`). Pure, table-driven, no database or HTTP. Five states: `submitted`, `ai_drafted`, `sender_approved`, `receiver_restated`, `completed`. Events change state; actions (edit the brief, ask or answer a question) do not. Every guard checks the actor first (403) and the state second (409). The AI actor may only `draft`, so it cannot approve or confirm no matter what a prompt says. The diagram and the transition table are in [state-machine.md](../backend/docs/state-machine.md).
2. **Services** (`services.py`). Every state change goes through `next_state()` and `_transition()`, which also writes an audit row with a timestamp. Those rows are the evaluation data: time per step comes from them, and questions are counted per handoff.
3. **Role-based views** (`views.py`). A receiver gets `brief: null`, `notes: null` and no links until the sender approves (D-017).
4. **AI pipeline** (`packages/handoff-ai/`, moved out of the backend in D-025). The package holds the contract (`AIPipeline`), the versioned prompts and the real `Pipeline`; the backend installs it by path and keeps only the stub and the loader in `app/ai/`. The stub is the default, so the app runs with no keys. The real `Pipeline` fetches GitHub PR and issue text, wraps all user and fetched text in fenced data tags, requests structured output and validates it with Pydantic, with one retry on malformed output. A fetch failure becomes a visible gap (`content not fetched: <url>`), and a model failure becomes 502 `ai_unavailable` while the handoff stays `submitted` so the sender can retry. Prompts are versioned files. See the [prompt documentation card](prompt_documentation_card.md).
5. **Versioned briefs.** Each AI draft or sender edit appends a `BriefVersion`, so nothing is overwritten.
6. **API contract.** FastAPI's OpenAPI spec is committed (`backend/openapi.json`), and orval generates the typed frontend client from it (D-009). A backend test fails when the spec is stale, and the frontend build fails when the generated client is.

### Key architectural decisions

The full entries are in [DECISIONS.md](../DECISIONS.md); this table is the short list for the report.

| Decision                                                                                              | Why                                                                                                       | Entry        |
| ----------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- | ------------ |
| Python backend, SQLite, Vue frontend that only calls the API                                          | Python suits the LLM work and OpenAPI keeps the contract in sync; SQLite needs no server                  | D-002        |
| Prototype scope: polling, no uploads, local only (and no real auth, until D-019)                      | Keeps the prototype small while still logging the evaluation metrics                                      | D-003        |
| Fetch PR and issue text for the AI                                                                    | A brief drafted from real content needs less explaining from the sender                                   | D-004        |
| Structured outputs instead of a forced tool call                                                      | The configured model rejected forced tool choice, and every real draft failed while mocked tests passed   | D-005        |
| Write-once answers, status derived from the answer                                                    | Keeps the first clarification and its timestamp; no second status that can drift                          | D-007, D-008 |
| OpenAPI as the single contract, generated client                                                      | Hand-written frontend types had drifted from the backend schemas                                          | D-009        |
| Confirmation completes the handoff                                                                    | The `sender_confirmed` state had no behaviour of its own; a migration rewrites old rows                   | D-014        |
| Receivers see notes and links only after approval                                                     | The approval step must cover everything the sender wrote, not only the brief                              | D-017        |
| Only `github.com` links                                                                               | The AI can only read GitHub PRs and issues; other links became permanent gaps                             | D-018        |
| Three tool scopes (root, backend, frontend), each with own CI                                         | One owner per file; a PR runs only the checks it can affect                                               | D-016        |
| Markdown in what people write, rendered with markdown-it and DOMPurify                                | Developers need code and lists, and some text reaches the brief from GitHub content anyone can comment on | D-024        |
| The AI pipeline in its own package, prompts evaluated with promptfoo when a prompt PR is marked ready | The eval should run the request production sends, and a prompt change should show its effect on the PR    | D-025        |

### Testing and quality gates

- The pytest suite covers the state machine, the API, migrations (both directions), the OpenAPI spec and the seed script, and the `handoff-ai` package has its own pytest suite for the AI pipeline (D-025). The counts below are from three separate runs, and each says what it ran:
  - **2026-12-02, merge day, `main` before accounts:** tests and the app were run after the merge of #31 and passed, but no counts were recorded ([merge_day.md](merge_day.md)).
  - **PR #43, after accounts (#36):** the PR description reports backend 169 passed and 18 skipped from a fresh clone of the branch merged with `main`, and a fresh-clone run of `mise run setup`, `mise run seed` and `mise run dev`. It does not record the commit (the branch head at merge was `e14e54c`). Those counts include the AI tests that D-025 later moved into `handoff-ai`, so they are not comparable with the counts below.
  - **2026-12-15, `main` at `4cfb6e3` (the code on this branch is the same), Python 3.15.2, dependencies from the lockfiles:** `cd backend && uv sync --locked && uv run pytest -q` gave 86 passed. `cd packages/handoff-ai && uv sync --locked && uv run pytest -q` gave 74 passed. `cd frontend && pnpm install --frozen-lockfile && pnpm exec vitest run` gave 90 passed and 1 skipped (the live-backend integration test). Neither pytest run skipped a test; the opt-in live-AI tests no longer exist in the backend.
    An earlier draft of this report gave 162 passed and 18 skipped for 2026-12-07 and Vitest 59 passed and 1 skipped. We cannot cite a command and a commit for those numbers, so they are removed.
- **Tests never call the real AI.** An autouse fixture forces the stub. The real pipeline is covered by a contract test (the real SDK against a fake HTTP server, which catches request-shape errors that mocks hide) and by the prompt evaluation: 17 cases run against the real model with promptfoo, each 3 times. The eval runs on a same-repo PR that changes what the model receives or how its answers are graded, when the PR is opened or reopened as ready or marked ready for review. It does not run on later pushes, and failed cases are reported in a PR comment without blocking the merge (D-025).
- TODO (verify before submission): the counts for 2026-12-15 are for `main` at `4cfb6e3`. If `main` changes before the demo, re-run the three commands in a fresh clone of the commit we demo, and replace the commit and the numbers.
- Pre-commit hooks and CI run lint, format, type checks and tests per scope. Commit messages follow Conventional Commits.

### Limitations and known gaps

Basic accounts only (see above), not deployed, SQLite for a single instance, updates by polling every 5 seconds, text and GitHub links only, and AI output that can be schema-valid yet wrong. The list with reasons is in the README's [Known limitations](../README.md#known-limitations).

Identity is accounts (D-019, D-020), merged in PR #36 on 2026-12-07. Register and login return a bearer token, and a person's role comes from the handoff itself: the sender is its creator and the receiver is the account the sender chose. Anyone else gets 404, the same as a missing id, and the list shows only a person's own handoffs. The accounts are minimal on purpose: tokens never expire, there is no password reset, no email verification and no limit on login attempts, and the public auth endpoints never confirm that a username exists.

## 2. Design

### Who it is for and what shaped it

The users are two people in a small student software or research team: a **sender** who leaves a piece of work and a **receiver** who picks it up. The design question was how to make the receiver's understanding visible without asking the sender to write a long document. The full problem statement, the decision table with alternatives and the two user-feedback write-ups are in the [design rationale](design_rationale.md); this section keeps to the user-experience decisions and what drove each.

| Decision                                                    | What shaped it                                                                                                                                                                     |
| ----------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Sender approves the brief before the receiver sees anything | The AI drafts, but a wrong brief would mislead the receiver, so a human gates release (D-014, D-017)                                                                               |
| The receiver restates in their own words                    | "Read" is not "understood"; a restatement can be inspected, a checkbox cannot                                                                                                      |
| The AI lists possible misunderstandings, the sender decides | The AI compares only with the brief and never certifies the receiver; the state machine forbids it from confirming                                                                 |
| AI output is labelled, editable, and its gaps are loud      | Gaps are the AI saying what it could not find out. They sit in an amber alert at the top of the brief (D-015)                                                                      |
| First answer to a question is final, with a visible status  | A user in testing could not tell which answer was saved across two tabs (D-007, D-008)                                                                                             |
| Failures stay visible; successes show a toast               | A user could not tell whether the notes were saved when drafting failed, so the notes stay, the state shows `submitted` and a retry is offered (PR #13, #35; D-015 for the toasts) |
| Every state has a designed screen                           | The UI was rebuilt on shadcn-vue so loading, empty, error and success states are all designed (D-013, D-015)                                                                       |
| Role-specific buttons come from the backend                 | The UI shows only what `available_events` and `available_actions` allow, so it cannot offer a move the server will reject                                                          |

### Evidence behind the design

Two users gave feedback before CP2 (see the design rationale): one could not tell whether notes were saved when drafting failed, and one could not tell which answer was authoritative across tabs. Both led to design changes recorded above. A Phase 3 pilot (section 3) adds six people who used the app in three pairs.

Design changes made in Phase 3, each with its DECISIONS entry:

- **Receivers see notes and links only after approval** (D-017): the approval step now covers everything the sender wrote.
- **Accounts replace the role header** (D-019) and **the receiver is picked from a list of accounts** (D-020), so a person's role comes from the handoff itself.
- **Markdown in everything people write** (D-024), so code, lists and links keep their shape.
- **A failed brief save keeps what the person typed, server errors are readable, and a state change cannot race** (PR #48).

**What the pilot showed** (six people in three pairs, 2026-12-16, on the version of `main` from 2026-12-07; the record is [pilot_sessions_2026-12-16.md](pilot_sessions_2026-12-16.md)):

- **There is no place for traps.** Five of the six named the missing traps field as a problem. Three of them (P1, P3, P5) put the trap (such as "do not delete /uploads") into the gaps instead, two with a `TRAP:` prefix, and the same three said a dedicated field is what they would want before using the tool for a real handoff. The gaps list is meant for what is missing, so this is a mismatch between what people need to say and what the brief offers.
- **Nothing tells a person it is their turn.** Three said there is no notification and the app only polls.
- **The receiver sees a handoff in the list before it is ready to read** (one person).
- **After approval the receiver also sees the sender's full notes**, which one person said makes the brief less essential. This follows from D-017, and it is a fair question about what the brief adds.
- **The brief editor asks for every field**, including empty ones, and some fields came back empty or cut off although the notes named blockers (one person each).

None of these has led to a change in the app yet, so no DECISIONS entry exists for them. The pilot used a version from before #47, #48 and #49, so some of what people saw may already differ; each finding has to be checked against the current `main` before we act on it.

> TODO: decide which of these we change before the demo (the traps field is the strongest candidate) and record the decision in DECISIONS.md. If a Phase 3 change above answers CP2 feedback, say which comment.

### What we would change in the design

Candidates from our own records, for the team to confirm or replace:

- Answers cannot be corrected (D-007), which we chose on purpose and have not tested with users.
- Accounts (D-019, D-020) identify people, but one person playing both parts in a demo has to sign out and in, or use a private window. A way to show both views at once would suit a live demo better. The sign-in page has not been checked by someone outside the team.
- The toasts and amber gaps (D-015) have not been checked by someone outside the team.

## 3. Evaluation

### Question and hypothesis

Does a receiver who gets a handoff through the tool understand the next steps more accurately, sooner, or with fewer clarification questions than with a structured GitHub issue template, and is the AI's part worth its review burden? The first comparison, the template against the tool, measures the whole workflow: structure, AI drafting, and the restatement check together. It cannot say how much of any difference comes from the AI drafting. The AI value check below is the part that addresses that.

### Evidence we already have

These are engineering checks, not outcome evidence. They are collected in the [interim evaluation report](interim_evaluation_report.md).

- The workflow runs end to end on the real model and on the stub, and a real run found a defect (forced tool choice rejected) that all mocked tests had missed (D-005).
- The prompt test suite (10 cases at first, 17 with the later additions) was run against the real model. The first run passed 9 of 10, and the one failure showed our expectation was wrong, not the prompt (see D-021). Since D-025 the same 17 cases run in promptfoo, each 3 times. The eval comment on PR #48 reports 51 of 51 runs passed (17 cases × 3) for commit `e4fae4e`, with prompt versions `draft_brief_v2` and `compare_restatement_v2` on `claude-sonnet-5-5`. Only that side was evaluated, because `main` had no `handoff-ai` package yet, so there is no side-by-side with `main`. Later commits and later prompt versions are not covered by this result. This is our own set of cases, and it covers prompt injection, notes in Chinese, near-empty notes and sources that contradict each other.
- TODO (before submission): the prompt is being redesigned in PR #49. Report the evaluation of the prompt version we actually ship, naming the commit the eval comment evaluated, and commit that run's `results.json` to `evals/history/`.
- Two users' feedback led to two design changes.

None of this shows the tool reduces the collaboration problem. That is what the study is for.

### Study protocol

**What we ran.** On 2026-12-16, six people in three pairs each did two handoffs and swapped roles, so every person sent one handoff and received one. They used the web app themselves, without a facilitator guiding them, on `d894306` (`main` as of 2026-12-07). The tasks were A (move profile photo uploads to object storage) and B (cursor paging for the audit-log API) from the study kit, each with a planted trap. mace6728 recorded the times by hand. The participants were six classmates of the team's members, none of them on the team. The restatements were scored against the five-fact answer key by mace6728, a member of the team, so the scoring was not independent. The app used the built-in stub AI, which returns a fixed placeholder draft and a fixed "not analysed" comparison, so no real AI drafting or comparison was exercised.

**How the run differed from the plan below.**

- **No baseline.** No GitHub issue template handoff was run, so the comparison the plan describes did not happen.
- **No real AI.** The stub's draft is placeholder text, and every sender wrote the whole brief by hand in the edit step. The handoffs labelled `tool` therefore behave like the AI value check's manual briefs. The AI check of the restatement was not exercised either, so each sender confirmed on their own reading.
- **The scoring was not independent.** The person who ran the sessions scored them.

The plan below is the one from the interim report. We keep it because it is what we would run with more time, and the next section says what the pilot did and did not show.

- **Baseline.** A GitHub issue template with progress, decisions, remaining work, blockers and references. The receiver comments with a restatement and the sender confirms. This isolates what the tool adds beyond structure.
- **Design.** Each pair does two matched synthetic handoffs, one per condition, with the order alternated across pairs.
- **Answer key.** Five important facts per task, written before the sessions. Restatements are scored against the key by a person, not by an AI.

| Measure               | Definition                                                                                                                                                                                                                                                                                                                       |
| --------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Understanding         | How many of the five facts the restatement captures correctly (primary measure)                                                                                                                                                                                                                                                  |
| Time (receiver)       | Release of the reviewed handoff to the first restatement; interruptions recorded separately                                                                                                                                                                                                                                      |
| Sender effort         | Two separate times: preparation (from starting to the draft or filled-in issue being ready) and review (reading it, editing and approving or posting). For the tool, preparation includes the wait for the AI draft. Both are recorded for every handoff, because the receiver's timer starts only after the sender has finished |
| Clarification         | Questions asked in a fixed 15-minute window, spoken, in chat or in the app                                                                                                                                                                                                                                                       |
| Task completion       | Sender and receiver reach confirmation without the facilitator stepping in                                                                                                                                                                                                                                                       |
| Confidence and burden | Receiver confidence 1 to 5, plus a short debrief on the effort of drafting and reviewing                                                                                                                                                                                                                                         |

**Targets set in advance:** at least one more correctly restated fact on average, and 30% fewer clarification questions, without worse completion. If a pair's baseline had zero questions, no percentage is computed for that pair.

### Results

**The comparison with a template was not run**, so there is no table of baseline against tool and none of the targets below can be reported as met or missed.

**Pilot results, all six handoffs** (P is a person, H a handoff in the app; the full table with every column is in [pilot_sessions_2026-12-16.md](pilot_sessions_2026-12-16.md)):

| Handoff | Sender → receiver | Task | Facts correct | Receiver time (s) | Sender preparation / review (s) | Questions | Completed without help |
| ------- | ----------------- | ---- | ------------- | ----------------- | ------------------------------- | --------- | ---------------------- |
| H4      | P1 → P2           | A    | 5 of 5        | 189 \*            | 8 / 7                           | 0         | yes                    |
| H7      | P2 → P1           | B    | 5 of 5        | 255 \*            | 0 / 8                           | 0         | yes                    |
| H3      | P3 → P4           | B    | 5 of 5        | 201 \*            | 11 / 2                          | 1         | yes                    |
| H6      | P4 → P3           | A    | 5 of 5        | 19                | 6 / 5 †                         | 0         | yes                    |
| H2      | P5 → P6           | A    | 5 of 5        | 16                | 0 / 6                           | 0         | yes                    |
| H5      | P6 → P5           | B    | 5 of 5        | 8                 | 0 / 8                           | 0         | yes                    |

\* About three to four minutes of this was a technical delay or a dropped connection. † Written before the start was noted, so too low.

What this table can and cannot say:

- All six restatements captured all five facts, and all six also restated a distractor. The senders' briefs stayed close to their own notes, so the restatements were close to copies of the brief. A score at the maximum for every pair cannot show a difference, so we do not read it as evidence that the tool works.
- The receiver times of 8, 16 and 19 seconds are for receivers whose restatements were close to copies of the brief. They do not show how long a real handoff takes.
- One person asked a question in six handoffs (who owns the nightly export job, and by when `page=` can go). Nobody knew, and the sender said so rather than inventing an answer. That is the clarification step doing what it is meant to do, but it is one case.
- On whether they would use it for a real handoff, no one said a plain yes: four said "unsure, leaning yes" and two said unsure. Where a reason was given, it was a traps field (P1, P3, P5), whether the brief saves more time than reading the raw notes (P6), or that the manual effort is high (P4).

The recorded quotes are in the pilot record. We report them as said; we did not describe the feedback as positive in general because it was not.

> TODO: if baseline pairs are run before the submission, report the targets and the sender's preparation and review time for baseline and tool next to the receiver's time. If not, delete this note.

**AI value check.** After the main comparison, a small comparison in the same app: for a matched task the sender writes the brief by hand in the tool's own fields instead of using the AI draft, and the receiver restates it. It uses the same five-fact scoring and the same sender preparation and review times, so the manual brief and the AI draft can be compared on understanding and on sender effort.

**The AI value check was not run, and the pilot did not stand in for it.** The pilot used the stub AI and every sender wrote the whole brief by hand, so there was no real AI draft to compare a manual brief with. The AI-specific benefit was not tested.

### Limitations

Stated now, to be extended with what the sessions reveal:

- The template against the tool measures the whole workflow. It does not isolate the benefit of the AI drafting, and the receiver's time starts after the sender has reviewed the draft, so the sender's time must be read with it.
- With a handful of pairs the study shows direction and usability problems, not population-level proof.
- Participants are students who know the team, and the tasks are synthetic. The pilot participants were classmates, none of them on the team.
- The pilot had six people, no baseline, the stub instead of the real AI and a scorer who was not independent. Its numbers are a ceiling and are not evidence of improvement.
- The pilot ran on the version of `main` from 2026-12-07, which is older than the version we demo.
- The facts in the answer key were written by us, who also built the tool.
- One model (`claude-sonnet-5-5`) and one prompt version per task. Output is not repeatable, because no temperature or seed is set. Three runs per case show variance in the prompt evaluation, but three is a small sample.
- The tool is judged with the stub or the live model depending on the setup. The report must say which was used in each session.
- Time measured from the app's timestamps does not include time spent off the platform.

### What we would test with more time

- A larger and more varied group, including people who do not know the team.
- Real handoffs inside a running project, over days instead of minutes.
- Whether a corrected answer (versioned answers instead of write-once, D-007) confuses people or helps.
- Whether the gaps the AI lists are the ones receivers actually need.
- Repeated runs of the same prompts to measure variance, and a second model.

## 4. Team process

### Who did what

The team started with four members, and each held a period as code steward (D-001, D-006, D-010, D-011 and D-023 in DECISIONS.md). In CP3 the role passed from mace6728 to currychang13 on 2026-12-15 (D-028) from currychang13 to tmp54 on 2026-12-17 (D-029), and from tmp54 to mace6728 on 2026-12-20 (D-032). TODO: one member dropped the course in Phase 3. Say which account and when, and keep the table row, because their earlier work is part of what we built. The table counts merged pull requests by author as of 2026-12-14, plus the ones merged from 2026-12-15 to 2026-12-19: #46 on 2026-12-15; #49, #51, #56 and #57 on 2026-12-16; #58 and #60 on 2026-12-18; #45 and #59 on 2026-12-19. It measures activity, not contribution: review, pairing, testing and documentation show up here only partly.

| Member        | Merged PRs                                                                                                               | Main areas                                                                                                                                                                                            |
| ------------- | ------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| tmp54         | #23, #25, #28, #29, #31, #35, #47, #48, #49 (and #37, merged into the accounts branch, which reached `main` through #36) | Frontend rebuild, OpenAPI client generation, AI guidelines, audit fixes, tooling and CI, Markdown, the `handoff-ai` package, the promptfoo evaluation and the prompt redesign                         |
| alviningithub | #11, #12, #13, #33, #36                                                                                                  | Evaluation plan, first prototype, structured-output fix, GitHub link documentation                                                                                                                    |
| currychang13  | #1, #2, #3, #8, #27, #30, #32, #38, #39, #40, #51, #57                                                                   | Repository setup, AI guidelines, answer consistency fix, CP2 documents and worksheets, progress stepper fix                                                                                           |
| mace6728      | #24, #26, #43, #44, #45, #46, #56, #58, #59, #60                                                                         | Prompt test suite and extra cases, seed data, handoff README, DECISIONS and promptlog numbering, Phase 3 decisions, handoff list filters, workflow guide, AI error message, pilot report, this report |

**mace6728.** I wrote the first prompt test suite (#24, 10 cases) and added seven cases for injection, long PRs and conflicting sources (#26); its first live run showed that one of our own checks was wrong, not the prompt, which became D-021. In Phase 3 I wrote the seed data, the demo script and the handoff README (#43) and cleaned up the numbering of DECISIONS entries and prompt logs (#44, D-022) and recorded the Phase 3 setup and evaluation decisions (#45). Late in Phase 3 I added filters and a next-step text to the handoff list (#56), a workflow guide in the header (#59), a fix so the AI error message no longer passes on the server's reason (#60), and the report of the 2026-12-16 pilot sessions (#58). I was code steward from 2026-11-30 until 2026-12-15, when the role passed to currychang13 (D-011, D-023, D-028), and again from 2026-12-20, when tmp54 handed it to me (D-032). In that role I reviewed #10 and #11, and I approved #30. I also reviewed #51, asking for a record of the handover and for the merge order with #49, and approved it after both were added. I also left a review on #48 after it had been merged, so that review did not gate the merge. TODO (mace6728): confirm or reword this paragraph.

> TODO: tmp54, currychang13 and alviningithub each add two or three lines in their own words about what they worked on and what they reviewed. The areas in the table come from PR titles, so check them against your own memory.

### How the collaboration worked

- **Pull requests into `main`.** Work went through PRs, 37 opened as of 2026-12-14 (GitHub numbers issues and PRs together, so the highest number is higher). The PR template asks each author to disclose AI assistance and how they checked the change.
- **Code steward rotation.** One person at a time watches the merge state of the repository; all four of us held the role before one left (D-001, D-006, D-010, D-011). In CP3 it passed from mace6728 to currychang13 after the two of them discussed it, and the merge order of the two PRs that touch DECISIONS.md was written into the entry (D-028); two days later currychang13 handed it to tmp54 (D-029), and three days after that tmp54 handed it to mace6728 (D-032). With those entries, tmp54 and currychang13 have two recorded periods each (D-001 and D-029; D-006 and D-028), and mace6728 has two (D-011 with D-023; D-032). alviningithub has one (D-010). TODO: record a second period for alviningithub in DECISIONS.md before submission, unless alviningithub is the member who left, because CP3 needs each member as steward at least twice.
- **Decisions in writing.** Significant decisions are numbered entries in DECISIONS.md with options, the trade-off accepted and the level of AI involvement ([AI_GUIDELINES.md](../AI_GUIDELINES.md)). AI sessions worth keeping are saved in `promptlogs/` (sessions 001 to 013).
- **Merge day.** Before CP2 we got `main` clean in one session with all four of us present, and ran a fresh-clone test. mace6728 ran it, and mace6728 was the code steward from 2026-11-30 (D-011), so the check was not independent of the steward. The worksheet's checklist says otherwise; the correction is in [merge_day.md](merge_day.md), and the check has not been repeated by a non-steward since.
- **How AI was used.** Claude Code and Codex wrote or proposed much of the code. The decision entries record the level for each, and most are "Recommended" or "Generated". In D-009, D-013 and D-016 a member overrode the AI's recommendation, and the entry says why. D-005 is the clearest warning: every AI test mocked the model, so the suite passed while the real API rejected every request.

### Retrospective

> TODO: the team confirms this together, in one session. The entries below are drafted from our own record so that they are specific. Delete any the team does not agree with and add what is missing.

**What went well**

- The generated API client (D-009) ended the drift between hand-written frontend types and the backend schemas, and a stale spec now fails the backend test and the frontend build.
- The fresh-clone test found that setup worked for someone who did not write it, and the first live run of the prompt suite caught that one of our checks was wrong (D-021).
- Moving the prompts into `handoff-ai` with a promptfoo comment when a prompt PR is marked ready (D-025) made the effect of a prompt change visible before review, with run-to-run variance shown. The comment covers the commit it names, so a PR that changes after it needs to be marked ready again.
- TODO(confirm): add what the team itself thinks went well.

**What did not go well**

- Large PRs were hard to review and merge (merge day worksheet, team check).
- The first real-API call failed after every mocked test passed (D-005).
- Two people took the same decision and log numbers at the same time, so numbering had to be repaired later (D-022).
- Some PRs were merged without a recorded review, including #48 (merged 2026-12-09). Review comments that arrive after a merge cannot change the PR. TODO(confirm): check the review record of every merged PR and state the count.
- TODO(confirm): add what the team itself thinks did not go well, including losing a member in Phase 3.

**Three things we would do differently**

1. **Take a decision or log number in the PR that uses it, and check open PRs first.** Numbers collided in D-022 and again with sessions 007 and 008. We would add the check to the PR template from the start.
2. **Require one approving review before any merge, documentation and cleanup PRs included, and make a PR that changes after review need a fresh look.** #48 was merged with no review on record, and the first review came after the merge.
3. **Write setup, seed data and the demo script when the walking skeleton lands, not in Phase 3.** They were cheaper to keep current than to reconstruct.

TODO(confirm): the team agrees, or replaces any of these with what it would really change. Each must stay specific.

Evidence to draw on when choosing them, so the answers are specific rather than general:

- Decision numbers and prompt log numbers collided because two people took the next number at the same time: entries with a date instead of a number, two logs in one file, and later the accounts work took `session-007` and `session-008` while the cleanup was being written, so the prompt test suite logs became 009 and 010. We first closed the cleanup PRs and then reversed that on 2026-12-07 (D-022). The DECISIONS.md intro now says to check open PRs before taking an ID.
- The merge day record said PR #36 was merged when it was not; it merged on 2026-12-07. We corrected the record ([merge_day.md](merge_day.md)). Writing an outcome down before it is true is a habit to examine, and so is a long-lived feature branch that collects its own follow-up PR (#37 went into the branch, not `main`).
- Seed data, the demo script and the configuration reference were written in Phase 3, after the walking skeleton. Writing the setup steps when the first prototype landed would have left them cheaper to keep current.
- Some DECISIONS entries lack the options and evidence the template asks for (D-001, D-006, D-011, D-012). A check in the PR template would catch them.
