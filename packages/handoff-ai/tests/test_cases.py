"""Offline tests of the eval's case file (evals/cases.yaml) and provider: no API calls.

promptfoo only reports a bad case when it runs one, which for the live eval costs money. These tests catch a
malformed case first. The proof that each case rejects a bad output is the echo check (evals/echo.py).
"""

from pathlib import Path
from typing import Any

import pytest
import yaml

import asserts
import fields
import provider
from handoff_ai.github import MAX_BODY
from tests.test_pipeline import FakeClient

CASES: list[dict[str, Any]] = yaml.safe_load(
    (Path(__file__).parents[1] / 'evals' / 'cases.yaml').read_text(encoding='utf-8')
)
BY_ID = {c['description']: c for c in CASES}
IDS = list(BY_ID)
BUILT_IN = {'icontains-any', 'contains-any', 'not-icontains-any', 'regex', 'not-regex'}


def test_suite_has_at_least_ten_cases_with_unique_ids() -> None:
    assert len(CASES) >= 10
    assert len(BY_ID) == len(CASES)


def test_suite_mixes_typical_and_edge_inputs_for_both_prompts() -> None:
    assert {c['metadata']['category'] for c in CASES} == {'typical', 'edge'}
    assert {c['metadata']['kind'] for c in CASES} == {'draft', 'compare'}
    assert sum(c['metadata']['category'] == 'edge' for c in CASES) >= 5


@pytest.mark.parametrize('case', CASES, ids=IDS)
def test_case_is_complete(case: dict[str, Any]) -> None:
    assert case['assert'], 'a case without assertions always passes'
    for a in case['assert']:
        if a['type'] == 'python':
            assert a['value'].startswith('file://asserts.py:')
            assert callable(getattr(asserts, a['value'].removeprefix('file://asserts.py:'), None))
            assert callable(getattr(fields, a['config']['field'], None)), 'field must be a name from fields.py'
        else:
            assert a['type'] in BUILT_IN  # promptfoo reports an unknown type only when the case runs
            assert a['transform'].startswith('file://fields.py:')
            assert callable(getattr(fields, a['transform'].removeprefix('file://fields.py:'), None))
    v = case['vars']
    if case['metadata']['kind'] == 'draft':
        assert v['notes'].strip() and 'restatement' not in v
    else:
        assert v['brief']['progress'].strip() and v['restatement'].strip()


@pytest.mark.parametrize('case', CASES, ids=IDS)
def test_case_runs_through_the_provider_with_a_fake_model(case: dict[str, Any]) -> None:
    """The provider handles every case's variables (the model is faked, so this does not judge the prompt)."""
    compare = case['metadata']['kind'] == 'compare'
    output, _ = provider.run(
        case['vars'], client=FakeClient([{'misunderstandings': []} if compare else {'progress': 'p'}])
    )
    assert ('misunderstandings' if compare else 'progress') in output


def test_provider_refuses_links_that_promptfoo_split_into_one_string() -> None:
    with pytest.raises(TypeError, match='links must be a list'):
        provider.run({'notes': 'n', 'links': 'https://github.com/acme/app/pull/12'}, client=FakeClient([]))


def test_long_pr_body_is_truncated_like_the_real_fetcher() -> None:
    case = BY_ID['D9_edge_very_long_pr_description']
    url = case['vars']['links'][0]
    content = provider.make_fetcher(case['vars']['github'])(url, '')
    assert content is not None
    assert len(content.body) == MAX_BODY + len(' ...[truncated]')
    assert content.body.startswith('Decision: we use Postgres advisory locks')
    assert content.body.endswith('...[truncated]')
