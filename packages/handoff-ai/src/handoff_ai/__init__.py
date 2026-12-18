"""The AI half of the developer handoff tool: prompts, the pipeline that calls Claude, and the API contract."""

from handoff_ai.interface import AIPipeline, AIPipelineError, BriefDraft, LinkReference
from handoff_ai.pipeline import Pipeline

__all__ = ['AIPipeline', 'AIPipelineError', 'BriefDraft', 'LinkReference', 'Pipeline']
