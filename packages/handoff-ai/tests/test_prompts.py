"""The reply models own the reply's structure and the active prompts own what each field means (D-026)."""

import json
import re

import anthropic
import pytest
from pydantic import BaseModel

from handoff_ai.pipeline import ComparisonOutput, DraftOutput
from handoff_ai.prompts import COMPARE_RESTATEMENT_VERSION, DRAFT_BRIEF_VERSION, load_prompt

ACTIVE = [(DRAFT_BRIEF_VERSION, DraftOutput), (COMPARE_RESTATEMENT_VERSION, ComparisonOutput)]


@pytest.mark.parametrize(('version', 'model'), ACTIVE, ids=[v for v, _ in ACTIVE])
def test_prompt_describes_exactly_the_reply_fields(version: str, model: type[BaseModel]) -> None:
    described = re.findall(r'^- `(\w+)`:', load_prompt(version), flags=re.MULTILINE)
    assert sorted(described) == sorted(model.model_fields)
    assert len(described) == len(set(described)), 'a field is described twice'


@pytest.mark.parametrize(('version', 'model'), ACTIVE, ids=[v for v, _ in ACTIVE])
def test_reply_schema_carries_no_descriptions(version: str, model: type[BaseModel]) -> None:
    # A description reaches the model outside the versioned prompt, so field meaning belongs in the prompt instead.
    assert '"description"' not in json.dumps(anthropic.transform_schema(model))
