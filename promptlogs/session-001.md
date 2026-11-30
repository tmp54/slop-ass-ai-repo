# session-001: AI pipeline failed with a real API key

- **Date:** 2026-11-29
- **Tool and model:** Claude Code, `claude-sonnet-5-5`
- **Related change:** branch `fix/structured-outputs` (commits `6ccdecb`, `31edc2f`)
- **Led to:** D-005
- **Background:** `backend/app/ai/pipeline.py` was first written by the `ai-pipeline` subagent, which reported it could not load the claude-api skill and wrote the Anthropic SDK calls from memory. All its tests mocked the LLM, so the call shape was never checked against the real API.

## Prompt 1: diagnose

**Author's prompt (summary):** "I get the api key and set it in .env. However, the AI didn't work. Can you help me go through the process again and diagnose what is wrong? You can use notes.example as the note user input."

**What Claude did and what we used**

- Checked `backend/.env` (key redacted when shown): pipeline enabled, key well-formed, model `claude-sonnet-5-5`.
- Ran `Pipeline().draft_brief` directly on `notes.example`. The API returned `400 invalid_request_error: tool_choice: type "tool" and "any" are not supported for this model.`
- Loaded the claude-api skill, which confirmed that forced `tool_choice` is rejected on `claude-sonnet-5-5`. Proposed three fixes; the author chose structured outputs (`output_config.format`).

## Prompt 2: fix

**Author's prompt (summary):** "Yes please" (apply the structured-outputs fix, re-run against the real API, update tests).

**What Claude generated, and what was used**

- `backend/app/ai/pipeline.py`: `_call_structured` now sends `output_config` with a JSON schema from `anthropic.transform_schema(model_cls)` and validates the text reply with `model_validate_json`. The forced tool call and its `tool_name`/`tool_description` parameters were removed.
- `backend/app/ai/prompts/draft_brief_v1.md`, `compare_restatement_v1.md`: "call the tool" wording replaced with "respond with a single JSON object". Prompt version names were left unchanged.
- `backend/tests/ai/test_pipeline.py`: the fake client returns a JSON text block and asserts that `tool_choice` and `tools` are not sent.

## Prompt 3: run against the real API

**Author's prompt (summary):** "Run it against the real API with notes.example."

- `draft_brief` and `compare_restatement` both returned valid structured output. The brief matched the notes (progress, 3 decisions, 2 remaining tasks, blockers) and listed 9 gaps. The restatement check was run on a short, deliberately incomplete restatement written by Claude, and returned 8 questions.

## Follow-up found during the run

- The full test suite took 257 s because `.env` enabled the real pipeline, so API tests were calling the live LLM. Claude added an autouse fixture in `backend/tests/conftest.py` that forces the stub pipeline. Suite time went to 2.7 s, 77 tests passing.

## Human verification

- Author reported trying the whole pipeline through the app after the fix and that it worked.
- Not verified: behavior with PR/issue links through the real GitHub fetcher, and the 502 path against the real backend.
