# Walking Skeleton: Team Worksheet

## One session, all four of you together | about 75 minutes | one worksheet per team

**What this is.** A single working session where your team gets the thinnest possible version of your tool running from input to output, together. It does not need to be good. It needs to **run**, and all four of you need to have had your hands on it.

**What this is not.** It is not a list of things to finish. If you only complete Parts 1 to 4, that is a good session. Your teamwork during these 75 minutes matters more than how much code you end up with.

**When.** First of the two team sessions, before merge day and before you submit CP2: by **[DATE]**. Pick a time when all four of you can be together, in the same room or on one call where you can share a screen.

**Already have something running?** Good. Part 2 has a route for you: you trace the path together, then build the next thin slice.

**What you hand in (for CP2).**

1. This worksheet, filled in and saved in your repo as `docs/walking_skeleton.md`
2. A link to the **merged pull request** from this session

_Companion pages: `team_sessions_guide.md` (what both team sessions are for) and `merge_day_worksheet.md` (the next session)._

**Before you start (5 minutes, everyone).** Each of you will build a piece, so make sure **everyone can clone the repo and run the project on their own machine**. You will also need **one shared screen** for connecting the pieces (Part 3b) and for the review (Part 4). API keys stay in environment variables. Never paste a key into the worksheet, the PR or a chat.

---

## How to use this worksheet

- **One person types** into this file while everyone talks. Swap the typist at each Part.
- Answers can be short. A sentence is fine.
- ★ marks the parts to protect if time runs short. Parts without a ★ can be shortened or skipped. Write "skipped, no time" and move on; that is a fine answer.
- If something blocks you, **do not hide it**. Write it in Part 5. A blocker found now is the point of this session.

---

## Part 1 ★ | Say what the tool does in one sentence (10 min)

Take turns: each person writes their own sentence **alone for 2 minutes**, then read all four aloud and agree on one.

> Our tool helps **[who]** to **[do what]** by **[how, in plain words]**.

|                     | Sentence                                                                                                                                                                         |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Person A            | Our tool helps developers hand over unfinished work by turning their notes into a clear summary for the next person.                                                             |
| Person B            | Our tool helps developers taking over a task understand its progress and remaining work by letting them ask questions and explain their understanding.                           |
| Person C            | Our tool helps teammates check that a handoff is understood by using AI to flag possible misunderstandings for them to review.                                                   |
| Person D            | Our tool helps developers complete a clear handoff by guiding them through reviewing a summary, answering questions, and confirming understanding.                               |
| **Agreed sentence** | **Our tool helps developers hand over unfinished work to a teammate by organizing their notes, supporting questions, and checking that both people understand what comes next.** |

**Did all four sentences match?** ☐ Yes ☑ Mostly ☐ No

If they did not match, that is a useful finding. Write down the difference you had to settle:

>

---

## Part 2 ★ | Draw the path and split the work (10 min)

**1. Draw the path**

```text
[Sender enters notes and links]
    → [AI drafts a summary; sender reviews]
    → [Receiver asks questions and restates understanding]
    → [AI flags misunderstandings; sender confirms]
    → [Completed handoff with recorded answers and status]
```

**2. Check where you are**

☐ **No (Route 1).**  
☑ **Yes (Route 2).**

> The prototype supports the full handoff workflow. Real AI drafting and backend lifecycle checks have passed. Role selection is still a prototype shortcut rather than authentication.

**Our goal for today**

> Integrate and verify consistent question handling: a receiver asks a question, the sender answers once, both see its answered status, and duplicate or blank answers are rejected. After completion, no new questions or answers are accepted.

**3. Split the building**

_These tasks reflect work already present on the remote branches; they are not claims that all four branches are unfinished._

