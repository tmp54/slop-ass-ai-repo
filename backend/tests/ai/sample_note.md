Progress:
We are moving the nightly report job from cron to a queue worker. The worker reads jobs and writes the CSV output. It already runs on staging for the "daily-sales" report and the output matches the old job.

Decisions:
We use the existing Redis instance instead of adding a new broker, because ops does not want another service to run. Retries are capped at 3 so a bad report cannot loop forever.

What is left:
Port the "weekly-inventory" and "monthly-finance" reports. Remove the old cron entries after both run on the worker for a week.

Blockers:
The finance report needs read access to the ledger database, and we do not have credentials yet. We have not decided how failed jobs should alert someone.
