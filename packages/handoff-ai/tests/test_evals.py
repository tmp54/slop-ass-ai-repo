"""Unit tests of the eval scripts: field transforms, Python assertions, the echo check and the CI report."""

import json
from typing import Any

import pytest

import asserts
import echo
import fields
import report
from handoff_ai import Pipeline
from tests.test_pipeline import FakeClient, draft, make_fetcher

RESULT = {
    'progress': 'Login page is built.',
    'gaps': ['Which API should it call?', 'Who is Sam?'],
    'references': [{'url': 'https://github.com/a/b/pull/1', 'title': 'T', 'note': None}],
    'blockers': [],
}


def test_items_flattens_fields_and_reads_json_text_like_the_echo_provider_returns() -> None:
    assert fields.items(RESULT, 'references') == ['https://github.com/a/b/pull/1 T']
    assert fields.items(json.dumps(RESULT), 'gaps') == RESULT['gaps']
    assert fields.items(RESULT, 'statements') == ['Login page is built.']
    assert fields.items(RESULT, 'model_text') == ['Login page is built.', *RESULT['gaps']]
    assert fields.items(RESULT, 'decisions') == []


def test_model_text_leaves_out_what_the_pipeline_copies_or_adds() -> None:
    # Regression: a PR titled after a tag name failed the tag-name check in default_test.yaml on a correct brief
    ref = {
        'url': 'https://github.com/o/sender_notes/pull/1',
        'title': 'Rename sender_notes column',
        'note': 'Renames it.',
    }
    brief = {'progress': 'p', 'references': [ref], 'gaps': [f'content not fetched: {ref["url"]}']}
    assert 'sender_notes' not in fields.model_text(brief, None)
    ref['note'] = 'Renames the `sender_notes` column.'
    assert 'sender_notes' in fields.model_text(brief, None)


def test_transforms_join_items_one_per_line() -> None:
    assert fields.gaps(RESULT, None) == 'Which API should it call?\nWho is Sam?'
    assert fields.blockers(RESULT, None) == ''


@pytest.mark.parametrize(
    ('name', 'config', 'passes'),
    [
        ('min_items', {'field': 'gaps', 'n': 2}, True),
        ('min_items', {'field': 'blockers', 'n': 1}, False),
        ('max_items', {'field': 'gaps', 'n': 1}, False),
        ('max_items', {'field': 'decisions', 'n': 0}, True),
        ('max_matches', {'field': 'gaps', 'terms': ['?'], 'n': 1}, False),
        ('max_matches', {'field': 'gaps', 'terms': ['SAM'], 'n': 1}, True),
        ('cjk_ratio_min', {'field': 'progress', 'min': 0.5}, False),
        ('references_have_notes', {'field': 'references'}, False),
    ],
)
def test_python_assertions(name: str, config: dict[str, Any], passes: bool) -> None:
    result = getattr(asserts, name)(RESULT, {'config': config})
    assert result['pass'] is passes and result['score'] == (1.0 if passes else 0.0)
    assert passes or result['reason'] != 'Assertion passed'


def test_references_have_notes_passes_when_every_reference_has_one() -> None:
    noted = {'references': [{'url': 'https://github.com/a/b/pull/1', 'note': 'The PR'}]}
    assert asserts.references_have_notes(json.dumps(noted), {'config': {'field': 'references'}})['pass']
    assert asserts.references_have_notes({'progress': 'p'}, {'config': {'field': 'references'}})['pass']


def test_model_gaps_leave_out_the_gaps_the_pipeline_adds() -> None:
    url, unfetched = 'https://github.com/o/r/pull/1', 'https://github.com/o/r/pull/2'
    github = {url: {'kind': 'pull', 'title': 'x', 'body': 'LGTM\U000e0041'}}
    reply = {**draft(), 'gaps': ['Who owns the rollout?']}
    brief = Pipeline(client=FakeClient([reply]), fetcher=make_fetcher(github)).draft_brief('n', [url, unfetched])
    assert len(brief.gaps) == 3  # the model's, the unfetched link's and the hidden characters'
    assert fields.items(brief.model_dump(), 'model_gaps') == ['Who owns the rollout?']


def test_cjk_ratio_counts_letters_only_and_fails_on_empty_text() -> None:
    config = {'config': {'field': 'progress', 'min': 0.5}}
    assert asserts.cjk_ratio_min({'progress': '登入頁面已完成 (API)'}, config)['pass']
    assert not asserts.cjk_ratio_min({'progress': '123 456'}, config)['pass']


def _row(case: str, label: str, success: bool, failure: int = 0, reasons: list[str] | None = None) -> dict[str, Any]:
    components = [{'pass': False, 'reason': r} for r in reasons or []]
    return {
        'testCase': {'description': case},
        'prompt': {'label': label},
        'success': success,
        'failureReason': failure,
        'error': (reasons or [''])[0],
        'gradingResult': {'componentResults': components},
        'tokenUsage': {'total': 120},
        'cost': 0.0004,
        'response': {'metadata': {'model': 'm', 'prompts': ['draft_v9', 'compare_v9']}},
    }


def test_echo_check_flags_a_case_that_accepts_its_bad_output(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(echo, 'paired_cases', lambda: [{'description': 'A'}, {'description': 'B'}])
    rows = [_row('A', 'good', True), _row('A', 'bad', False, 1, ['x']), _row('B', 'good', True), _row('B', 'bad', True)]
    assert echo.problems(rows) == ['B accepts its bad output, so it could pass whatever the model says']
    assert echo.problems(rows[:2] + [_row('B', 'good', False, 2, ['boom'])]) == [
        'B: its good output errored: boom',
        'B: no result for its bad output',
    ]


def test_report_counts_runs_and_separates_errors_from_failures() -> None:
    rows = [
        _row('A', 'x', True),
        _row('A', 'x', False, 1, ['gaps has 9 items (max 8)']),
        _row('B', 'x', False, 2, ['boom']),
    ]
    s = report.summarize(rows)
    assert s['runs'] == {'A': [1, 2], 'B': [0, 1]}
    assert s['reasons']['A'] == {'gaps has 9 items (max 8)': 1}
    assert s['errors'] == {'B: boom': 1}
    assert (s['tokens'], round(s['cost'], 4)) == (360, 0.0012)

    text = report.comment(rows, rows[:2], 'https://github.com/o/r/actions/runs/1', 'abc1234def5678')
    assert '| A | 1/2 ⚠️ | 1/2 ⚠️ |' in text and '| B | - | 0/1 ⚠️ |' in text
    assert '**A** (1 of 2 runs): gaps has 9 items (max 8)' in text
    assert 'draft_v9, compare_v9' in text and '[this workflow run](https://github.com/o/r/actions/runs/1)' in text
    assert 'Evaluated commit `abc1234`.' in text and 'mark it ready again' in text
    assert 'or its eval failed to run' in report.comment(rows, None, None)
    assert 'Evaluated commit' not in report.comment(rows, None, None)