| Person or pair | Building task                                                                    | Receives                                             | Returns                                                               | Branch name                       |
| -------------- | -------------------------------------------------------------------------------- | ---------------------------------------------------- | --------------------------------------------------------------------- | --------------------------------- |
| alviningithub  | Trace and verify the prototype’s sender-to-receiver workflow and API connections | Notes, links, role selection, and user actions       | Saved handoff, summary, questions, restatements, and lifecycle status | `prototype`                       |
| alviningithub  | Verify real AI response handling, including truncated or refused replies         | Notes and links, or a brief and receiver restatement | Validated brief, misunderstanding list, or AI error                   | `fix/structured-outputs`          |
| currychang     | Integrate write-once answers, validation, status badges, and conflict refresh    | Question ID, answer text, role, and handoff state    | Saved answer and updated UI, or a clear 409/422 error                 | `fix/question-answer-consistency` |
| tmp54          | Verify the combined changes against shared quality and CI checks                 | Integrated code, tests, and dependency lockfiles     | Test, lint, formatting, type-check, and build results                 | `code-quality`                    |

**Agreed hand-offs**

> The AI adapter returns validated data or an AI error. The backend stores the handoff and enforces role/state rules. The frontend renders API responses and refreshes after answer conflicts. Shared checks verify that these pieces still work together.

**Route 2 only: boxes only their author could explain**

> To be confirmed during the team’s code trace. Agreement on the project does not establish that everyone can explain each implementation. Pair on any box a second person cannot explain.

**Things we are leaving out on purpose today**

> Authentication, notifications, deployment, answer editing/version history, historical blank-answer cleanup, and concurrent-load testing.

---

## Part 3 ★ | Build your piece, then connect them together (30 min)

**3a. Build (20 min, separately).** Each person or pair builds their task on their own branch, using the hand-offs from Part 2. AI tools are fine, but **you must be able to explain what you keep**. Stuck for about five minutes? **Fake it at your edge:** return a hard-coded answer in the agreed format so the others are not blocked, and write down what you faked.

**3b. Connect (10 min, together, one shared screen).** Bring the pieces into one branch (`skeleton`), **one piece at a time, in path order**. For each piece:

1. **Someone who did not write it** reads it and says in one or two sentences what it does. The author corrects them if needed
2. Merge it into `skeleton` and **run the example through**
3. If the connection fails, fix it together: usually the hand-off format did not match

