# Baseline comparison study

This folder holds everything needed to run the Phase 3 comparison from the [interim evaluation report](../interim_evaluation_report.md): the handoff tool against a structured GitHub issue template. Nothing here is a result. `results.csv` stays empty until sessions have run.

**Question.** Does a receiver who gets a handoff through the tool understand the next steps more accurately, sooner, or with fewer clarification questions than with a structured issue template?

**Targets, set before any session** (from the interim report): on average at least one more of the five facts restated correctly, and at least 30% fewer clarification questions, without worse task completion. A pair whose baseline had zero questions is left out of the question percentage.

## What is in this folder

| File                                                     | Who sees it                      | What it is                                                                   |
| -------------------------------------------------------- | -------------------------------- | ---------------------------------------------------------------------------- |
| [tasks.md](tasks.md)                                     | Participants (the sender)        | Two matched synthetic handoffs, as the sender's scratch notes                |
| [baseline-issue-template.md](baseline-issue-template.md) | Participants (baseline handoffs) | The structured issue the sender fills in by hand                             |
| [answer-keys.md](answer-keys.md)                         | Facilitator and scorer only      | Five facts per task and how to score them. Do not open it near a participant |
| [session-template.md](session-template.md)               | Facilitator                      | Notes for one pair: observations, hesitations, misreads, debrief             |
| [results.csv](results.csv)                               | Team                             | One row per handoff. Header only until the first session                     |
| [app_times.py](app_times.py)                             | Facilitator                      | Reads the time and question count of tool handoffs from the app's database   |
| [analyze.py](analyze.py)                                 | Team                             | Turns `results.csv` into the per-pair table and the target checks            |

The repository is public, so a participant could find the answer key. Tell participants not to look, and say in the report that the key was not hidden from them.

## Before the sessions

1. **Run the tool with the real model, not the stub.** In `backend/.env` set `AI_PIPELINE=app.ai.pipeline:Pipeline` and `ANTHROPIC_API_KEY`, then restart ([configuration](../configuration.md)). Stub output is canned and would make every tool handoff look the same. Do one practice handoff with the facilitator before the first pair, to see that a draft comes back.
2. **Use a fresh database for the study** (a copy of `handoff.db` made after `mise run seed` is not needed). Create two accounts for each pair, for example `p01a` and `p01b`, so the app's records can be matched to the pair. Do not use anyone's real name as a username.
3. **Prepare the baseline.** Create a private or throwaway GitHub repository (or use a gist) where the sender can open an issue from [baseline-issue-template.md](baseline-issue-template.md) and the receiver can comment. Do not use the project repository.
4. **Print or share [tasks.md](tasks.md)** so the sender sees only their own task's notes.
5. **Pick the scorer.** A person who did not observe the session scores the restatements against [answer-keys.md](answer-keys.md), without knowing which condition produced each one. Copy the restatements into a plain list and remove the condition before scoring.
6. **Decide who observes.** Use someone other than the member who built the feature being used, so a hesitation is not explained away.

## Design

Each pair does two handoffs, one per condition. Tasks A and B are matched: each has a finished part, a decision with a reason, a remaining step, a blocker and a trap. The pair swaps roles between the two handoffs, so each person sends once and receives once. The assignment alternates condition order and which task goes with the tool:

| Pair | Handoff 1 (sender is P1) | Handoff 2 (sender is P2) |
| ---- | ------------------------ | ------------------------ |
| 1, 5 | Task A with the tool     | Task B with the baseline |
| 2, 6 | Task B with the baseline | Task A with the tool     |
| 3    | Task B with the tool     | Task A with the baseline |
| 4    | Task A with the baseline | Task B with the tool     |

With six pairs, each pattern runs once or twice, and each task is used with the tool in half of the pairs. Fewer than six pairs still run in this order: stop after pair 4 if time is short, and say so.

