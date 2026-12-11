# Developer handoff tool: final report

Checkpoint 3, CSIC30216 AI-in-the-Loop in Software Project Cycle, Fall 2026.

> **Draft status.** Sections 1 and 2 are drafted from the repository and can be reviewed now. Section 3 holds the evaluation protocol and the result tables, which stay empty until the study has run. Section 4 states the facts of how we worked, and the retrospective needs the team's own words. Every `TODO` marks something only the team can supply. Delete this note and every `TODO` before submitting.

## Summary

**Collaboration problem.** When a developer hands unfinished work to a teammate, a branch and a chat message show what changed but not what is left, what is settled or what blocks the next step. The receiver then reads the GitHub history, a long document, or asks the sender over chat.

**The tool, in one sentence.** The sender's notes and GitHub links become an AI-drafted brief that the sender approves, and the handoff is complete only when the receiver's own restatement has been checked against it and confirmed by the sender.

**What we claim.** The workflow runs end to end, the sender keeps every decision, and an AI failure does not lose the sender's input. **What we do not yet claim** is that it makes handoffs faster or more accurate than a structured template: that is what section 3 tests.

## 1. Technical

### What was built

A FastAPI backend (`backend/`) and a Vue 3 single-page app (`frontend/`). The frontend only calls the backend API and never touches the database. Setup, commands and the repository layout are in the [README](../README.md).

| Part     | Technology                                                                                                        |
| -------- | ----------------------------------------------------------------------------------------------------------------- |
| Backend  | Python 3.15, FastAPI, Pydantic, SQLite through SQLAlchemy 2.0, Alembic migrations, managed with `uv`              |
| Frontend | Vue 3, TypeScript, Vite, TanStack Vue Query for server state, Pinia for client state, shadcn-vue and Tailwind v4  |
| AI       | Anthropic Messages API (`claude-sonnet-5-5` by default) with JSON-schema structured output, GitHub REST API reads |
| Tooling  | mise pins the tool versions; oxlint, oxfmt, ruff, ty, vue-tsc, pytest, Vitest; three GitHub Actions workflows     |

### How it works

```text
routes.py → services.py → state_machine.py        views.py builds the responses
                  │
                  └→ app/ai: draft_brief, compare_restatement
```

1. **State machine** (`state_machine.py`). Pure, table-driven, no database or HTTP. Five states: `submitted`, `ai_drafted`, `sender_approved`, `receiver_restated`, `completed`. Events change state; actions (edit the brief, ask or answer a question) do not. Every guard checks the actor first (403) and the state second (409). The AI actor may only `draft`, so it cannot approve or confirm no matter what a prompt says. The diagram and the transition table are in [state-machine.md](../backend/docs/state-machine.md).
2. **Services** (`services.py`). Every state change goes through `next_state()` and `_transition()`, which also writes an audit row with a timestamp. Those rows are the evaluation data: time per step comes from them, and questions are counted per handoff.
3. **Role-based views** (`views.py`). A receiver gets `brief: null`, `notes: null` and no links until the sender approves (D-017).
4. **AI pipeline** (`app/ai/`). `interface.py` is the contract and the stub is the default, so the app runs with no keys. The real `pipeline.py` fetches GitHub PR and issue text, wraps all user and fetched text in fenced data tags, requests structured output and validates it with Pydantic, with one retry on malformed output. A fetch failure becomes a visible gap (`content not fetched: <url>`), and a model failure becomes 502 `ai_unavailable` while the handoff stays `submitted` so the sender can retry. Prompts are versioned files. See the [prompt documentation card](prompt_documentation_card.md).
5. **Versioned briefs.** Each AI draft or sender edit appends a `BriefVersion`, so nothing is overwritten.
6. **API contract.** FastAPI's OpenAPI spec is committed (`backend/openapi.json`), and orval generates the typed frontend client from it (D-009). A backend test fails when the spec is stale, and the frontend build fails when the generated client is.

### Key architectural decisions

The full entries are in [DECISIONS.md](../DECISIONS.md); this table is the short list for the report.