| Piece                                                          | Built by                                                                       | Explained by  | Connected? (yes / with a fix / not yet) | What we had to fix at the connection                                                                                                                              |
| -------------------------------------------------------------- | ------------------------------------------------------------------------------ | ------------- | --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Notes and links → saved handoff, sender/receiver screens       | alviningithub (`prototype`, PR #12)                                            | currychang    | Yes                                     | Connected the Vue frontend to the FastAPI backend through the shared API contract. No separate connection failure is recorded for this merge.                     |
| Notes → AI brief; receiver restatement → misunderstanding list | alviningithub (`fix/structured-outputs`, PR #13)                               | tmp54         | With a fix                              | The real model rejected forced tool calls. Changed to JSON-schema structured output and validated the returned text. Added SDK contract coverage.                 |
| Receiver question → saved answer and visible answer status     | currychang (`fix/question-answer-consistency`, PR #27)                         | alviningithub | With a fix                              | Prevented answer overwrites, rejected blank answers, added status badges, and refreshed stale UI state after `already_answered`.                                  |
| Combined application → shared automated checks                 | tmp54 (`code-quality`, PR #23), with follow-up integration fixes by currychang | alviningithub | With a fix                              | Aligned formatting, test annotations, frontend lint, and SQLAlchemy result handling with the new checks. Used the required Python 3.15 and pinned frontend tools. |

**Where did it first run end to end?**

> **2026-11-29, exact time not recorded:** `promptlogs/session-001.md` records the author successfully trying the whole pipeline through the app after the structured-output fix. A separate real-AI HTTP lifecycle check passed on **2026-11-30**, including the question/answer safeguards.

**What did we fake or stub?**

> Automated backend tests use a stub AI pipeline; AI unit tests mock model responses and GitHub fetching. The frontend HTTP integration test also ran against a backend using stub AI. Separately, real Anthropic drafting, comparison, and the backend lifecycle passed using synthetic demo-counter notes and no links. Role selection remains a prototype shortcut rather than real authentication. Real GitHub-link retrieval and a browser walkthrough were not covered by that later live run.

---

## Part 4 ★ | Open the pull request together (15 min)

1. Open **one pull request** from your `skeleton` branch to `main` (it keeps everyone's commits, so all four of you show in the history), using your PR template. Fill in **"What this PR does"** in your own words, with the **author reading it aloud**.
2. The **current code steward** reviews it **on screen with everyone watching**. The steward leaves at least one real comment: a question, a concern, or a specific suggestion. "Looks good" on its own does not count.
3. The author responds to the comment (answers it or changes the code).
4. The steward approves and merges.

If your team is changing stewards, the incoming steward approves this one as their first action. If you are unsure whose turn it is, check `DECISIONS.md`.

|                                  |                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| -------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Link to the merged PR            | https://github.com/tmp54/slop-ass-ai-repo/pull/30                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Steward who reviewed             | mace6728                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| Steward's comment (copy it here) | The recorded integration checks show that the skeleton pieces connect successfully: sender notes become an AI-generated brief, the receiver asks questions and restates their understanding, and the sender confirms and completes the handoff. The question/answer safeguards were also verified through the live backend with real AI using synthetic input.This PR documents that work rather than introducing new application behavior. I reviewed the PR information but did not rerun the app for this comment.Question for the author: Who will perform the fresh-clone walkthrough using only the README, and where will you record the result before CP2 submission? |
| How the author answered          | I’ll perform the fresh-clone walkthrough as someone other than the current steward, following only the README. I’ll record whether setup works without help, any missing instructions, and the end-to-end result in Part 3 of the merge-day worksheet. Any remaining blockers will also be recorded in the merge-plan outcome in `DECISIONS.md` before CP2 submission.                                                                                                                                                                                                                                                                                                        |

**Add one line to `DECISIONS.md`** about the biggest choice you made today (for example, what you cut, what you faked, or a hand-off format you agreed):

>

---

## Part 5 | Team check (5 min)

Answer these together, honestly. Nobody is graded on how good the answers sound.

1. **What worked well in how we worked together today?**

   > We agreed on the tool’s purpose and used the existing branches and merge history to trace the workflow. Specific PR feedback helped us improve validation, UI refresh behavior, and documentation.

2. **What was hard or awkward?**

   > Integration involved more than merging code: tool versions, formatting rules, and type checks needed attention. We also had to distinguish tests using stub AI from checks that actually called the live model.

3. **Who had the least chance to contribute, and what would help next time?**

   > We still need to confirm this together rather than infer it from commit counts. Next time, each person will explain a piece they did not write, and anyone unfamiliar with the AI pipeline will pair with its author.

4. **What is the one thing we will do differently in the next team session (merge day)?**

   > Rotate the driver for each merge, and have that person run the agreed checks before moving to the next PR.

5. **Blockers we found and who will follow up:**

   > Formatting and tool-version mismatches caused failed checks; tmp54 will help verify the shared setup instructions. currychang will check that the worksheets, decision references, and test records agree. The current steward, mace6728, will coordinate the remaining PR review and arrange a fresh-clone walkthrough by someone other than the steward.

---

## Quick checklist (for you, not for grading)

☐ All four of us were present for the session
☐ All four of us built a piece, and each piece was explained by someone who did not write it
☐ We have one agreed sentence about what the tool does
☐ The pieces connected and something ran from input to output (Route 2: the new slice works), even if some parts were faked
☐ The PR was reviewed by the steward with at least one real comment, and merged
☐ We saved this worksheet as `docs/walking_skeleton.md` and added a line to `DECISIONS.md`

If you could not tick all of these, that is okay. Write what happened in Part 5 and submit what you have.
