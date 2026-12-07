# Demo scenario

A scripted run of about 8 minutes that shows the whole handoff, with one person signing in as both people. It uses the demo data from `mise run seed`, so it works offline with no API keys.

## Before the demo

```bash
mise run setup     # once: installs dependencies, creates backend/.env, migrates the database
mise run seed      # loads the two demo accounts and three demo handoffs (fails if the database already has handoffs)
mise run dev       # backend on :8000, frontend on :5173
```

Open http://localhost:5173 and sign in as one of the demo accounts. To start over, stop the servers, delete `backend/handoff.db` (this removes the accounts too), then run `mise run setup` and `mise run seed` again.

| Account | Role in every demo handoff | Password        |
| ------- | -------------------------- | --------------- |
| `alice` | Sender                     | `demo-password` |
| `bob`   | Receiver                   | `demo-password` |

There is no role picker: a person is the sender of the handoffs they create and the receiver of the ones sent to them (D-019). To play both parts with one browser, use **Sign out** in the header and sign in as the other account, or open a private window for the second one.

The seed script goes through the same code as the API, so the demo rows have real transitions and timestamps. Its "AI" is a fixed offline script (`DemoPipeline` in `backend/app/seed.py`), not a model. To show a live AI draft, use part 3 with the real pipeline.

## What the seed loads

| #   | Title                                  | State             | Use it to show                                                                      |
| --- | -------------------------------------- | ----------------- | ----------------------------------------------------------------------------------- |
| 1   | Move nightly reports to a queue worker | `completed`       | A finished handoff: history, an answered question, the AI's flag on the restatement |
| 2   | Rate-limit the public search API       | `sender_approved` | The receiver's view, with one question waiting for the sender                       |
| 3   | Migrate CI to GitHub Actions           | `ai_drafted`      | The sender reviewing an AI draft, with highlighted gaps                             |

## Script

### 1. The sender reviews an AI draft (2 min)

1. Sign in as `alice`, the sender.
2. Open **Migrate CI to GitHub Actions**. Point out the **Sender’s notes** card and the brief next to it. The brief is labelled as AI output, and the **Gaps** section lists what the AI could not find out.
3. Click **Edit brief**, delete a gap you would resolve, and **Save as new version**. Say: the sender stays in control, and every save is a new version.
4. Click **Approve and share**. Say: until now the receiver sees nothing, not even the notes (D-017).

### 2. The receiver picks it up (3 min)

1. Click **Sign out**, then sign in as `bob`, the receiver.
2. Open **Rate-limit the public search API**. The receiver sees the approved brief, and sees that their question is still waiting (**Waiting for the sender to answer.**).
3. Use **Ask question** to ask something new, for example "Who reviews PR 118?".
4. Under **Restatement** write the next steps in your own words and click **Submit restatement**. Say: the AI compares this with the brief and the sender sees its flags next to your text.
5. Sign out and sign in as `alice` again, and use **Answer** on both questions.

### 3. The sender confirms (1 min)

1. As `alice`, open the restated handoff. Read the restatement with the AI's check beside it.
2. Show both decisions: **Request revision** (needs a comment, the receiver restates again) and **Confirm and complete**.
3. Click **Confirm and complete**. Only the sender can do this, and the AI never can (D-014).

### 4. Show the evidence (1 min)

Open **Move nightly reports to a queue worker** (already completed) and scroll to **History**. Every step has a timestamp and who did it. These timestamps, and the number of questions per handoff, are the two evaluation metrics (see `EVALUATION_PLAN.md`).

### 5. Optional: a live AI draft (1 min)

Needs `AI_PIPELINE=app.ai.pipeline:Pipeline` and `ANTHROPIC_API_KEY` in `backend/.env`, and a restart. As `alice` click **New handoff**, search for `bob` in **Receiver**, and paste the contents of `backend/tests/ai/sample_note.md` as the notes. Add a public GitHub PR or issue link, then **Create and draft brief**. Expect a few seconds, and gaps such as `content not fetched: <url>` for links that could not be read. Without the real pipeline the brief shows `(stub)` text.

## If something goes wrong

| Symptom                                        | Likely cause and fix                                                                                                                                               |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| The list is empty                              | The seed has not run, you deleted the database, or you signed in as an account that is not in the handoffs. Run `mise run seed` and sign in as `alice` or `bob`.   |
| Sign in says wrong username or password        | The seed has not run, or the account already existed with another password (the seed never changes it). Use **Create an account**, or reset the database as above. |
| `mise run seed` says the database has handoffs | It refuses to add duplicates. Reset the database as above, or run `mise run seed -- --force` to add the demo anyway.                                               |
| Every action shows a network error             | The backend is not running, or `CORS_ORIGINS` does not match the address in the browser.                                                                           |
| The AI step says the service is unavailable    | Real pipeline selected without a valid `ANTHROPIC_API_KEY`. Nothing was lost: retry, or switch back to the stub.                                                   |
| `mise run dev` fails on the frontend           | Another Vite server is already running on :5173 (the port is fixed). Stop it first.                                                                                |
