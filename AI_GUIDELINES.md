# AI Guidelines

This file covers AI used to build the project. Rules for the product's own AI pipeline (versioned prompts, untrusted input, `(inferred)` labels) are in `AGENTS.md`.

## AI Tools and Boundaries

We use AI coding assistants, currently Claude Code and Codex, to write code, tests and documentation and to discuss design options. A human reviews and edits everything AI produces before it is merged.

- Shared AI instructions are committed: `AGENTS.md` (Claude Code reads it through `CLAUDE.md`, which imports it) and `skills-lock.json`, which pins the shared skills. Changes to them are reviewed like code, because they change what the AI does for everyone.
- The shared skills themselves are not committed. Each developer restores them from `skills-lock.json` with `pnpm exec skills experimental_install --agent claude-code codex` (again after the lock file changes). That puts them in `.agents/skills/`, where Codex reads them, and symlinks them into `.claude/skills/` for Claude Code; both folders are gitignored. Add or update a skill with the `skills` CLI (`pnpm exec skills add <source>`, `pnpm exec skills update`) and commit only the lock file. Read a third-party skill before adding or updating it: it becomes instructions the AI follows.
- Personal skills, plugins and settings stay out of the repo. Their output follows the same rules as any other AI output.
- AI may read `.env` while debugging, but secrets are redacted wherever its output shows them and never go into a prompt log, PR or commit.
- AI commits only when a human asks, and never pushes or merges on its own.
- Technical rules for AI-written code (generated files, prompt versions, migrations) are in `AGENTS.md`.

## What to Record

Record a decision in `DECISIONS.md` when it is significant, whether or not AI was involved. A decision is significant when it:

- adds or replaces a dependency or tool
- changes the API contract (`backend/app/schemas.py`, `backend/openapi.json`)
- changes the database schema or adds a migration
- changes the state machine rules
- bumps a prompt version
- changes CI, lint or git hooks
- changes the prototype scope
- would be hard to reverse

Trivial uses, such as syntax explanations or minor debugging help, do not need to be recorded.

## Where AI Usage Is Recorded

Each fact is written once, in the record that owns it. The other records link to it instead of repeating it.

| Record                      | Answers                                                                                       | Written when                                                                            | Changed later?                                                                   |
| --------------------------- | --------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| `DECISIONS.md`              | What we decided, the options and their trade-offs, why, who decided, how much AI was involved | A significant decision is made                                                          | Only to add **Superseded by** when a later entry replaces it                     |
| `promptlogs/session-NNN.md` | What we asked the AI, what it produced, what we kept, what was and was not verified           | After AI work that led to a decision, produced non-trivial code, or taught us something | Append only. Later work adds a dated section; earlier sections are not rewritten |
| PR description              | Whether the change contains AI-written code, and what the author changed afterwards           | Every PR                                                                                | No                                                                               |

- A decision entry links its log under **Evidence** instead of retelling the session.
- A log names the decisions it led to (**Led to:** D-005) instead of restating the options or the reasoning.
- A PR links its log under "Instruction given" instead of summarising the prompts. Without a log, the PR's AI section is the whole record.

Decision entries use the template at the top of `DECISIONS.md`, which also defines the AI involvement levels.

Prompt logs (see `session-001.md` and `session-002.md`) start with the date, tool and model, related branch, commits or PR, and **Led to**. Each prompt or follow-up then records a summary of the instruction, what the AI produced and what was kept, and how it was verified. End with what was not verified. Summarise prompts rather than pasting them.

## Verification and Accountability

- The PR author owns AI-written code and must be able to explain every line of it without the AI.
- AI-written code that calls an external API (Anthropic, GitHub) is tried with one real call before merge, or the PR says it was not. Mocked tests missed the `tool_choice` bug in D-005.
- The PR description is the required disclosure. The `Co-Authored-By` trailer that AI tools add to commits is optional.

## Resolving Disagreements

AI output is treated as a suggestion rather than authoritative evidence.

When team members disagree about AI-generated output, we evaluate it using tests, documentation, specifications, experiments, or other reliable sources. Code must pass relevant tests and review before being merged.

If disagreement remains after review, the code steward makes the final decision. The current steward is named in the latest steward entry in `DECISIONS.md`.

When the team goes against an AI recommendation on a significant decision, the entry's **AI involvement** says so and why.
