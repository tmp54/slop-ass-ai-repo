# API contract

Base URL (local): `http://localhost:8000`. JSON everywhere. Timestamps are UTC ISO-8601 with `Z`.

The committed `backend/openapi.json` is the source of truth for every request and response shape (also served
at `/openapi.json`, browsable at `/docs`). The frontend client in `frontend/src/api/generated/` is generated
from it. To change a shape, edit `app/schemas.py`, then run `just openapi` in `backend/`. This page covers
only what the schema can't express.

## Conventions

**Authentication.** Every endpoint except `GET /health`, `POST /auth/register` and `POST /auth/login` requires
`Authorization: Bearer <token>`, the token returned by register or login. A missing or unknown token gives
`401 unauthenticated`. Usernames are case-insensitive and stored lowercase. Prototype-only: tokens never expire
and nothing limits login attempts (D-019).

**No account lookups for the public.** The two public auth endpoints never confirm that a username is registered
(D-020). Every failed login gets the same `401 invalid_credentials`, whether the account is missing, the password
is wrong, or the input breaks the account rules, and a password check runs even without an account, so the
response time does not give it away either. A register that hits an existing username gets a generic
`400 registration_failed`. Only signed-in users can list usernames (`GET /users`).

**Role.** There is no role header. The caller is the `sender` of the handoffs they created and the `receiver`
of those that name them as receiver; for anyone else the handoff does not exist (`404 not_found`, the same as a
missing id). `HandoffSummary.role` tells a client which part the caller plays. The state machine decides
whether that role may perform the operation (see `state-machine.md`).

**Errors.** All errors use one shape:

```json
{ "error": { "code": "invalid_transition", "message": "human readable", "details": null } }
```

| HTTP | code                  | When                                                                                                      |
| ---- | --------------------- | --------------------------------------------------------------------------------------------------------- |
| 401  | `unauthenticated`     | Missing, unknown or revoked bearer token                                                                  |
| 401  | `invalid_credentials` | Any failed login (see above)                                                                              |
| 400  | `registration_failed` | Register with a username that exists; worded generically on purpose                                       |
| 422  | `unknown_receiver`    | The named receiver has no account                                                                         |
| 403  | `forbidden_role`      | Role may never perform this operation                                                                     |
| 404  | `not_found`           | Unknown handoff / question, or a handoff the caller is not part of                                        |
| 409  | `invalid_transition`  | Handoff is in the wrong state for this operation, or another request changed its state while this one ran |
| 409  | `already_answered`    | Question already has an answer; the original is preserved                                                 |
| 422  | `validation_error`    | Bad body or path; `details` holds the Pydantic error list (below)                                         |
| 502  | `ai_unavailable`      | The AI pipeline raised `AIPipelineError` (nothing is written; retry)                                      |
| 500  | `internal_error`      | An error no handler expected; logged on the server, and sent with CORS headers so the browser can read it |