**What the comparison shows.** The template against the tool compares the whole workflow: the structure, the AI drafting and the restatement check together. It cannot say how much of a difference comes from the AI drafting. The [AI value check](#the-ai-value-check) is the part that addresses that, and if it is not run, the report must say that the AI-specific benefit was not tested.

## Running one session (about 45 minutes)

1. **Welcome (5 min).** Say what is being tested: the two ways of handing work over, not the participants. Say they can stop at any time and that the data uses pair numbers, not names. Do not explain how the tool is supposed to help.
2. **Handoff 1 (15 min of work).** The sender reads their task's notes, then hands the work over in the assigned condition. The receiver may ask questions. The facilitator does not answer questions about the task or the tool and does not help unless the pair is stuck for more than two minutes, in which case the help is written down.
3. **Handoff 2 (15 min of work).** Swap roles, use the other task and the other condition.
4. **Debrief (10 min).** Ask the questions in [session-template.md](session-template.md) of each person, separately if possible.

**Questions** are counted in a fixed 15-minute window that starts when the receiver can first read the handoff. Count every question the receiver asks, spoken, in chat, in the issue or in the app, and count a follow-up on the same point as a new question only if the answer did not settle it.

**Time** is from the moment the reviewed handoff is released to the receiver's first complete restatement. For the tool this is the sender's approval until the restatement, and `app_times.py` reads it from the database. For the baseline it is the moment the sender posts the issue until the receiver posts the restatement comment, from the comment timestamps or a stopwatch. Note any interruption (for example a facilitator step in) in the CSV and keep it out of the time.

**Sender time** is recorded as two separate numbers, because the receiver's time starts only after the sender has finished:

- **Preparation:** from the facilitator's "go" until the draft (tool) or the filled-in issue (baseline) is ready. For the tool this includes the time the sender takes to paste the notes and the wait for the AI draft. `app_times.py` gives the AI wait from the app's timestamps. Add a stopwatch time from "go" to the submit.
- **Review:** from the draft or the filled-in issue being ready until the sender approves (tool) or posts (baseline), covering reading it, editing and approving. For the tool, `app_times.py` gives it as the time from the AI draft appearing to the approval. A sender who posts the issue at once has a review time of 0; write that, not a blank.

If a pair's sender time is not recorded, leave the cell empty and say so in `notes`. `analyze.py` leaves that pair out of the sender-time averages.

**The receiver restates in their own words** in both conditions. In the baseline the receiver comments on the issue and the sender replies with a confirmation, as the baseline in the interim report describes.

## Recording

- One row per handoff in [results.csv](results.csv). The columns are:
  `pair, handoff_no, condition, task, facts_correct, time_seconds, sender_prep_seconds, sender_review_seconds, interruptions, questions, completed_without_help, confidence, notes`.
  `condition` is `tool` or `baseline`, `task` is `A` or `B`, `completed_without_help` is `yes` or `no`, and `confidence` is the receiver's 1 to 5 rating.
- One [session-template.md](session-template.md) per pair, saved as `sessions/pair-NN.md`, with what the observer saw. The record of where people hesitated and what they misread feeds the Design section of the report. If a finding leads to a design change, write a DECISIONS entry for it.
- Keep the raw restatements in `sessions/pair-NN.md` too, so that the scoring can be checked.
- Do not record names, emails or screen captures that show them.

## After the sessions

```bash
python3 docs/study/analyze.py                 # per-pair table and the target checks
python3 docs/study/app_times.py backend/handoff.db   # time and questions of the tool handoffs
```

Report **every pair**, including the ones where the tool did worse, and say which pairs were run with the stub or the real model. Then fill in the Study protocol, Results and Limitations parts of section 3 of the final report. The numbers show a direction and usability problems with a handful of pairs, not proof for a population.

## The AI value check

The interim report asks whether the AI draft adds anything beyond the structure. After the main comparison, if there is time, run one or two further handoffs in the same app where the sender writes the brief by hand instead of using the AI draft:

1. Use a task and a receiver who have not done that task yet, so that nobody has seen its answer key facts. The sender gets the same scratch notes.
2. The sender submits the notes, then **replaces every field of the AI draft with their own writing** in the tool's edit step. The draft is generated when the notes are submitted and cannot be skipped, so the sender sees it. Tell the sender to write their own brief and not to edit the draft.
3. The receiver restates as usual, and the answer key scores the restatement.
4. Record the handoff in `results.csv` with `condition` set to `tool_manual`, with the sender's preparation time (the time spent writing, from "go") and review time (reading it and approving). The sender's time is the point of the check: it shows what the AI draft saves or costs the sender.

`analyze.py` compares each `tool_manual` handoff with the AI-draft handoffs on the same task, on understanding and on sender preparation and review time. These rows are not part of the targets above.

The draft cannot be skipped, so a manual brief may still be influenced by it. With one or two handoffs this check shows a direction at most. If it is not run, say so in the report: the AI-specific benefit was not tested.

## Limits to state in the report

- Few pairs, students who know the team, and synthetic tasks.
- The answer key was written by the team that built the tool.
- The receiver in the tool condition sees a brief the AI wrote and the sender approved, so the comparison includes the AI's own quality, not only the structure.
- Time includes reading and thinking, not only typing, and the two conditions have different interfaces.
- The receiver's time excludes the sender's work. Read it together with the sender's preparation and review time, and say which handoffs have no sender time.
- A manual brief in the AI value check is written by someone who has seen the AI draft, so it is not a clean no-AI condition.
