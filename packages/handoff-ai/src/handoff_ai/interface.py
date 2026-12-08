"""Contract between the backend and the AI pipeline. See backend/docs/api-contract.md.

The backend implements `AIPipeline` with its own stub and picks an implementation with its AI_PIPELINE setting.
The AI never changes handoff state.
"""

from typing import Protocol

from pydantic import BaseModel, Field


class LinkReference(BaseModel):
    url: str
    title: str | None = None
    note: str | None = None


class BriefDraft(BaseModel):
    """Structured handoff brief. Also the API's `BriefContent`."""

    progress: str
    decisions: list[str] = Field(default_factory=list)
    remaining_tasks: list[str] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)
    references: list[LinkReference] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)  # missing details, e.g. "content not fetched: <url>"


class AIPipelineError(Exception):
    """Raise for any LLM or GitHub failure; the backend maps it to HTTP 502."""


class AIPipeline(Protocol):
    def draft_brief(self, notes: str, links: list[str]) -> BriefDraft:
        """Fetch link content (GitHub) and organise notes into a brief, listing gaps."""

    def compare_restatement(self, brief: BriefDraft, restatement: str) -> list[str]:
        """Return possible misunderstandings in the receiver's restatement (empty if none)."""