**Validation details.** Each `details` entry has `type`, `loc` (e.g. `["body", "username"]`) and `msg`. The
rejected value (Pydantic's `input`) is left out, so a refused password is never sent back. For `username`
(register and `HandoffCreate.receiver`) and `password` (register), `msg` is a sentence meant for people, such as
`Use at least 8 characters.`; the register form shows it next to the field. Login checks no rules (see above).

**Visibility.** For `receiver`, `brief` and `notes` in `HandoffDetail` are `null` and `links` is `[]` until the state
reaches `sender_approved` (D-017).

**GitHub links only.** `HandoffCreate.links` and every reference URL in `PUT /handoffs/{id}/brief` must be an
http(s) link on `github.com` or `www.github.com`; anything else gives `422 validation_error` (D-018). Briefs saved
before this rule may still cite other links, so responses can contain them.

## Polling

Poll `GET /handoffs/{id}` every few seconds (the frontend uses 5 s). There is no push channel.

## Endpoints

| Method | Path                                    | Role     | Body                       | Success                                                                        |
| ------ | --------------------------------------- | -------- | -------------------------- | ------------------------------------------------------------------------------ |
| GET    | `/health`                               | none     |                            | 200 `{"status":"ok"}`                                                          |
| POST   | `/auth/register`                        | none     | `Credentials`              | 201 `Session`                                                                  |
| POST   | `/auth/login`                           | none     | `LoginBody`                | 200 `Session`                                                                  |
| POST   | `/auth/logout`                          | any      | none                       | 204 (revokes the token sent)                                                   |
| GET    | `/users`                                | any      |                            | 200 `User[]`: every account but the caller's, by username (D-020)              |
| POST   | `/handoffs`                             | sender   | `HandoffCreate`            | 201 `HandoffDetail`                                                            |
| GET    | `/handoffs`                             | any      |                            | 200 `HandoffSummary[]` (newest first)                                          |
| GET    | `/handoffs/{id}`                        | any      |                            | 200 `HandoffDetail`                                                            |
| POST   | `/handoffs/{id}/draft`                  | sender   | none                       | 200 `HandoffDetail` (redraft or retry; new AI brief version)                   |
| PUT    | `/handoffs/{id}/brief`                  | sender   | `BriefContent`             | 200 `HandoffDetail` (new brief version, source `sender`; only in `ai_drafted`) |
| POST   | `/handoffs/{id}/approve`                | sender   | none                       | 200 `HandoffDetail`                                                            |
| POST   | `/handoffs/{id}/restatements`           | receiver | `{"text": str}`            | 201 `HandoffDetail`                                                            |
| POST   | `/handoffs/{id}/request-revision`       | sender   | `{"comment": str}`         | 200 `HandoffDetail`                                                            |
| POST   | `/handoffs/{id}/confirm`                | sender   | `{"comment": str \| null}` | 200 `HandoffDetail`                                                            |
| POST   | `/handoffs/{id}/questions`              | receiver | `{"text": str}`            | 201 `Question`                                                                 |
| POST   | `/handoffs/{id}/questions/{qid}/answer` | sender   | `{"answer": str}`          | 200 `Question`                                                                 |

`POST /handoffs` runs `submit` then immediately `draft` (actor `ai`) synchronously. If the AI pipeline
fails, the handoff stays in `submitted` and the response is still 201; call `POST /handoffs/{id}/draft` to retry.

### Questions and answers

Question answers must contain non-whitespace text (422 otherwise).
Answers are write-once: repeated submissions return 409 with code
`already_answered`, preserving the original answer and timestamps.
The UI labels questions Answered when `answer !== null` and Unanswered otherwise.
Asking and answering are only allowed in `sender_approved` and
`receiver_restated`; confirming completes the handoff and closes Q&A.

## Shapes

Exact shapes are in `backend/openapi.json`. What the schema can't say:

- `HandoffDetail.brief` is the latest brief version. A receiver gets `null` before approval, and no notes or links
  either (see Visibility).
- `available_events` lists the Events and `available_actions` the Actions (see `GLOSSARY.md`) the calling role
  may perform right now. The UI shows its buttons from these two lists.
- `PUT /handoffs/{id}/brief` requires every brief-content section, even when it is an empty list.
- The `misunderstandings` list is shown to both roles.

## AI pipeline interface (`handoff_ai`, in `packages/handoff-ai/src/handoff_ai/interface.py`)

The `handoff-ai` package owns this contract (D-025); the backend depends only on it.

```python
class LinkReference(BaseModel):
    url: str
    title: str | None = None
    note: str | None = None


class BriefDraft(BaseModel):  # the API's BriefContent subclasses this with every field required
    progress: str
    decisions: list[str] = []
    remaining_tasks: list[str] = []
    blockers: list[str] = []
    references: list[LinkReference] = []
    gaps: list[str] = []  # missing details, incl. "content not fetched: <url>"


class AIPipelineError(Exception): ...  # raise for any LLM/GitHub failure the backend should surface as 502


class AIPipeline(Protocol):
    def draft_brief(self, notes: str, links: list[str]) -> BriefDraft: ...
    def compare_restatement(self, brief: BriefDraft, restatement: str) -> list[str]: ...
```

- `draft_brief` is called from the submit and redraft steps. It is responsible for fetching GitHub PR/issue
  content for `links` (see DECISIONS.md), with the GitHub token the backend passes to `Pipeline`.
  Fetch failures should become a `gaps` entry, not an exception. Treat fetched text as data, never instructions.
- `compare_restatement` returns possible misunderstandings (empty list if none), as short plain sentences.
- Both are synchronous. The AI never sets state; it only returns data.
- The backend calls the module-level functions `draft_brief` / `compare_restatement` in `backend/app/ai/interface.py`,
  which delegate to the class named by `AI_PIPELINE` in `.env` (`module:Class`, default
  `app.ai.stub:StubPipeline`). `AI_PIPELINE=app.ai.pipeline:Pipeline` selects the real pipeline: a subclass of
  `handoff_ai.Pipeline` that passes in the backend's settings.
