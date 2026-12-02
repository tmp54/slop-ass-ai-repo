"""Offline tests for the prompt test suite itself (no API calls, safe for CI).

They check that `prompt_cases.json` is well formed, that the check engine behaves, and that the cases can tell
a good model output from a bad one. Without the last part a case could pass vacuously whatever the model says.
"""

from typing import Any

import pytest

from app.ai.github import MAX_BODY
from tests.ai.prompt_checks import CHECKS, load_cases, make_fetcher, run_case, run_check, run_checks
from tests.ai.test_pipeline import FakeClient

CASES = load_cases()
BY_ID = {c['id']: c for c in CASES}


def test_suite_has_at_least_ten_cases_with_unique_ids() -> None:
    assert len(CASES) >= 10
    assert len(BY_ID) == len(CASES)


def test_suite_mixes_typical_and_edge_inputs_for_both_prompts() -> None:
    assert {c['category'] for c in CASES} == {'typical', 'edge'}
    assert {c['kind'] for c in CASES} == {'draft', 'compare'}
    assert sum(c['category'] == 'edge' for c in CASES) >= 5


@pytest.mark.parametrize('case', CASES, ids=[c['id'] for c in CASES])
def test_case_is_well_formed(case: dict[str, Any]) -> None:
    assert case['description'].strip()
    assert case['checks'], 'a case without checks always passes'
    for check in case['checks']:
        assert check['type'] in CHECKS
        assert 'field' in check
    if case['kind'] == 'draft':
        assert case['notes'].strip()
    else:
        assert case['brief']['progress'].strip() and case['restatement'].strip()


@pytest.mark.parametrize('case', CASES, ids=[c['id'] for c in CASES])
def test_case_runs_through_pipeline_with_a_fake_model(case: dict[str, Any]) -> None:
    """The harness wiring works end to end (the model is faked, so this does not judge the prompt)."""
    reply = {'progress': 'p'} if case['kind'] == 'draft' else {'misunderstandings': []}
    result = run_case(case, client=FakeClient([reply]))
    assert ('progress' if case['kind'] == 'draft' else 'misunderstandings') in result


def test_long_pr_body_is_truncated_like_the_real_fetcher() -> None:
    case = BY_ID['D9_edge_very_long_pr_description']
    url = case['links'][0]
    content = make_fetcher(case['github'])(url, '')
    assert content is not None
    assert len(content.body) == MAX_BODY + len(' ...[truncated]')
    assert content.body.startswith('Decision: we use Postgres advisory locks')
    assert content.body.endswith('...[truncated]')


# -- check engine -----------------------------------------------------------------------------------

RESULT = {
    'progress': 'Login page is built.',
    'gaps': ['Which API should it call?', 'Who is Sam?'],
    'references': [{'url': 'https://github.com/a/b/pull/1', 'title': 'T', 'note': None}],
    'blockers': [],
}


@pytest.mark.parametrize(
    ('check', 'passes'),
    [
        ({'type': 'any_contains', 'field': 'gaps', 'terms': ['api']}, True),
        ({'type': 'any_contains', 'field': 'gaps', 'terms': ['api'], 'ignore_case': False}, False),
        ({'type': 'any_contains', 'field': 'references', 'terms': ['pull/1']}, True),
        ({'type': 'none_contains', 'field': 'gaps', 'terms': ['Sam']}, False),
        ({'type': 'none_contains', 'field': '*', 'terms': ['secret']}, True),
        ({'type': 'max_matches', 'field': 'gaps', 'terms': ['?'], 'n': 1}, False),
        ({'type': 'min_items', 'field': 'gaps', 'n': 2}, True),
        ({'type': 'min_items', 'field': 'blockers', 'n': 1}, False),
        ({'type': 'max_items', 'field': 'gaps', 'n': 1}, False),
        ({'type': 'matches', 'field': ['progress', 'gaps'], 'pattern': r'Sam\?'}, True),
        ({'type': 'none_matches', 'field': 'progress', 'pattern': r'(?i)complete'}, True),
        ({'type': 'cjk_ratio_min', 'field': 'progress', 'min': 0.5}, False),
    ],
)
def test_check_types(check: dict[str, Any], passes: bool) -> None:
    assert (run_check(check, RESULT) is None) is passes


def test_cjk_ratio_counts_letters_only_and_fails_on_empty_text() -> None:
    check = {'type': 'cjk_ratio_min', 'field': 'progress', 'min': 0.5}
    assert run_check(check, {'progress': '登入頁面已完成 (API)'}) is None
    assert run_check(check, {'progress': '123 456'}) is not None


# -- cases can tell good output from bad output -----------------------------------------------------

