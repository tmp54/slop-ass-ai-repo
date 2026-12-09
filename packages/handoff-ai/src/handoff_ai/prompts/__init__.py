"""Versioned prompt files. Bump the version suffix in the filename (and the constants below) on any change.

The constants name the active version of each prompt: the one the backend runs and CI evaluates.
"""

from functools import lru_cache
from pathlib import Path

DRAFT_BRIEF_VERSION = 'draft_brief_v3'
COMPARE_RESTATEMENT_VERSION = 'compare_restatement_v3'

# Tuned with the active versions above. `Pipeline` accepts overrides for demos and tests only;
# change these together with a prompt version, with eval results in the PR.
MODEL = 'claude-sonnet-5-5'
MAX_TOKENS = 4096

_DIR = Path(__file__).parent


@lru_cache
def load_prompt(name: str) -> str:
    return (_DIR / f'{name}.md').read_text(encoding='utf-8').strip()