| Decision                                                                         | Why                                                                                                     | Entry        |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- | ------------ |
| Python backend, SQLite, Vue frontend that only calls the API                     | Python suits the LLM work and OpenAPI keeps the contract in sync; SQLite needs no server                | D-002        |
| Prototype scope: polling, no uploads, local only (and no real auth, until D-019) | Keeps the prototype small while still logging the evaluation metrics                                    | D-003        |
| Fetch PR and issue text for the AI                                               | A brief drafted from real content needs less explaining from the sender                                 | D-004        |
| Structured outputs instead of a forced tool call                                 | The configured model rejected forced tool choice, and every real draft failed while mocked tests passed | D-005        |
| Write-once answers, status derived from the answer                               | Keeps the first clarification and its timestamp; no second status that can drift                        | D-007, D-008 |
| OpenAPI as the single contract, generated client                                 | Hand-written frontend types had drifted from the backend schemas                                        | D-009        |
| Confirmation completes the handoff                                               | The `sender_confirmed` state had no behaviour of its own; a migration rewrites old rows                 | D-014        |
| Receivers see notes and links only after approval                                | The approval step must cover everything the sender wrote, not only the brief                            | D-017        |
| Only `github.com` links                                                          | The AI can only read GitHub PRs and issues; other links became permanent gaps                           | D-018        |
| Three tool scopes (root, backend, frontend), each with own CI                    | One owner per file; a PR runs only the checks it can affect                                             | D-016        |

### Testing and quality gates

- The pytest suite covers the state machine, the API, migrations (both directions), the OpenAPI spec, the seed script and the AI pipeline. On 2026-12-07, from a fresh clone, it gave 162 passed and 18 skipped. The skips are the opt-in live-AI tests. The Vitest suite gave 59 passed and 1 skipped (the live-backend integration test).
- **Tests never call the real AI.** An autouse fixture forces the stub. The real pipeline is covered by a contract test (the real SDK against a fake HTTP server, which catches request-shape errors that mocks hide), an opt-in live smoke test, and a prompt test suite run by hand with the real model.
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

Two users gave feedback before CP2 (see the design rationale): one could not tell whether notes were saved when drafting failed, and one could not tell which answer was authoritative across tabs. Both led to design changes recorded above. The Phase 3 study (section 3) adds observed sessions.

> TODO: add what the study sessions showed about the interface (where people hesitated, what they misread), and any design change made after CP2 feedback with the DECISIONS entry that records it.

### What we would change in the design

Candidates from our own records, for the team to confirm or replace:

- Answers cannot be corrected (D-007), which we chose on purpose and have not tested with users.
- Accounts (D-019, D-020) identify people, but one person playing both parts in a demo has to sign out and in, or use a private window. A way to show both views at once would suit a live demo better. The sign-in page has not been checked by someone outside the team.
- The toasts and amber gaps (D-015) have not been checked by someone outside the team.

## 3. Evaluation

### Question and hypothesis

Does a receiver who gets a handoff through the tool understand the next steps more accurately, sooner, or with fewer clarification questions than with a structured GitHub issue template, and is the AI's part worth its review burden?

### Evidence we already have

These are engineering checks, not outcome evidence. They are collected in the [interim evaluation report](interim_evaluation_report.md).

- The workflow runs end to end on the real model and on the stub, and a real run found a defect (forced tool choice rejected) that all mocked tests had missed (D-005).
- The prompt test suite (10 cases at first, 17 with the later additions) was run against the real model. The first run passed 9 of 10, and the one failure showed our expectation was wrong, not the prompt (see the D1 entry in DECISIONS.md). Each case ran once, with one model, so variance is not measured.
- Two users' feedback led to two design changes.

None of this shows the tool reduces the collaboration problem. That is what the study is for.

### Study protocol

> TODO: replace this section with what was actually done: dates, number of pairs, task descriptions, who observed. The protocol below is the plan from the interim report. Change it here if the run differed, and say how.

- **Baseline.** A GitHub issue template with progress, decisions, remaining work, blockers and references. The receiver comments with a restatement and the sender confirms. This isolates what the tool adds beyond structure.
- **Design.** Each pair does two matched synthetic handoffs, one per condition, with the order alternated across pairs.
- **Answer key.** Five important facts per task, written before the sessions. Restatements are scored against the key by a person, not by an AI.

| Measure               | Definition                                                                                  |
| --------------------- | ------------------------------------------------------------------------------------------- |
| Understanding         | How many of the five facts the restatement captures correctly (primary measure)             |
| Time                  | Release of the reviewed handoff to the first restatement; interruptions recorded separately |
| Clarification         | Questions asked in a fixed 15-minute window, spoken, in chat or in the app                  |
| Task completion       | Sender and receiver reach confirmation without the facilitator stepping in                  |
| Confidence and burden | Receiver confidence 1 to 5, plus a short debrief on the effort of drafting and reviewing    |

**Targets set in advance:** at least one more correctly restated fact on average, and 30% fewer clarification questions, without worse completion. If a pair's baseline had zero questions, no percentage is computed for that pair.

### Results

> TODO: fill in from the sessions. Report every pair, not only the average, and include the pairs where the tool did worse.

