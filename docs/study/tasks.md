# Study tasks

Two made-up handoffs. All names, systems and numbers are invented. The sender reads only the notes of the task they are given. These are the notes as the sender "wrote them" in a hurry before leaving, so they are messy on purpose: in the tool condition the sender pastes them into the tool, and in the baseline condition the sender turns them into the issue template.

The sender may reword them but should not add facts that are not in the notes.

## Task A: profile photos to object storage

**Title:** Move profile photo uploads to object storage

**Notes**

> Started moving profile photo uploads off the web server's disk. I first tried the full cloud SDK and it was far too heavy for a service this small, so I switched to plain signed HTTP calls. New uploads already go to the staging bucket and I checked a few by hand, they show up fine in the app. What is left is the old photos: there are around 12,000 in `/uploads`, and I haven't written the backfill script yet. It should copy them in batches of 500 so the server isn't hammered.
>
> I decided to keep `/uploads` as a read-only fallback for 30 days after the switch. Old avatar links are in emails people already received, and those would break otherwise.
>
> I can't test any of this on production because the production bucket credentials are still with ops (Dana is on it, I asked on Monday). Until then it's staging only.
>
> One thing that will bite you: don't delete `/uploads`. The nightly resize job still reads originals from there, so if the folder goes the thumbnails stop getting generated. Also I got a nice color palette idea for the avatar placeholders, ignore that for now.

## Task B: cursor paging for the audit log

**Title:** Add cursor-based paging to the audit-log API

**Notes**

> I was in the middle of making the audit-log endpoint page properly. I looked at a few libraries for it and they all felt like overkill, so I wrote the small bit myself. `GET /audit-log?cursor=...` works and returns the next 100 rows, and the tests for paging forwards pass.
>
> The cursor is an opaque base64 string built from the timestamp and the row id, not a page number. I went that way because new events are written all the time, and with page numbers rows were skipped or shown twice while someone was scrolling.
>
> Going backwards ("previous") isn't done, and the web table still uses page numbers, so that has to be switched over to the cursor.
>
> The page size is 100 only as a placeholder. Product hasn't said whether it should be 100 or 500, I'm waiting on Lee for that and can't finish the limit validation until they answer.
>
> Watch out for the nightly CSV export job: it still calls the old endpoint with `page=`. Keep `page` working until that job is moved, or the export fails and nobody notices until morning. Also the log table could use a nicer empty state, not urgent.
