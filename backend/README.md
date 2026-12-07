# Handoff backend

```bash
cd backend
cp .env.example .env          # edit if needed
uv sync
uv run alembic upgrade head   # create the SQLite schema
uv run uvicorn app.main:app --reload --port 8000
uv run pytest                 # tests
```

Demo data: `uv run python -m app.seed` (or `just seed`) adds two demo accounts (`alice`, the sender, and `bob`, the receiver, both with the password `demo-password`) and three handoffs in different states through the normal services, using an offline canned AI, so it needs no keys. See `../docs/demo.md`; every environment variable is in `../docs/configuration.md`.

Docs: `docs/state-machine.md`, `docs/api-contract.md`. OpenAPI UI at http://localhost:8000/docs.
Schema diagram: tables `handoffs`, `brief_versions`, `transitions`, `restatements`, `questions`, `confirmations` (see `app/models.py`).

## Enabling the real AI pipeline

The default is a canned stub (`app.ai.stub:StubPipeline`). To use the Anthropic-backed pipeline, set in `.env`:

```
AI_PIPELINE=app.ai.pipeline:Pipeline
ANTHROPIC_API_KEY=<your key>
GITHUB_TOKEN=<read-only token, optional but avoids rate limits and allows private repos>
# optional: ANTHROPIC_MODEL, ANTHROPIC_TIMEOUT_SECONDS, ANTHROPIC_MAX_TOKENS
```

Then restart the server. Behaviour:

- `draft_brief` fetches GitHub PR/issue title, description, comments and changed file names (diffs truncated) with the token.
  The API accepts only github.com links (D-018). Failed fetches (private, deleted, rate-limited, or not a PR or issue) become a gap `content not fetched: <url>`.
  Only `https://github.com/<owner>/<repo>/pull/<N>` and `.../issues/<N>` links are fetched; repo roots and other paths become a gap.
  Fetched text is passed to the model as fenced, untrusted data.
- Model output is requested through structured outputs (`output_config.format`, schema from the Pydantic model; D-005) and validated with Pydantic; malformed output is retried once.
  Timeouts, API errors, a missing `ANTHROPIC_API_KEY`, or output still malformed after the retry raise `AIPipelineError` (HTTP 502).
  The SDK's own retries are off, so `ANTHROPIC_TIMEOUT_SECONDS` (default 60) is the longest one model call waits.
- Prompts live in `app/ai/prompts/` as versioned files (`draft_brief_v2.md`, `compare_restatement_v2.md`; older versions are kept, bump the suffix on any change).
  Items the model infers rather than reads are prefixed `(inferred)`.
- Tests mock the LLM and GitHub: `uv run pytest tests/ai`. Evaluation samples with expected brief fields are in `tests/ai/samples.json`.
- `tests/ai/test_contract.py` runs the real SDK against a fake HTTP server and checks the request it sends, which catches API-shape problems that mocked clients miss.

### Real-API smoke test (opt-in, spends a little quota)

Needs `ANTHROPIC_API_KEY` in `.env`. It drafts a brief from the sanitized sample `tests/ai/sample_note.md`, then runs a restatement check:

```bash
RUN_LIVE_AI=1 uv run pytest -m live tests/ai/test_contract.py
```

To reproduce by hand, submit the contents of `tests/ai/sample_note.md` as the notes of a new handoff with the real pipeline enabled. Normal `uv run pytest` skips this test, and the test fixtures always use the stub pipeline.
