"""The real AI pipeline from the handoff-ai package, set up from backend settings.

Enable with AI_PIPELINE=app.ai.pipeline:Pipeline.
"""

import logging

import handoff_ai
from app.config import get_settings
from handoff_ai.prompts import MAX_TOKENS, MODEL

log = logging.getLogger(__name__)


class Pipeline(handoff_ai.Pipeline):
    def __init__(self) -> None:
        settings = get_settings()
        # An unset ANTHROPIC_MODEL or ANTHROPIC_MAX_TOKENS keeps the package's tuned default
        super().__init__(
            api_key=settings.anthropic_api_key,
            github_token=settings.github_token,
            model=settings.anthropic_model or None,
            max_tokens=settings.anthropic_max_tokens,
            timeout=settings.anthropic_timeout_seconds,
        )
        # A warning, not info: the backend configures no logging, so only warnings and above reach the console
        for name, value, tuned in (
            ('ANTHROPIC_MODEL', self.model, MODEL),
            ('ANTHROPIC_MAX_TOKENS', self.max_tokens, MAX_TOKENS),
        ):
            if value != tuned:
                log.warning(
                    "%s=%s overrides %s, which handoff-ai's active prompts were tuned with. "
                    'Use overrides for demos and tests only.',
                    name,
                    value,
                    tuned,
                )
