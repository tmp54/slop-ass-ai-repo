import json
from pathlib import Path

from app.main import app


def test_committed_spec_matches_app() -> None:
    """The frontend client is generated from openapi.json, so it must match the app."""
    committed = json.loads((Path(__file__).parents[1] / 'openapi.json').read_text())
    assert committed == json.loads(json.dumps(app.openapi())), 'openapi.json is stale: run `just openapi`'
