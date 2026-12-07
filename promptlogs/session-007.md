# session-007: Replace the client-declared role with accounts (issue #14)

- **Date:** 2026-12-02
- **Tool and model:** Claude Code, `claude-sonnet-5-5`
- **Related change:** issue #14, the `feat/auth-login-register` PR
- **Led to:** D-019
- **Background:** The `ponytail` plugin was active, so Claude kept the change small and listed its shortcuts. Commits followed the author's rule of one intent each and under 1000 lines.
- **Source:** Written by Claude at the end of the session, at the author's request.

## Prompt 1: inspect issue 14

**Author's prompt (summary):** "Inspect issue 14".

**What Claude did:** `gh issue view` failed on the deprecated Projects (classic) GraphQL field, so it read the issue through the REST API. Issue #14 asks for a lightweight identity, a sender and receiver on each handoff, and no access for non-participants, with real auth allowed to stay out of scope. Claude summarised it and the files it would touch.

## Prompt 2: start on it

**Author's prompt (summary):** "Yes, start on it".

**What Claude did:** read `get_role`, the routes, models, session store and router. It proposed a design (an `X-User` name header, the sender names the receiver, keep integer ids) as two questions.

**Question asked:** how a receiver gets attached, and whether to move to random ids. The author rejected the dialog to clarify, so nothing was decided.

## Prompt 3: use login and register

**Author's prompt (summary):** "How about add an authentication using login and register."

**What Claude did:** replaced the plan with accounts and wrote it across the stack.

- **Backend:** `auth.py` (stdlib scrypt, bearer tokens stored as SHA-256), `User` and `AuthToken` models, `sender_id` and `receiver_id` on handoffs, an Alembic migration, and routes that derive the actor from the handoff. A non-participant gets 404.
- **Frontend:** `LoginView` for both sign-in and register, a session store holding the token, a Receiver field on the New handoff form, and the role read from each handoff. `RolePickerView` was removed.
- **Docs:** D-019, `AGENTS.md` and the API contract.
- **Choices Claude made without asking:** the sender names the receiver by username, ids stay sequential, tokens never expire.

**Verification (run by Claude):**

- Backend `just check`: 97 passed, 1 skipped. Frontend typecheck, lint, 62 tests and build passed.
- The migration ran up, down and up again on a scratch database, and `alembic check` found no drift.
- Not run: the live-backend integration test, and a browser walkthrough (the author ran the UI test afterwards and said it worked).

**What went wrong on the way**

- The first test run took 133 s because every test registered two accounts with full-cost scrypt. A fixture now lowers the cost in tests.
- `just` was not on `PATH`, so the first `just fix` calls failed silently and Claude ran the checks again through `mise exec`.
- The same missing `PATH` made the first backend commit fail in the hook. It passed through `mise exec -- git commit`.

## Prompt 4: leave walking_skeleton.md alone

**Author's prompt (summary):** Don't update `docs/walking_skeleton.md`; it is part of the assignment and stays unchanged.

**What Claude did:** it had edited two sentences there that call role selection a shortcut. It reverted the file with `git checkout`. The text is now out of date, and the author knows.

## Prompt 5: why does creating a handoff return 422

**Author's prompt (summary):** Creating a handoff with the stub AI fails with "Request validation failed" and `POST /handoffs` returns 422. Is something wrong with the notes?

**What Claude did:** reproduced the request against the app. A valid receiver gives 201. A missing `receiver`, or one with a space or `@`, gives 422, because the form only checks that the field is not empty. It told the author the notes were fine and offered to validate the format in the form.

**Not done:** the offered form validation was not requested, so it is not in the change. The author later said the UI test worked.

## Prompt 6: split into three commits, then log and PR

**Author's prompt (summary):** Commit as backend, regenerated client plus frontend, and docs. Then write this log and open a PR.

**What Claude did:** made `59bb5f1` (backend, 849 lines added), `e87bf41` (client and frontend, 514) and `dadb137` (docs), then this log and the PR.
