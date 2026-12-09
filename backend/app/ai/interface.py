"""The backend's entry point to the AI. The contract itself lives in the handoff-ai package (`handoff_ai`).

The backend calls only `draft_brief` and `compare_restatement` from this module. They delegate to
the class named by the AI_PIPELINE setting (`module:Class`). The AI never changes handoff state.
"""

from functools import lru_cache
from importlib import import_module
from typing import cast

from app.config import get_settings
from handoff_ai import AIPipeline, BriefDraft


@lru_cache
def get_pipeline() -> AIPipeline:
    module_name, _, class_name = get_settings().ai_pipeline.partition(':')
    return cast(AIPipeline, getattr(import_module(module_name), class_name)())


def draft_brief(notes: str, links: list[str]) -> BriefDraft:
    return get_pipeline().draft_brief(notes, links)


def compare_restatement(brief: BriefDraft, restatement: str) -> list[str]:
    return get_pipeline().compare_restatement(brief, restatement)
