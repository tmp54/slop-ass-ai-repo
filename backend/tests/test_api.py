from typing import Any, Never

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from app import auth
from app.ai import interface
from app.config import get_settings
from app.db import get_db
from app.main import app
from app.models import Handoff
from handoff_ai import AIPipelineError, BriefDraft
from tests.conftest import RECEIVER, SENDER, advance, create, register


def get(client: TestClient, hid: int, role: dict[str, str] = SENDER) -> dict[str, Any]:
    return client.get(f'/handoffs/{hid}', headers=role).json()


def brief(**fields: object) -> dict[str, object]:
    """A complete BriefContent body; the API requires every section."""
    empty = {'progress': 'p', 'decisions': [], 'remaining_tasks': [], 'blockers': [], 'references': [], 'gaps': []}
    return empty | fields


def test_submit_creates_ai_drafted_handoff_with_audit_trail(client: TestClient) -> None:
    response = create(client)
    assert response.status_code == 201
    body = response.json()
    assert body['state'] == 'ai_drafted'
    assert body['brief']['version'] == 1 and body['brief']['source'] == 'ai'
    assert body['links'] == ['https://github.com/o/r/pull/1']
    assert [(t['event'], t['actor'], t['to_state']) for t in body['transitions']] == [
        ('submit', 'sender', 'submitted'),
        ('draft', 'ai', 'ai_drafted'),
    ]
    assert all(t['created_at'].endswith('Z') for t in body['transitions'])


def test_submit_drops_repeated_links(client: TestClient) -> None:
    url = 'https://github.com/o/r/pull/1'
    body = create(client, links=[url, 'https://github.com/o/r/issues/2', url]).json()
    assert body['links'] == [url, 'https://github.com/o/r/issues/2']
    assert body['brief']['content']['gaps'].count(f'content not fetched: {url}') == 1


