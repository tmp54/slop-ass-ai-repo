# Developer handoff design rationale

Prepared 2026-12-02 for [Checkpoint 2](https://csic30216-fall26.denniswang.net/project/cp2/). This is a retrospective draft based on repository state `fd3e28f`; December changes are identified as later work. The user feedback below was confirmed by the team on 2026-12-02; the actual session dates were not supplied.

## Problem and intended users

Our tool helps developers hand over unfinished work to a teammate by organizing their notes, supporting questions, and checking that both people understand what comes next. The intended users are senders and receivers in small student software or research teams. A branch and a short chat message may say what changed without explaining what remains unfinished, which decisions are settled, or which blockers the receiver must handle.

The design hypothesis is that an explicit receiver restatement and sender review expose misunderstandings earlier. We have evidence that the workflow runs, but have not established that it improves handoff speed or accuracy over a structured issue template.

## Interaction and human responsibility

```text
Sender notes and GitHub links
  → AI draft, sender edits and approves
  → Receiver questions and restatement
  → AI flags possible mismatches, sender reviews
  → Sender confirms and the handoff becomes completed
```

Approval releases the brief to the receiver. In the current implementation, sender confirmation completes the handoff in one action (D-014). Earlier versions required a separate completion action. If the sender requests revision, the receiver can restate again. The AI organizes input and proposes questions; it cannot approve a brief, decide whether the receiver understood, or complete the handoff. The state machine enforces that boundary independently of the prompt.

The current prototype uses a selected role, not authenticated identities. It is suitable for supervised team trials, not an access-controlled production service.

## Decisions and alternatives

| Decision                                               | Why it fits the task                                                                              | Alternative and accepted cost                                                                                               | Record                                                                                          |
| ------------------------------------------------------ | ------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| Structured brief with sender approval                  | Gives the receiver predictable sections while letting the sender correct AI output before sharing | Free-form chat is quicker to start but easier to leave incomplete; the review step adds sender effort                       | [D-002–D-004](../DECISIONS.md), [workflow](../backend/docs/state-machine.md)                    |
| Receiver restatement, followed by human confirmation   | Makes understanding inspectable instead of treating “read” as “understood”                        | A checkbox is cheaper but provides little evidence of understanding; restatement can feel repetitive                        | [Walking skeleton](walking_skeleton.md)                                                         |
| AI suggestions with bounded authority                  | Natural-language organization and comparison are useful assistance; decisions remain with people  | A manual template avoids model cost and error. Whether AI adds enough value still needs comparison                          | [Prompt card](prompt_documentation_card.md)                                                     |
| Schema-constrained AI output                           | A validated shape connects AI output to predictable interface fields                              | Forced tool choice failed with the configured model; schema validation still cannot establish factual correctness           | [D-005](../DECISIONS.md), [session 001](../promptlogs/session-001.md)                           |
| Write-once answers and explicit status                 | Preserves the first clarification and makes pending questions visible                             | Versioned answers would allow correction but add history and editing rules; write-once answers cannot be corrected in place | [D-007 and D-008](../DECISIONS.md), [PR #27](https://github.com/tmp54/slop-ass-ai-repo/pull/27) |
| Confirmation completes the handoff                     | Removes a redundant final step with no additional decision                                        | A separate Complete button added an intermediate state and failure path; D-014 removes it and migrates old records          | [D-014](../DECISIONS.md), December refinement                                                   |
| Generated API client and one source for response types | Reduces drift between backend schemas and frontend state                                          | Handwritten types are initially simpler; generation adds tooling and contract-regeneration steps                            | [D-009](../DECISIONS.md), later integration work                                                |
| Persistent errors plus transient notifications         | A failure stays visible, while notifications reach people elsewhere on the page                   | Inline-only feedback can be missed; notifications add visual traffic and need browser evaluation                            | [D-015](../DECISIONS.md), December refinement                                                   |
| Hide notes and links until approval                    | Keeps the sender-review promise consistent across all sender content                              | Earlier visibility gives receivers more context but bypasses review; selected roles still are not authentication            | [D-017](../DECISIONS.md), December audit fix                                                    |

## Feedback from two users

The team confirmed that 陳詩瑋 and 林恆佑 used the tool and gave feedback matching the two issues below. These are team-reported paraphrases, not verbatim quotations or independently observed sessions. Session dates, tested revisions, and whether the participants are outside the team still need to be recorded.

### User A: 陳詩瑋 — difficulty obtaining an AI brief

**Reported task:** Enter handoff notes as a sender and obtain an editable brief.

**Reported feedback:** When drafting did not produce a brief, it was unclear whether the notes had been saved and how to continue. Clear saved-state feedback and a visible retry action would help avoid submitting the same handoff again.

**Related engineering evidence:** PR #13 records the real API rejecting forced tool choice despite passing mocked tests. PR #35 later improved handling of unexpected drafting failures. The participant's experience does not by itself establish which technical failure occurred in their session.

**Design response:** Preserve saved notes and the submitted state, expose retry/error feedback, and verify the real SDK request format. These fixes are independently recorded in PR history; the session date is unknown, so this document does not claim the feedback preceded or caused them.

**Follow-up:** Ask 陳詩瑋 to retry the current flow and check whether saved work and the next action are clear without help.

Sources: [PR #13](https://github.com/tmp54/slop-ass-ai-repo/pull/13), [session 001](../promptlogs/session-001.md), [session 006](../promptlogs/session-006.md).

### User B: 林恆佑 — uncertainty about saved answers

**Reported task:** Use the question/answer flow and check answer state across tabs.

**Reported feedback:** An answered question could still look unanswered in another tab, making it unclear which answer was saved. Clear Answered/Unanswered status and preserving the original answer would make the clarification easier to trust.

**Related engineering evidence:** PR #27 addressed answer overwrites, added status badges, and refreshed stale UI after a duplicate-answer conflict. This supports the technical relevance of the feedback without establishing which revision the participant used.

**Design response:** Reject a second answer with `409 already_answered`, preserve the original text and timestamp, show explicit status, and refresh after the conflict. The current frontend uses query invalidation rather than the earlier Pinia store implementation.

**Follow-up:** Ask 林恆佑 to repeat the two-tab task and identify the authoritative answer, including what to do if it needs correction.

Sources: [PR #27](https://github.com/tmp54/slop-ass-ai-repo/pull/27), [session 002](../promptlogs/session-002.md), [D-009](../DECISIONS.md).

## What shaped the design and what remains unresolved

Current design inputs include implementation failures, code review, the team's walkthrough, the two users' reported feedback, and explicit design trade-offs. The team reported that large PRs complicated merging and agreed to smaller, focused PRs. It also identified the AI-comparison-and-sender-confirmation step as understandable only to its author; a second teammate should trace that code and explain it back.

The [interim report](interim_evaluation_report.md) separates engineering evidence from user evidence. Before claiming the two-session CP2 criterion is met, record each session date and tested revision, confirm that both participants are outside the team, and retain the original session notes. Link subsequent design decisions to those records. Passing tests do not substitute for observed user outcomes.
