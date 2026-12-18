# session-013: Repo audit, and four fixes

- **Date:** 2026-12-09
- **Tool and model:** Claude Code, `claude-opus-5-5`
- **Related change:** branch `promptfoo-integration`, uncommitted changes on top of `2478a2a` (the handoff-ai commit from session-012). None of them belong to that work, so they are meant for their own commit.
- **Led to:** no decision entry. These are bug fixes and a test; no API schema, state machine rule or dependency changed.
- **Background:** The `ponytail` plugin was active. Prompt 1 ran its `ponytail-audit` skill, which reports findings ranked by severity, each with a concrete failing case, and changes no code.
- **Source:** Written by Claude at the end of the session.

## Prompt 1: audit the whole repo

**Author's prompt (summary):** `/ponytail:ponytail-audit`, no scope named, so the whole repo.

**What Claude did:** assumed the README's load (a prototype with a handful of users, one backend process, supervised trials) and read the paths where a mistake costs the most: the backend's `auth.py`, `routes.py`, `services.py`, `schemas.py`, `views.py`, `state_machine.py`, `db.py`, `errors.py` and `main.py`; the frontend's Markdown renderer, API client, session store and `useHandoff`; and `docs/deployment.md`. It swept for unused exports and functions (the only hits were route handlers and promptfoo's `call_api`, which are called by name). Two findings, both confirmed before reporting:

| #   | Finding                                              | Concrete case                                                                                                                                                                                                                                                                |
| --- | ---------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Unexpected server errors look like "backend is down" | A route that raises returned a plain-text 500 without `access-control-allow-origin`, while `/health` had it (checked with FastAPI's `TestClient` and an `Origin` header). The browser hides such a response, so the app shows "Could not reach the backend".                 |
| 2   | Overlapping requests can apply the same step twice   | Each event loads the handoff, checks the state, and writes later. `restate` and `redraft` call the AI in between, so a second tab within those ~10 seconds also passes the check, storing a second restatement and a second audit row in `transitions`, the evaluation data. |

Not reported, because they are documented decisions: open registration and unlimited sign-in attempts (`docs/deployment.md`, D-019, D-020), and the `/users` endpoint marked as a shortcut.

## Prompt 2: fix both, then audit the rest

**Author's prompt (summary):** Fix both, then check the Vue components, the router guard, `seed.py` and the migrations.

**What Claude did:**

- **1:** `catch_unexpected` in `backend/app/errors.py` turns any exception no handler expects into `500 internal_error` in the usual error shape, and logs it. `main.py` adds it before the CORS middleware, so CORS wraps it and adds its header. A test in `tests/test_api.py` makes a redraft fail with `RuntimeError` and checks the JSON body and the CORS header.
- **2:** `_transition` in `backend/app/services.py` updates the state with `WHERE state = <the state the request loaded>` (compare-and-set, as `answer_question` already does) and raises `InvalidTransition` (409) when no row changed, so the losing request writes nothing. A test lets the stubbed AI call move the handoff on mid-request and checks for a 409, no restatement and no extra transition. Run against the old `_transition`, that test failed, so it does guard the bug.
- `backend/docs/api-contract.md` (the new 500 and the extra meaning of 409), `backend/docs/state-machine.md` and `AGENTS.md` describe both.

Then the second part of the audit:

- **Router guard:** pages need a session, and a signed-in user goes from the sign-in page to the list. No finding.
- **`seed.py`:** refuses a non-empty database without `--force`, runs every step through `services` (so it gets the compare-and-set too), and keeps its AI offline. No finding.
- **Migrations:** a fresh database migrated to `head` showed no difference from the models (`alembic check`), and a downgrade to `base` worked. But the tests build their tables from the models, and `test_migrations.py` only checked that tables exist, so nothing would catch a model change without a migration.
- **Vue components:** `BriefEditor` resets only when the brief's version changes, so polling never overwrites typing, and the new-handoff form validates like the server. But `HandoffView` mounted the editor only while `handoff.can('edit_brief')`, which is false during any request. A throwaway test that saved against a server returning 500 found the progress field back at the saved `'p'` instead of the typed text: the editor unmounts mid-save and comes back without the edits. The question and restatement forms avoid this with `|| sending`.

| #   | Finding                                             | Severity   |
| --- | --------------------------------------------------- | ---------- |
| 1   | A failed brief save throws away the sender's edits  | Must fix   |
| 2   | Nothing checks that the migrations match the models | Should fix |

## Prompt 3: fix both

**Author's prompt (summary):** "Let's fix both."

**What Claude did:**

- **1:** `HandoffView` mounts the editor on `d.available_actions.includes('edit_brief')`, which does not change while a request runs; the editor's own `busy` prop disables its buttons and shows "Saving…" again. The throwaway test became a real one in `HandoffView.test.ts`. With the change stashed it failed, and with it back it passed.
- **2:** the test that migrates a fresh database to `head` now also asserts that Alembic's `compare_metadata` finds no difference from the models. With a column added to the `users` model and no migration, it failed and named the column (`add_column ... nickname`); `models.py` was then restored. `AGENTS.md` describes the stricter test.

**What went wrong on the way:**

- The first throwaway frontend test printed its result with `console.log`, which the output filter dropped; it was rewritten with an assertion.
- ruff reported a too-long test name before the formatter wrapped it.

## Prompt 4: this log

**Author's prompt (summary):** "Write the session log."

## Verification (run by Claude)

- Backend: format, lint, typecheck, and 86 tests pass (the migration check extends an existing test).
- Frontend: lint, format and typecheck pass, and 90 tests pass with 1 skipped (the live-backend test).
- The race test, the editor test and the migration check each failed against the broken version, and pass now.

## Not verified

- Nothing was tried in a real browser: the 500 message the app now shows, and the editor staying on screen during a slow save.
- The rest of `LoginView`, `HandoffListView` and the small display components were read only for what they render.
- Real concurrent requests against the running server: the race was simulated inside one request.
