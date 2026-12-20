# Pilot sessions, 2026-12-16

A small pilot of the handoff tool with six people in three pairs. It ran only the tool condition: there was no GitHub issue template (baseline) condition, so it does not compare the tool with anything. It is the evidence for the observations in section 2 and the pilot results in section 3 of [final_report.md](final_report.md). Read the limits below before quoting any number.

People are named P1 to P6. The real names are held by the team and are not in the repository.

## What was run

- **Pairs and roles.** P1 and P2, P3 and P4, P5 and P6. Each pair did two handoffs and swapped roles between them, so every person sent one handoff and received one. Tasks A (move profile photo uploads to object storage) and B (cursor paging for the audit-log API) from the baseline study kit were used, one per handoff, in alternating order. Each has a planted trap: Task A has `/uploads`, which a nightly job still reads, and Task B has a nightly CSV export job that still calls the old endpoint with `page=`.
- **Interface.** The web app, used by the participants themselves, without a facilitator guiding them.
- **App version.** `d894306`, which is `main` as of 2026-12-07. It does not have the Markdown rendering (#47), the fixes in #48 or the v4 prompts (#49).
- **Participants.** Six classmates of the team's members. None of them is a member of the team.
- **AI.** The app used the built-in stub. It returns the same placeholder draft whatever the notes say (text starting "(stub)") and, for a restatement, the single comment "(stub) Restatement was not analysed". No real AI drafting or comparison took place.
- **Times.** mace6728 recorded the times by hand.
- **Scoring.** Each restatement was scored for the five facts in the answer key by mace6728. It was not blind, and mace6728 is a member of the team that wrote the answer key and built the tool, so it was not scored independently.

## The six handoffs

H is the handoff number in the app. Condition is the condition of the handoff, as labelled during the sessions.

| Handoff | Sender → receiver | Task | Condition   | Facts correct (0 to 5) | Receiver time (s) | Sender preparation (s) | Sender review (s) | Questions | Interruptions | Completed without help | Receiver confidence (1 to 5) |
| ------- | ----------------- | ---- | ----------- | ---------------------- | ----------------- | ---------------------- | ----------------- | --------- | ------------- | ---------------------- | ---------------------------- |
| H4      | P1 → P2           | A    | tool        | 5                      | 189 \*            | 8                      | 7                 | 0         | 0             | yes                    | 5                            |
| H7      | P2 → P1           | B    | tool        | 5                      | 255 \*            | 0                      | 8                 | 0         | 0             | yes                    | 5                            |
| H3      | P3 → P4           | B    | tool        | 5                      | 201 \*            | 11                     | 2                 | 1         | 1             | yes                    | 5                            |
| H6      | P4 → P3           | A    | tool        | 5                      | 19                | 6 †                    | 5 †               | 0         | 0             | yes                    | 4                            |
| H2      | P5 → P6           | A    | tool        | 5                      | 16                | 0                      | 6                 | 0         | 0             | yes                    | 5                            |
| H5      | P6 → P5           | B    | tool_manual | 5                      | 8                 | 0                      | 8                 | 0         | 0             | yes                    | 5                            |

\* About three to four minutes of this time was a technical delay or a dropped connection, not reading time.

† P4 wrote the brief before noting "go", so the sender times for H6 are too low.

## Limits of these numbers

- **No baseline.** Nothing here compares the tool with a GitHub issue template.
- **No real AI.** The app used the stub, whose draft is placeholder text, and every sender wrote the whole brief by hand in the edit step. Even the handoffs labelled `tool` are close to `tool_manual`. The AI comparison of the restatement was not exercised either: the stub says it was not analysed, so each sender confirmed on their own reading. This pilot says nothing about whether the AI drafting or the misunderstanding check helps.
- **No spread.** All six restatements stated all five facts. All six also restated a distractor from the notes (the SDK against signed HTTP, hand-written cursor code, the palette, the empty state). The senders' briefs stayed close to their notes, so the restatements are close to copies of the brief. A score that cannot go any higher cannot show a difference.
- **Short times.** The receiver times of 8, 16 and 19 seconds are for receivers whose restatements were close to copies of the brief. They do not show how long a real handoff takes.
- **One participant asked a question.** P4 asked who owns the nightly export job and whether there is a date for removing `page=`. The answer was that nobody knows.
- **Not independent.** The scoring was done by mace6728, a member of the team, using a key written by the team.

## What each person said and did

Quotes are as recorded in the session notes.

**P1.** Created H4, put the trap ("do not delete /uploads") into gaps because the brief has no field for it, and had to fill in all six fields when updating the brief, including an empty references list. After creating H4: "Editing the brief from scratch was mandatory, not optional." After restating H7: "The brief was clear enough that I had no questions." Problems: no traps field, no notification or "your turn" indicator, no sign that the receiver has opened the brief. Would use it for a real handoff? Unsure, leaning yes: "With a dedicated place for traps it would be much more useful." A connection timeout added about four minutes to H7.

**P2.** Waited for updates, lost about three minutes on H4 to a connection delay. After reading H4: "The sender's brief was already clean, no gaps to chase, so I asked nothing." After H7's draft: "I basically wrote the brief directly from the notes." Problems: some fields were truncated or left empty by default even though the notes named blockers, and the app only polls, with no notification. Would use it? Unsure, leaning yes: "Structured fields plus restatement is a good forcing function."

**P3.** Created H3 and put the trap into gaps with a `TRAP:` prefix. When the receiver asked who owns the CSV export job, P3 answered "I do not know" instead of inventing a fact. After drafting: "I rewrote everything from scratch; the edit step did all the real work." After restating H6: "There's no place for 'traps' in the brief, so they ended up under gaps." Problems: no traps field, and the receiver sees the handoff in the list before it is ready to read. Would use it? Unsure, leaning yes: "It depends on having a dedicated traps section." Confidence 4, because of "unknowns: code location/repo, bucket details, no links".

**P4.** Asked the one question of the pilot, on H3: "Which team or person owns the nightly CSV export job, and is there a date by which it will be moved off page=? That decides when page can be dropped." Said: "The structured format adds a bit of clarity over a well-written note." Problems: no traps field, no notifications, and a generic one-line restatement confirmed within 12 seconds. Would use it? Unsure: the brief and the restate and confirm loop is useful, but the manual effort is high. A technical timeout cost about three minutes on H3.

**P5.** Created H2, wrote the brief from scratch and put the trap into gaps with a `TRAP:` prefix. After approving: "I just wrote the brief from scratch." After restating H5: "Restatement was easy because brief sections map 1:1 to what I was asked to cover." Problems: no traps field; updating the brief returns the whole handoff instead of the brief (minor). Would use it? Unsure, leaning yes: "It needs a dedicated traps field. Here the sender did all the work."

**P6.** Read H2 at once, since it was already approved, and restated smoothly. For H5 (`tool_manual`) replaced every brief field by hand. After reading H2: "Brief and notes agree; nothing to ask." After confirming H5: P5's restatement covered every point, including the `page=` trap, so P6 confirmed without a revision. Problems: no traps field; the receiver also sees the sender's full notes after approval, "so the brief is less essential"; the flow was too fast to give meaningful wait times. Would use it? Unsure: it depends on whether the structured brief saves more time than reading the raw notes.

## What the six pointed to

| Finding                                                                                            | Who                |
| -------------------------------------------------------------------------------------------------- | ------------------ |
| No field for traps or warnings; P1, P3 and P5 put them into gaps (P3 and P5 with a `TRAP:` prefix) | P1, P3, P4, P5, P6 |
| No notification or "your turn" signal, only polling                                                | P1, P2, P4         |
| The receiver sees a handoff in the list before its brief is ready                                  | P3                 |
| After approval the receiver also sees the full notes, which may make the brief redundant           | P6                 |
| All six brief fields must be filled in to update a brief, including empty ones                     | P1                 |
| Some fields were left empty or truncated although the notes named blockers                         | P2                 |
| Updating a brief returns the whole handoff object                                                  | P5                 |

No change to the app has been made because of these findings yet.
