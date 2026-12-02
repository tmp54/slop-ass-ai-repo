# Developer handoff interim evaluation report

## Evaluation questions

1. Can a sender and receiver complete a handoff while the sender retains approval authority?
2. Are failures recoverable without losing notes or silently changing an existing answer?
3. Does the receiver understand the next steps more accurately, sooner, or with fewer clarification questions than with a manual template?
4. Does AI drafting/comparison help enough to justify its review burden, delay, and possible mistakes?

Existing tests primarily address the first two questions. The third and fourth need external-user and comparative evidence.

## Evidence collected

| Date and scope                         | Method and result                                                                                                                                                                                             | What it supports                                                                    | What it does not establish                                                                         |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| 2026-11-29, PR #13                     | [Session 001](../promptlogs/session-001.md): real forced-tool request failed; structured-output draft and comparison succeeded after the fix. Author reported the app workflow working                        | Failure–fix–rerun and model/API compatibility for that run                          | Outside-user usability, semantic accuracy across varied cases, or GitHub-fetch reliability         |
| 2026-11-29 to 30, PR #27               | [Session 002](../promptlogs/session-002.md): regression checks for blanks, duplicates, answer status, and completion guards                                                                                   | Answer invariants and lifecycle behavior on the recorded revisions                  | Simultaneous-request stress behavior or historical-data cleanup                                    |
| 2026-11-30, after cb6e769              | Separate synthetic-input live harness: real drafting/comparison and HTTP lifecycle passed. A wrong 200 expectation for restatement was corrected to the API's 201 before the complete run passed              | Real AI and backend worked together on that synthetic example                       | Browser interaction or the bundled opt-in pytest having run                                        |
| Team reflection, reported in this chat | Team said all four could run the main task, identified large PRs as a merge obstacle, and chose smaller PRs                                                                                                   | Team's self-reported readiness and process lesson                                   | Independent fresh-clone observation or external-user evidence                                      |
| 2026-12-01 to 02, later UI/audit work  | [Sessions 005](../promptlogs/session-005.md) and [006](../promptlogs/session-006.md) record UI checks and audit fixes. Session 006 reports 94 backend and 59 frontend tests after the GitHub-link restriction | Historical engineering evidence for those changes                                   | A fresh whole-repo run in this documentation session or browser validation                         |
| 2026-12-02, current AI subset          | `uv run --locked pytest tests/ai -q -rs`: **24 passed, 1 skipped**, Python 3.15.2 and locked dependencies                                                                                                     | Current prompt assembly, error handling, output validation, and SDK contract checks | Live-model quality: the skipped test requires explicit opt-in; most passing tests use fake replies |

The historical whole-suite totals differ because the code and tests changed. They should not be combined into a single score. This documentation session reran only the AI subset.

## Feedback from two users

| Participant | Reported feedback                                                                       | Related design response                                                                             | Follow-up check                                                         |
| ----------- | --------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| 陳詩瑋      | When drafting failed to produce a brief, saved-state and recovery behavior were unclear | Preserve notes, show submitted state, and provide clear retry/error feedback; related to PR #13/#35 | Can the participant retry without creating a duplicate handoff?         |
| 林恆佑      | Stale answer state across tabs made it unclear which answer was saved                   | Write-once answers, Answered/Unanswered status, and conflict refresh; related to PR #27             | Can the participant identify the authoritative answer after a conflict? |

## Findings and design implications

**Correct output shape is necessary but insufficient.** The initial API mismatch survived mocked tests. Real SDK serialization and selected live calls now complement unit tests. Human review still needs to catch factually incorrect but schema-valid text.

**Clarification history needs stable semantics.** Rejecting duplicate answers preserves the original statement and timestamp. This intentionally trades away in-place corrections. A follow-up trial should check whether that trade-off confuses participants or forces workarounds.

**Role and state boundaries need both code and understandable UI.** Only senders may approve/confirm/complete; receivers cannot read the draft content before approval in the current implementation. Selected roles do not provide authentication. The current API/client generation and visibility rules differ from the older tested branch. D-014 also makes confirmation complete the handoff in one action and migrates old audit rows, so historical lifecycle results must keep their revision context.

**Understanding the tool is a team task.** The team identified the AI-comparison/sender-confirmation step as explainable only by its author. Pairing and an explanation by a non-author are still needed; agreement about the product's purpose does not establish code comprehension.

## Phase 3 evaluation plan

The existing [evaluation plan](../EVALUATION_PLAN.md) proposes timing, clarification counts, and feedback, but its “two positive responses” threshold cannot establish improvement. The protocol below is a proposal for team review, not an already-run study.

**Baseline:** A structured GitHub issue template with progress, decisions, remaining work, blockers, and references; the receiver comments with a restatement and the sender confirms. This keeps the comparison focused on what the tool adds beyond simply imposing structure.

**Method:** Each pair performs two comparable handoffs, one with the baseline and one with the tool. Use different but matched synthetic tasks and alternate condition order. Prepare five important facts per task before the sessions. An observer records behavior; score restatements against that answer key, not by agreement with an AI judgment.

| Measure               | Operational definition                                                                                  | Interpretation                                            |
| --------------------- | ------------------------------------------------------------------------------------------------------- | --------------------------------------------------------- |
| Understanding         | Number of the five predefined facts accurately captured in the receiver restatement                     | Primary quality measure; do not trade it away for speed   |
| Time                  | Elapsed time from release of the reviewed handoff to first restatement; record interruptions separately | Comparable baseline and tool start/end events             |
| Clarification         | Questions asked during a fixed 15-minute observation window, including spoken/chat questions            | App question count alone misses off-platform questions    |
| Task completion       | Both people reach agreed confirmation without facilitator rescue                                        | Record failures and help, not just successful completions |
| Confidence and burden | Receiver confidence from 1–5 plus short debrief on drafting/review effort                               | Secondary subjective evidence                             |

**Proposed directional targets:** At least one additional correctly restated fact on average and 30% fewer clarification questions without worse completion outcomes. Report per-pair results as well as averages. If the baseline produces zero questions, do not compute a percentage reduction for that pair. Six pairs can show directions and usability problems, not population-level proof.

**AI value check:** After the primary comparison, use a small formative comparison with a manually prepared brief to test whether AI assistance adds benefit. Do not conflate the benefit of a structured workflow with the benefit of the model.
