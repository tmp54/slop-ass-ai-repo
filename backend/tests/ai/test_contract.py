"""SDK-level contract test and an opt-in live smoke test.

The unit tests in test_pipeline.py replace the whole Anthropic client, so they cannot notice when a request
shape is rejected by the real API or SDK. The contract test below runs the real SDK client against a fake
HTTP server and checks the request it actually serializes. The live test calls the real API (opt-in).
"""

import json
import os
from pathlib import Path

import httpx2
import pytest
from anthropic import Anthropic, DefaultHttpxClient

from app.ai.interface import BriefDraft
from app.ai.pipeline import Pipeline
from app.config import get_settings

SAMPLE_NOTE = (Path(__file__).parent / 'sample_note.md').read_text()


def _message(text: str) -> dict[str, object]:
    return {
        'id': 'msg_test',
        'type': 'message',
        'role': 'assistant',
        'model': 'test-model',
        'content': [{'type': 'text', 'text': text}],
        'stop_reason': 'end_turn',
        'stop_sequence': None,
        'usage': {'input_tokens': 1, 'output_tokens': 1},
    }


def test_request_sent_by_real_sdk_uses_structured_outputs_not_forced_tools() -> None:
    seen = {}

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen['path'] = request.url.path
        seen['body'] = json.loads(request.content)
        return httpx2.Response(200, json=_message(json.dumps({'progress': 'p'})))

    client = Anthropic(api_key='test', http_client=DefaultHttpxClient(transport=httpx2.MockTransport(handler)))
    brief = Pipeline(client=client, fetcher=lambda url, token: None).draft_brief('some notes', [])

    body = seen['body']
    assert seen['path'] == '/v1/messages'
    assert 'tool_choice' not in body and 'tools' not in body  # forced tool use returns 400 on current models
    assert body['output_config']['format']['type'] == 'json_schema'
    assert body['output_config']['format']['schema']['additionalProperties'] is False
    assert brief.progress == 'p'


@pytest.mark.live
@pytest.mark.skipif(os.environ.get('RUN_LIVE_AI') != '1', reason='set RUN_LIVE_AI=1 to call the real API')
def test_live_api_smoke() -> None:
    if not get_settings().anthropic_api_key:
        pytest.skip('ANTHROPIC_API_KEY is not set')
    pipeline = Pipeline()
    brief = pipeline.draft_brief(SAMPLE_NOTE, [])
    assert isinstance(brief, BriefDraft) and brief.progress.strip()
    assert isinstance(pipeline.compare_restatement(brief, 'We moved the reports to a queue worker.'), list)
