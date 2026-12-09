import logging

import pytest

from app.ai import interface
from app.ai.pipeline import Pipeline
from app.config import get_settings
from handoff_ai.prompts import MAX_TOKENS, MODEL


def test_real_pipeline_gets_backend_settings_and_warns_about_overrides(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv('AI_PIPELINE', 'app.ai.pipeline:Pipeline')
    monkeypatch.setenv('ANTHROPIC_MODEL', 'claude-haiku-5-5')
    monkeypatch.setenv('ANTHROPIC_MAX_TOKENS', '1000')
    get_settings.cache_clear()

    with caplog.at_level(logging.WARNING, logger='app.ai.pipeline'):
        pipeline = interface.get_pipeline()

    assert isinstance(pipeline, Pipeline)
    assert (pipeline.model, pipeline.max_tokens) == ('claude-haiku-5-5', 1000)
    assert [r.getMessage().split(' overrides')[0] for r in caplog.records] == [
        'ANTHROPIC_MODEL=claude-haiku-5-5',
        'ANTHROPIC_MAX_TOKENS=1000',
    ]


@pytest.mark.parametrize(('model', 'max_tokens'), [('', '0'), (MODEL, str(MAX_TOKENS))])
def test_unset_or_tuned_values_keep_the_defaults_without_a_warning(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, model: str, max_tokens: str
) -> None:
    monkeypatch.setenv('ANTHROPIC_MODEL', model)
    monkeypatch.setenv('ANTHROPIC_MAX_TOKENS', max_tokens)
    get_settings.cache_clear()

    with caplog.at_level(logging.WARNING, logger='app.ai.pipeline'):
        pipeline = Pipeline()

    assert (pipeline.model, pipeline.max_tokens) == (MODEL, MAX_TOKENS)
    assert caplog.records == []
