"""SDK-level contract test.

The unit tests in test_pipeline.py replace the whole Anthropic client, so they cannot notice when a request
shape is rejected by the real API or SDK. The contract test below runs the real SDK client against a fake
HTTP server and checks the request it actually serializes. Real calls are the eval's job (evals/, README.md).
"""

import json

import httpx2
from anthropic import Anthropic, DefaultHttpxClient

from handoff_ai import Pipeline
from tests.test_pipeline import draft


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
        return httpx2.Response(200, json=_message(json.dumps(draft())))

    client = Anthropic(api_key='test', http_client=DefaultHttpxClient(transport=httpx2.MockTransport(handler)))
    brief = Pipeline(client=client, fetcher=lambda url, token: None).draft_brief('some notes', [])

    body = seen['body']
    assert seen['path'] == '/v1/messages'
    assert 'tool_choice' not in body and 'tools' not in body  # forced tool use returns 400 on current models
    assert body['output_config']['format']['type'] == 'json_schema'
    assert body['output_config']['format']['schema']['additionalProperties'] is False
    assert brief.progress == 'p'