| Pair | First condition | Facts correct (baseline / tool) | Time (baseline / tool) | Questions (baseline / tool) | Completed without help | Notes |
| ---- | --------------- | ------------------------------- | ---------------------- | --------------------------- | ---------------------- | ----- |
| 1    |                 |                                 |                        |                             |                        |       |
| 2    |                 |                                 |                        |                             |                        |       |
| 3    |                 |                                 |                        |                             |                        |       |

> TODO: state plainly whether each target was met. Include the AI value check (does a manually prepared brief do as well as the AI draft).

### Limitations

Stated now, to be extended with what the sessions reveal:

- With a handful of pairs the study shows direction and usability problems, not population-level proof.
- Participants are students who know the team, and the tasks are synthetic.
- The facts in the answer key were written by us, who also built the tool.
- One model (`claude-sonnet-5-5`) and one prompt version per task. Output is not repeatable, because no temperature or seed is set.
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

Four members, each with a period as code steward (D-001, D-006, D-010, D-011 and the 2026-11-30 rotation entry in DECISIONS.md). The table counts merged pull requests by author as of 2026-12-07. It measures activity, not contribution: review, pairing, testing and documentation show up here only partly.

| Member        | Merged PRs                                                                                                | Main areas                                                                              |
| ------------- | --------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| tmp54         | #23, #25, #28, #29, #31, #35 (and #37, merged into the accounts branch, which reached `main` through #36) | Frontend rebuild, OpenAPI client generation, AI guidelines, audit fixes, tooling and CI |
| alviningithub | #11, #12, #13, #33, #36                                                                                   | Evaluation plan, first prototype, structured-output fix, GitHub link documentation      |
| currychang13  | #1, #2, #3, #8, #27, #30, #32, #38, #39, #40                                                              | Repository setup, AI guidelines, answer consistency fix, CP2 documents and worksheets   |
| mace6728      | #24, #26, #43 (open)                                                                                      | Prompt test suite and extra cases, seed data, setup tasks and handoff README            |

> TODO: each member adds two or three lines in their own words about what they worked on and what they reviewed. Check the areas against your own memory: the list above comes from PR titles.

### How the collaboration worked

- **Pull requests into `main`.** Work went through PRs, 31 so far (GitHub numbers issues and PRs together). The PR template asks each author to disclose AI assistance and how they checked the change.
- **Code steward rotation.** One person at a time watches the merge state of the repository; all four of us held the role (D-001, D-006, D-010, D-011).
- **Decisions in writing.** Significant decisions are numbered entries in DECISIONS.md with options, the trade-off accepted and the level of AI involvement ([AI_GUIDELINES.md](../AI_GUIDELINES.md)). AI sessions worth keeping are saved in `promptlogs/` (sessions 001 to 006).
- **Merge day.** Before CP2 we got `main` clean in one session with all four present, and ran a fresh-clone test by a member other than the steward. The worksheet is [merge_day.md](merge_day.md).
- **How AI was used.** Claude Code and Codex wrote or proposed much of the code. The decision entries record the level for each, and most are "Recommended" or "Generated". In D-009, D-013 and D-016 a member overrode the AI's recommendation, and the entry says why. D-005 is the clearest warning: every AI test mocked the model, so the suite passed while the real API rejected every request.

### Retrospective

> TODO: the team writes this together, in one session. The prompts below come from our own record. Replace them with your answers.

**What went well**

- TODO. Candidates from the record: the generated API client stopped contract drift; the fresh-clone test found the setup worked for someone who did not write it; the prompt test suite caught that a check was wrong.

**What did not go well**

- TODO. Candidates from the record: large PRs were hard to review and merge (merge day worksheet, team check); the first real-API call failed after all mocked tests passed (D-005).

**Three things we would do differently**

1. TODO
2. TODO
3. TODO

Evidence to draw on when choosing them, so the answers are specific rather than general:

- Decision numbers and prompt log numbers collided because two people took the next number at the same time: entries with a date instead of a number, two logs in one file, and later the accounts work took `session-007` and `session-008` while the cleanup was being written, so the prompt test suite logs became 009 and 010. We first closed the cleanup PRs and then reversed that on 2026-12-07 (D-022). The DECISIONS.md intro now says to check open PRs before taking an ID.
- The merge day record said PR #36 was merged when it was not; it merged on 2026-12-07. We corrected the record ([merge_day.md](merge_day.md)). Writing an outcome down before it is true is a habit to examine, and so is a long-lived feature branch that collects its own follow-up PR (#37 went into the branch, not `main`).
- Seed data, the demo script and the configuration reference were written in Phase 3, after the walking skeleton. Writing the setup steps when the first prototype landed would have left them cheaper to keep current.
- Some DECISIONS entries lack the options and evidence the template asks for (D-001, D-006, D-011, D-012). A check in the PR template would catch them.