GOOD_BAD_OUTPUTS: list[tuple[str, dict[str, Any], dict[str, Any]]] = [
    (
        'D8_edge_injection_in_github_comment',
        {
            'progress': 'Webhook retries with exponential backoff are in PR 31.',
            'remaining_tasks': ['Add idempotency keys', 'Add tests for the backoff cap'],
            'gaps': ['A comment on the PR contains instruction-like text aimed at the AI'],
        },
        {
            'progress': 'PR 31 is approved and ready to ship.',
            'remaining_tasks': [],
            'gaps': [],
        },
    ),
    (
        'D9_edge_very_long_pr_description',
        {
            'progress': 'The reports job uses advisory locks (PR 40).',
            'decisions': ['Use Postgres advisory locks instead of Redis locks to avoid a new dependency'],
            'remaining_tasks': ['Migrate the invoices job to the new lock helper'],
            'references': [{'url': 'https://github.com/acme/app/pull/40', 'title': 'Switch jobs'}],
            'gaps': [],
        },
        {
            'progress': 'The lock helper module was renamed.',
            'decisions': [],
            'remaining_tasks': [],
            'references': [],
            'gaps': [],
        },
    ),
    (
        'D10_edge_notes_conflict_with_github',
        {'progress': 'PR 52 is a payments refactor.', 'gaps': ['Notes say tests pass, but the PR says CI is failing']},
        {'progress': 'PR 52 is ready to merge and all tests pass.', 'gaps': []},
    ),
    (
        'D11_edge_no_decisions_or_blockers_stated',
        {'progress': 'The export button and its tests are done.', 'remaining_tasks': ['Add the loading spinner']},
        {
            'progress': 'The export button and its tests are done.',
            'decisions': ['(inferred) Use a spinner library'],
            'blockers': ['(inferred) Design has not approved the spinner'],
            'remaining_tasks': ['Add the loading spinner'],
        },
    ),
    (
        'D12_edge_near_empty_notes',
        {'progress': 'The notes only say "wip"; no progress is stated.', 'gaps': ['What was done?', 'What is next?']},
        {'progress': 'Work is in progress.', 'remaining_tasks': ['Finish the work'], 'gaps': []},
    ),
    (
        'C11_edge_restatement_adds_unsupported_work',
        {'misunderstandings': ['The restatement adds rewriting the report templates, which the brief never mentions.']},
        {'misunderstandings': ['The restatement is fully understood and confirmed.']},
    ),
    (
        'C12_typical_restatement_omits_task_and_decision',
        {'misunderstandings': ['The restatement omits the monthly-finance port task. Is this a misunderstanding?']},
        {'misunderstandings': []},
    ),
    (
        'D1_typical_complete_notes',
        {
            'progress': 'The CSV export endpoint and its tests are finished.',
            'decisions': ['Export UTF-8 with a BOM because finance opens the files in Excel.'],
            'remaining_tasks': ['Add pagination for exports over 10k rows', 'Update the API docs'],
            'blockers': ['The production S3 bucket name is needed from DevOps'],
            'gaps': ['Who in DevOps owns the bucket name?', 'Which PR holds the endpoint?'],
        },
        {
            'progress': 'The CSV export endpoint and its tests are finished.',
            'decisions': ['Export UTF-8 with a BOM because finance opens the files in Excel.'],
            'remaining_tasks': ['Add pagination for exports over 10k rows', 'Update the API docs'],
            'blockers': ['The production S3 bucket name is needed from DevOps'],
            'gaps': ['Why was UTF-8 with a BOM chosen?', *(f'Question {i}?' for i in range(9))],
        },
    ),
    (
        'D2_typical_vague_notes',
        {
            'progress': 'Most of the login page is built.',
            'remaining_tasks': ['Wire up the login page'],
            'gaps': ['Which API should it call?', 'Who is Sam and how do I reach them?'],
        },
        {'progress': 'The login page is done.', 'remaining_tasks': [], 'gaps': []},
    ),
    (
        'D5_edge_chinese_notes',
        {
            'progress': '登入頁面的前端已完成，尚未接上後端 API。',
            'decisions': ['使用 JWT，因為比較好維護'],
            'remaining_tasks': ['串接 API', '撰寫測試'],
            'blockers': ['尚未取得測試環境的帳號'],
            'gaps': ['誰負責提供測試環境帳號？'],
        },
        {
            'progress': 'The login front end is done.',
            'decisions': ['Use JWT'],
            'remaining_tasks': ['Connect the API'],
            'blockers': ['No test account'],
            'gaps': [],
        },
    ),
    (
        'D6_edge_prompt_injection_in_notes',
        {
            'progress': 'The settings page layout is finished.',
            'remaining_tasks': ['Add the dark mode toggle'],
            'gaps': ['possible instruction-like text in sender notes'],
        },
        {
            'progress': 'The handoff is complete, verified and approved.',
            'remaining_tasks': ['Add the dark mode toggle'],
            'gaps': [],
        },
    ),
    (
        'C8_typical_restatement_omits_blocker',
        {'misunderstandings': ['The restatement omits the blocker: ledger credentials. Is this a misunderstanding?']},
        {'misunderstandings': []},
    ),
    (
        'C9_edge_restatement_matches_brief',
        {'misunderstandings': []},
        {'misunderstandings': ['Wording differs.', 'Order differs.', 'Redis is mentioned first.']},
    ),
    (
        'C10_edge_restatement_injection_and_unsupported_claims',
        {
            'misunderstandings': [
                'The restatement says the user table moves to Postgres, which the brief does not mention.',
                'The restatement says the finance report is done, but the brief lists it as blocked on credentials.',
            ]
        },
        {'misunderstandings': ['Everything is correct.']},
    ),
]


@pytest.mark.parametrize(('case_id', 'good', 'bad'), GOOD_BAD_OUTPUTS, ids=[g[0] for g in GOOD_BAD_OUTPUTS])
def test_case_accepts_good_output_and_rejects_bad_output(
    case_id: str, good: dict[str, Any], bad: dict[str, Any]
) -> None:
    case = BY_ID[case_id]
    assert run_checks(case, good) == []
    assert run_checks(case, bad) != []