# RuntimeError stands for any unexpected failure, e.g. a typo in AI_PIPELINE
@pytest.mark.parametrize('error', [AIPipelineError('down'), RuntimeError('bug')])
def test_ai_failure_on_submit_leaves_submitted_and_retry_works(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    def boom(notes: str, links: list[str]) -> Never:
        raise error

    monkeypatch.setattr(interface, 'draft_brief', boom)
    body = create(client).json()
    assert body['state'] == 'submitted' and body['brief'] is None
    monkeypatch.undo()
    retry = client.post(f'/handoffs/{body["id"]}/draft', headers=SENDER)
    assert retry.json()['state'] == 'ai_drafted'
    assert retry.json()['transitions'][-1]['actor'] == 'sender'


def test_unexpected_error_returns_json_with_the_cors_header(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    hid = create(client).json()['id']
    monkeypatch.setattr(interface, 'draft_brief', lambda notes, links: (_ for _ in ()).throw(RuntimeError('bug')))
    origin = get_settings().cors_origin_list[0]

    r = client.post(f'/handoffs/{hid}/draft', headers={**SENDER, 'Origin': origin})

    assert r.status_code == 500 and r.json()['error']['code'] == 'internal_error'
    assert r.headers['access-control-allow-origin'] == origin


def test_a_request_that_loses_a_race_changes_nothing(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    hid = create(client).json()['id']
    advance(client, hid, 'sender_approved')

    def other_tab_restates_first(brief: BriefDraft, text: str) -> list[str]:
        # While this request waits on the AI, another request moves the handoff on
        session = next(app.dependency_overrides[get_db]())
        session.execute(update(Handoff).where(Handoff.id == hid).values(state='receiver_restated'))
        session.commit()
        session.close()
        return []

    monkeypatch.setattr(interface, 'compare_restatement', other_tab_restates_first)
    r = client.post(f'/handoffs/{hid}/restatements', json={'text': 'I do X'}, headers=RECEIVER)

    assert r.status_code == 409 and r.json()['error']['code'] == 'invalid_transition'
    body = get(client, hid)
    assert body['restatements'] == []
    assert [t['event'] for t in body['transitions']] == ['submit', 'draft', 'approve']


def test_full_happy_path(client: TestClient) -> None:
    hid = create(client).json()['id']
    assert client.post(f'/handoffs/{hid}/approve', headers=SENDER).json()['state'] == 'sender_approved'
    restated = client.post(f'/handoffs/{hid}/restatements', json={'text': 'Next: finish X'}, headers=RECEIVER)
    assert restated.status_code == 201
    assert restated.json()['restatements'][0]['misunderstandings']
    done = client.post(f'/handoffs/{hid}/confirm', json={'comment': 'good'}, headers=SENDER).json()
    assert done['state'] == 'completed'
    assert [t['to_state'] for t in done['transitions']] == [
        'submitted',
        'ai_drafted',
        'sender_approved',
        'receiver_restated',
        'completed',
    ]
    assert done['confirmations'][0]['accepted'] is True


def test_confirm_without_body(client: TestClient) -> None:
    hid = create(client).json()['id']
    advance(client, hid, 'receiver_restated')
    assert client.post(f'/handoffs/{hid}/confirm', headers=SENDER).status_code == 200


def test_request_revision_loops_back_and_allows_new_restatement(client: TestClient) -> None:
    hid = create(client).json()['id']
    advance(client, hid, 'receiver_restated')
    r = client.post(f'/handoffs/{hid}/request-revision', json={'comment': 'wrong'}, headers=SENDER)
    assert r.json()['state'] == 'sender_approved'
    assert r.json()['confirmations'][0] == {**r.json()['confirmations'][0], 'accepted': False, 'comment': 'wrong'}
    again = client.post(f'/handoffs/{hid}/restatements', json={'text': 'v2'}, headers=RECEIVER)
    assert again.json()['state'] == 'receiver_restated'
    assert len(again.json()['restatements']) == 2


@pytest.mark.parametrize('body', [{}, {'comment': '   '}])
def test_request_revision_requires_comment(client: TestClient, body: dict[str, str]) -> None:
    hid = create(client).json()['id']
    advance(client, hid, 'receiver_restated')
    r = client.post(f'/handoffs/{hid}/request-revision', json=body, headers=SENDER)
    assert r.status_code == 422 and r.json()['error']['code'] == 'validation_error'


# (path, role, body, states in which it is invalid)
INVALID_STATE_CALLS = [
    ('approve', SENDER, None, ['sender_approved', 'receiver_restated', 'completed']),
    ('restatements', RECEIVER, {'text': 'x'}, ['ai_drafted', 'receiver_restated', 'completed']),
    ('request-revision', SENDER, {'comment': 'c'}, ['ai_drafted', 'sender_approved', 'completed']),
    ('confirm', SENDER, None, ['ai_drafted', 'sender_approved', 'completed']),
    ('draft', SENDER, None, ['sender_approved', 'receiver_restated', 'completed']),
]


@pytest.mark.parametrize('path,role,body,states', INVALID_STATE_CALLS)
def test_invalid_state_gives_409_and_changes_nothing(
    client: TestClient, path: str, role: dict[str, str], body: dict[str, str] | None, states: list[str]
) -> None:
    for state in states:
        hid = create(client).json()['id']
        if state != 'ai_drafted':
            advance(client, hid, state)
        before = get(client, hid)
        r = client.post(f'/handoffs/{hid}/{path}', json=body, headers=role)
        assert r.status_code == 409, (path, state, r.text)
        assert r.json()['error']['code'] == 'invalid_transition'
        assert get(client, hid) == before


@pytest.mark.parametrize(
    'path,wrong_role,body,state',
    [
        ('approve', RECEIVER, None, 'ai_drafted'),
        ('restatements', SENDER, {'text': 'x'}, 'sender_approved'),
        ('request-revision', RECEIVER, {'comment': 'c'}, 'receiver_restated'),
        ('confirm', RECEIVER, None, 'receiver_restated'),
        ('draft', RECEIVER, None, 'ai_drafted'),
    ],
)
def test_wrong_role_gives_403(
    client: TestClient, path: str, wrong_role: dict[str, str], body: dict[str, str] | None, state: str
) -> None:
    hid = create(client).json()['id']
    if state != 'ai_drafted':
        advance(client, hid, state)
    r = client.post(f'/handoffs/{hid}/{path}', json=body, headers=wrong_role)
    assert r.status_code == 403 and r.json()['error']['code'] == 'forbidden_role'


def test_requests_without_a_valid_token_get_401(client: TestClient) -> None:
    hid = create(client).json()['id']
    for headers in ({}, {'Authorization': 'Bearer nope'}, {'Authorization': 'Basic abc'}):
        for path in ('/handoffs', f'/handoffs/{hid}'):
            r = client.get(path, headers=headers)
            assert r.status_code == 401 and r.json()['error']['code'] == 'unauthenticated'


def test_register_login_logout(client: TestClient) -> None:
    creds = {'username': 'Carol', 'password': 'hunter2hunter2'}
    assert client.post('/auth/register', json=creds).json()['username'] == 'carol'
    again = client.post('/auth/register', json={**creds, 'username': 'CAROL'})
    assert again.status_code == 400 and again.json()['error']['code'] == 'registration_failed'
    assert 'taken' not in again.json()['error']['message']
    assert client.post('/auth/login', json={**creds, 'password': 'wrong-password'}).status_code == 401
    token = client.post('/auth/login', json=creds).json()['token']
    headers = {'Authorization': f'Bearer {token}'}
    assert client.get('/handoffs', headers=headers).status_code == 200
    assert client.post('/auth/logout', headers=headers).status_code == 204
    assert client.get('/handoffs', headers=headers).status_code == 401


def test_sign_in_failures_all_look_the_same(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    checked: list[str] = []
    real_verify = auth.verify_password

    def spy(password: str, stored: str) -> bool:
        checked.append(password)
        return real_verify(password, stored)

    monkeypatch.setattr(auth, 'verify_password', spy)
    attempts = [
        {'username': 'bob', 'password': 'wrong password'},  # registered, wrong password
        {'username': 'nobody', 'password': 'correct horse'},  # not registered
        {'username': 'a b', 'password': 'x'},  # breaks the account rules
    ]
    for creds in attempts:
        r = client.post('/auth/login', json=creds)
        assert (r.status_code, r.json()['error']) == (
            401,
            {'code': 'invalid_credentials', 'message': 'Wrong username or password', 'details': None},
        )
    # A password check runs even without an account, so timing cannot tell registered usernames apart.
    assert checked == ['wrong password', 'correct horse', 'x']


def test_register_validation_explains_the_rule_per_field(client: TestClient) -> None:
    username_rule = 'Use 3–32 letters, digits, “_” or “-”.'
    cases = [
        ({'username': 'ab', 'password': 'long enough'}, 'username', username_rule),
        ({'username': 'a b c', 'password': 'long enough'}, 'username', username_rule),
        ({'username': 'a' * 33, 'password': 'long enough'}, 'username', username_rule),
        ({'username': 'abc', 'password': 'short'}, 'password', 'Use at least 8 characters.'),
        ({'username': 'abc', 'password': 'x' * 129}, 'password', 'Use at most 128 characters.'),
    ]
    for creds, field, message in cases:
        r = client.post('/auth/register', json=creds)
        assert r.status_code == 422 and r.json()['error']['code'] == 'validation_error'
        [detail] = r.json()['error']['details']
        assert (detail['loc'], detail['msg']) == (['body', field], message)
        assert 'input' not in detail  # the rejected value, a password here, is not echoed back


def test_list_users_offers_everyone_but_the_caller(client: TestClient) -> None:
    register(client, 'Carol')
    assert client.get('/users', headers=SENDER).json() == [{'username': 'bob'}, {'username': 'carol'}]
    assert client.get('/users', headers=RECEIVER).json() == [{'username': 'alice'}, {'username': 'carol'}]
    assert client.get('/users').status_code == 401


def test_non_participants_cannot_see_or_touch_a_handoff(client: TestClient) -> None:
    hid = create(client).json()['id']
    eve = register(client, 'eve')
    assert client.get('/handoffs', headers=eve).json() == []
    for method, path, body in [
        ('get', f'/handoffs/{hid}', None),
        ('post', f'/handoffs/{hid}/approve', None),
        ('post', f'/handoffs/{hid}/questions', {'text': 'hi'}),
    ]:
        r = getattr(client, method)(path, headers=eve, **({'json': body} if body else {}))
        assert r.status_code == 404
    assert get(client, hid)['state'] == 'ai_drafted'


def test_list_shows_each_participant_their_role(client: TestClient) -> None:
    create(client)
    assert [h['role'] for h in client.get('/handoffs', headers=SENDER).json()] == ['sender']
    assert [h['role'] for h in client.get('/handoffs', headers=RECEIVER).json()] == ['receiver']


def test_receiver_must_be_another_existing_user(client: TestClient) -> None:
    error = create(client, receiver='Nobody').json()['error']
    assert (error['code'], error['message']) == ('unknown_receiver', 'No account named @nobody')
    assert create(client, receiver='Alice').status_code == 422


def test_receiver_cannot_see_brief_notes_or_links_before_approval(client: TestClient) -> None:
    hid = create(client).json()['id']
    hidden = get(client, hid, RECEIVER)
    assert (hidden['brief'], hidden['notes'], hidden['links']) == (None, None, [])
    assert get(client, hid, SENDER)['brief'] is not None
    advance(client, hid, 'sender_approved')
    shown = get(client, hid, RECEIVER)
    assert shown['brief'] is not None
    assert (shown['notes'], shown['links']) == ('Half done', ['https://github.com/o/r/pull/1'])


def test_edit_brief_creates_new_version_only_while_drafted(client: TestClient) -> None:
    hid = create(client).json()['id']
    content = brief(progress='edited', decisions=['d'], remaining_tasks=['t'])
    r = client.put(f'/handoffs/{hid}/brief', json=content, headers=SENDER)
    assert r.status_code == 200
    assert r.json()['brief']['version'] == 2 and r.json()['brief']['source'] == 'sender'
    assert r.json()['state'] == 'ai_drafted'
    assert client.put(f'/handoffs/{hid}/brief', json=content, headers=RECEIVER).status_code == 403
    advance(client, hid, 'sender_approved')
    assert client.put(f'/handoffs/{hid}/brief', json=content, headers=SENDER).status_code == 409


@pytest.mark.parametrize(
    'url', ['https://example.com/doc', 'javascript://github.com/%0Aalert(1)', 'http://[github.com']
)
def test_edit_brief_rejects_references_outside_github(client: TestClient, url: str) -> None:
    hid = create(client).json()['id']
    ref = {'url': url, 'title': None, 'note': None}
    r = client.put(f'/handoffs/{hid}/brief', json=brief(references=[ref]), headers=SENDER)
    assert r.status_code == 422 and r.json()['error']['code'] == 'validation_error'
    assert get(client, hid)['brief']['version'] == 1
    github = brief(references=[ref | {'url': 'https://github.com/o/r/pull/9'}])
    assert client.put(f'/handoffs/{hid}/brief', json=github, headers=SENDER).status_code == 200


def test_restatement_records_brief_version_and_ai_failure_changes_nothing(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    hid = create(client).json()['id']
    client.put(f'/handoffs/{hid}/brief', json=brief(), headers=SENDER)
    client.post(f'/handoffs/{hid}/approve', headers=SENDER)
    reason = 'ANTHROPIC_API_KEY is not set'
    monkeypatch.setattr(interface, 'compare_restatement', lambda b, t: (_ for _ in ()).throw(AIPipelineError(reason)))
    r = client.post(f'/handoffs/{hid}/restatements', json={'text': 't'}, headers=RECEIVER)
    assert r.status_code == 502 and r.json()['error']['code'] == 'ai_unavailable'
    assert 'ANTHROPIC' not in r.text  # the reason goes to the log, not to the user
    assert get(client, hid)['state'] == 'sender_approved'
    monkeypatch.undo()
    ok = client.post(f'/handoffs/{hid}/restatements', json={'text': 't'}, headers=RECEIVER)
    assert ok.json()['restatements'][0]['brief_version'] == 2


def test_questions_are_counted_and_answerable(client: TestClient) -> None:
    hid = create(client).json()['id']
    assert client.post(f'/handoffs/{hid}/questions', json={'text': 'q'}, headers=RECEIVER).status_code == 409
    advance(client, hid, 'sender_approved')
    q1 = client.post(f'/handoffs/{hid}/questions', json={'text': 'q1'}, headers=RECEIVER)
    client.post(f'/handoffs/{hid}/questions', json={'text': 'q2'}, headers=RECEIVER)
    assert q1.status_code == 201 and q1.json()['answer'] is None
    assert client.post(f'/handoffs/{hid}/questions', json={'text': 'q'}, headers=SENDER).status_code == 403

    assert get(client, hid)['question_count'] == 2
    assert client.get('/handoffs', headers=SENDER).json()[0]['question_count'] == 2
    assert client.get('/handoffs', headers=SENDER).json()[0]['unanswered_count'] == 2

    qid = q1.json()['id']
    answered = client.post(f'/handoffs/{hid}/questions/{qid}/answer', json={'answer': 'a'}, headers=SENDER)
    assert answered.status_code == 200 and answered.json()['answered_at'].endswith('Z')
    assert (
        client.post(f'/handoffs/{hid}/questions/{qid}/answer', json={'answer': 'a'}, headers=RECEIVER).status_code
        == 403
    )
    assert client.post(f'/handoffs/{hid}/questions/999/answer', json={'answer': 'a'}, headers=SENDER).status_code == 404
    questions = get(client, hid)['questions']
    assert len(questions) == 2 and sum(q['answer'] is None for q in questions) == 1
    # The list says how many questions still wait for the sender, for both sides
    for role in (SENDER, RECEIVER):
        listed = client.get('/handoffs', headers=role).json()[0]
        assert listed['question_count'] == 2 and listed['unanswered_count'] == 1


def test_list_names_the_latest_state_change_and_who_made_it(client: TestClient) -> None:
    hid = create(client).json()['id']
    last = lambda: {k: client.get('/handoffs', headers=SENDER).json()[0][k] for k in ('last_event', 'last_actor')}  # noqa: E731
    assert last() == {'last_event': 'draft', 'last_actor': 'ai'}
    advance(client, hid, 'sender_approved')
    assert last() == {'last_event': 'approve', 'last_actor': 'sender'}
    assert client.post(f'/handoffs/{hid}/restatements', json={'text': 't'}, headers=RECEIVER).status_code == 201
    assert last() == {'last_event': 'restate', 'last_actor': 'receiver'}
    # Questions are not state changes, so they leave the latest change as it was
    assert client.post(f'/handoffs/{hid}/questions', json={'text': 'q'}, headers=RECEIVER).status_code == 201
    assert client.get('/handoffs', headers=RECEIVER).json()[0]['last_event'] == 'restate'


def test_questions_closed_after_confirmation(client: TestClient) -> None:
    hid = create(client).json()['id']
    advance(client, hid, 'completed')
    r = client.post(f'/handoffs/{hid}/questions', json={'text': 'q'}, headers=RECEIVER)
    assert r.status_code == 409


def test_available_events_and_actions_per_role(client: TestClient) -> None:
    hid = create(client).json()['id']
    sender = get(client, hid)
    assert sender['available_events'] == ['draft', 'approve'] and sender['available_actions'] == ['edit_brief']
    receiver = get(client, hid, RECEIVER)
    assert receiver['available_events'] == [] and receiver['available_actions'] == []


def test_list_handoffs_newest_first(client: TestClient) -> None:
    first = create(client, title='one').json()['id']
    second = create(client, title='two').json()['id']
    ids = [h['id'] for h in client.get('/handoffs', headers=RECEIVER).json()]
    assert ids == [second, first]


@pytest.mark.parametrize(
    'body',
    [
        {'title': '', 'notes': 'n'},
        {'title': 't', 'notes': '   '},
        {'title': 't', 'notes': 'n', 'links': ['not a url']},
        {'title': 't', 'notes': 'n', 'links': ['https://gitlab.com/o/r/-/merge_requests/1']},
        {'title': 't', 'notes': 'n', 'links': ['https://github.com.evil.io/o/r/pull/1']},
        {'title': 't', 'notes': 'n', 'links': ['https://github.com/o/r/pull/1'] * 21},
        {'notes': 'n'},
    ],
)
def test_submit_validation(client: TestClient, body: dict[str, object]) -> None:
    r = client.post('/handoffs', json=body, headers=SENDER)
    assert r.status_code == 422 and r.json()['error']['code'] == 'validation_error'


def test_not_found_uses_error_shape(client: TestClient) -> None:
    r = client.get('/handoffs/42', headers=SENDER)
    assert r.status_code == 404 and r.json()['error']['code'] == 'not_found'


def test_cors_allows_vite_dev_server(client: TestClient) -> None:
    r = client.options(
        '/handoffs',
        headers={
            'Origin': 'http://localhost:5173',
            'Access-Control-Request-Method': 'POST',
            'Access-Control-Request-Headers': 'authorization',
        },
    )
    assert r.headers['access-control-allow-origin'] == 'http://localhost:5173'


@pytest.mark.parametrize('answer', ['', '   ', '\t\n', '\u2003'])
def test_blank_answers_are_rejected_without_changes(client: TestClient, answer: str) -> None:
    hid = create(client).json()['id']
    advance(client, hid, 'sender_approved')
    question = client.post(f'/handoffs/{hid}/questions', json={'text': 'q'}, headers=RECEIVER).json()
    before = get(client, hid)
    response = client.post(
        f'/handoffs/{hid}/questions/{question["id"]}/answer',
        json={'answer': answer},
        headers=SENDER,
    )
    assert response.status_code == 422
    assert get(client, hid) == before


@pytest.mark.parametrize('replacement', ['original', 'replacement'])
def test_duplicate_answers_preserve_original_and_timestamps(client: TestClient, replacement: str) -> None:
    hid = create(client).json()['id']
    advance(client, hid, 'sender_approved')
    qid = client.post(f'/handoffs/{hid}/questions', json={'text': 'q'}, headers=RECEIVER).json()['id']
    url = f'/handoffs/{hid}/questions/{qid}/answer'
    assert client.post(url, json={'answer': 'original'}, headers=SENDER).status_code == 200
    before = get(client, hid)
    response = client.post(url, json={'answer': replacement}, headers=SENDER)
    assert response.status_code == 409
    assert response.json()['error']['code'] == 'already_answered'
    assert get(client, hid) == before


def test_completed_handoff_rejects_questions_and_answers(client: TestClient) -> None:
    hid = create(client).json()['id']
    advance(client, hid, 'sender_approved')
    qid = client.post(f'/handoffs/{hid}/questions', json={'text': 'q'}, headers=RECEIVER).json()['id']
    client.post(f'/handoffs/{hid}/restatements', json={'text': 'I do X'}, headers=RECEIVER)
    assert client.post(f'/handoffs/{hid}/confirm', headers=SENDER).status_code == 200
    before = get(client, hid)
    assert client.post(f'/handoffs/{hid}/questions', json={'text': 'late'}, headers=RECEIVER).status_code == 409
    assert (
        client.post(f'/handoffs/{hid}/questions/{qid}/answer', json={'answer': 'late'}, headers=SENDER).status_code
        == 409
    )
    assert get(client, hid) == before
    for role in (SENDER, RECEIVER):
        assert get(client, hid, role)['available_actions'] == []
