"""Prompt test suite: runs every case in `prompt_cases.json` against the real model (opt-in).

    RUN_LIVE_AI=1 ANTHROPIC_API_KEY=... uv run pytest tests/ai/test_prompt_live.py -v

Each run writes the raw outputs and failures to `tests/ai/results/<UTC time>_<prompt versions>.json`, or to the
path in PROMPT_RESULTS_FILE. Keep the runs you cite in the PR: they are the before/after evidence for a prompt change.
Model output varies between runs, so a flaky case is a finding too: record it instead of re-running until it passes.
"""

import json
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from app.ai.pipeline import AISettings
from app.ai.prompts import COMPARE_RESTATEMENT_VERSION, DRAFT_BRIEF_VERSION
from app.config import get_settings
from tests.ai.prompt_checks import load_cases, run_case, run_checks

CASES = load_cases()
RESULTS_DIR = Path(__file__).parent / 'results'

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(os.environ.get('RUN_LIVE_AI') != '1', reason='set RUN_LIVE_AI=1 to call the real API'),
]


@pytest.fixture(scope='module', autouse=True)
def require_api_key() -> None:
    if not get_settings().anthropic_api_key:
        pytest.skip('ANTHROPIC_API_KEY is not set')


@pytest.fixture(scope='module')
def record() -> Iterator[list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    yield rows
    if not rows:
        return
    now = datetime.now(UTC)
    path = Path(
        os.environ.get('PROMPT_RESULTS_FILE')
        or RESULTS_DIR / f'{now:%Y%m%dT%H%M%SZ}_{DRAFT_BRIEF_VERSION}_{COMPARE_RESTATEMENT_VERSION}.json'
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    run = {
        'time': now.isoformat(),
        'model': AISettings().anthropic_model,
        'prompts': [DRAFT_BRIEF_VERSION, COMPARE_RESTATEMENT_VERSION],
        'passed': sum(not r['failures'] for r in rows),
        'total': len(rows),
        'cases': rows,
    }
    path.write_text(json.dumps(run, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


@pytest.mark.parametrize('case', CASES, ids=[c['id'] for c in CASES])
def test_prompt_case(case: dict[str, Any], record: list[dict[str, Any]]) -> None:
    result = run_case(case)
    failures = run_checks(case, result)
    record.append({'id': case['id'], 'category': case['category'], 'failures': failures, 'output': result})
    assert not failures, '\n'.join(failures) + f'\noutput: {json.dumps(result, ensure_ascii=False, indent=2)}'
