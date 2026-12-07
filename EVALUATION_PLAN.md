# Evaluation Plan

## Problem Grounding

1. Who specifically has the collaboration problem you are addressing?

Programmers that need work handoff, which exist in every long term project.

2. What do they currently do instead of your tool?

Find clues in Github, read the docs that is long, and ask question to sender using chat apps.

3. What would be observably different about their collaboration if your tool worked?

They can use a shorter time to complete the handoff without the loss of handoff quality.

## Evaluation Plan Draft

- Success definition — Receivers understand the handoff faster and need fewer clarification questions. We measure time to understand (from the sender's approval to the receiver's restatement, from the app's transition timestamps) and the number of clarification questions (the app's `question_count`). Positive feedback is secondary.
- Target users — Programmer that need to handoff some code
- Method — Superseded by D-025 (matched handoffs, tool against a structured-issue baseline, scored against a prepared answer key). The CP1 draft was: ask someone to try our system and collect feedback with a Google form.
- Minimum evidence threshold — Superseded by D-025 (targets of one more correctly restated fact and 30% fewer questions, reported per pair). The CP1 draft, "at least two person give positive feedback", cannot show improvement and no longer counts.
