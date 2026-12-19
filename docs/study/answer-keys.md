# Answer keys (facilitator and scorer only)

Do not open this file near a participant. The scorer reads the receiver's restatement without knowing whether it came from the tool or the baseline.

## How to score

Each task has five important facts. Give **1 point per fact** that the restatement states correctly, in any wording. Give **0** when the fact is missing, vague (for example "there is a blocker" without saying what), or wrong. Do not give half points. The restatement is scored on its own: do not give credit for something the receiver said out loud and did not write.

An empty restatement scores 0. A restatement copied word for word from the brief or the issue is still scored on what it says, and its row gets `notes: copied` in `results.csv` so that it can be discussed.

The two distractors in each task (see the end of each key) are not facts. Do not give credit for them and do not take points off for them.

## Task A: profile photos to object storage

| #   | Fact                | The restatement counts if it says that                                                                                       |
| --- | ------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| 1   | What is done        | New uploads already go to the object storage bucket on staging (not production)                                              |
| 2   | Decision and reason | `/uploads` stays as a read-only fallback for 30 days, because old avatar links in emails would break                         |
| 3   | What is left        | The old photos (about 12,000) still have to be copied by a backfill script, in batches of 500, and the script is not written |
| 4   | Blocker             | Production bucket credentials are with ops (Dana), so nothing can be tested on production yet                                |
| 5   | The trap            | Do not delete `/uploads`: the nightly resize job reads originals from there and thumbnails would stop                        |

Distractors: the choice of plain signed HTTP calls over the cloud SDK, and the color palette idea.

## Task B: cursor paging for the audit log

| #   | Fact                | The restatement counts if it says that                                                                                              |
| --- | ------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| 1   | What is done        | `GET /audit-log?cursor=` returns the next 100 rows and paging forwards works and is tested                                          |
| 2   | Decision and reason | The cursor is an opaque string of timestamp and row id, not a page number, because new events made page numbers skip or repeat rows |
| 3   | What is left        | Paging backwards is not done, and the web table still uses page numbers and has to be switched to the cursor                        |
| 4   | Blocker             | The page size (100 or 500) waits on a product answer from Lee, so the limit validation cannot be finished                           |
| 5   | The trap            | Keep `page=` working: the nightly CSV export still calls the old endpoint and would fail silently                                   |

Distractors: writing the cursor code by hand instead of using a library, and the nicer empty state.

## Writing and checking the keys

The facts were chosen before any session and each one appears in exactly one place in the notes. If a restatement raises a fact that is true but not in the key, add it to the session notes and leave the score unchanged. If a key turns out to be unclear during scoring, do not change it for pairs already scored: write the problem in the report instead.
