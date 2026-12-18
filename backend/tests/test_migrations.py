from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text

from app.config import get_settings
from app.db import Base


def test_migrations_build_the_schema_the_models_describe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The other tests create tables from the models, so only this one notices a model change without a migration."""
    url = f'sqlite:///{tmp_path / "m.db"}'
    monkeypatch.setenv('DATABASE_URL', url)
    get_settings.cache_clear()
    try:
        command.upgrade(Config('alembic.ini'), 'head')
    finally:
        get_settings.cache_clear()
    engine = create_engine(url)
    assert set(Base.metadata.tables) <= set(inspect(engine).get_table_names())
    with engine.connect() as conn:
        assert compare_metadata(MigrationContext.configure(conn), Base.metadata) == []


def test_sender_confirmed_migration_folds_history_into_completed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = f'sqlite:///{tmp_path / "m.db"}'
    monkeypatch.setenv('DATABASE_URL', url)
    get_settings.cache_clear()
    engine = create_engine(url)
    cfg = Config('alembic.ini')

    def history() -> list[tuple[int, str, str | None, str]]:
        with engine.connect() as c:
            rows = c.execute(text('SELECT handoff_id, event, from_state, to_state FROM transitions ORDER BY id'))
            return [tuple(r) for r in rows]

    def states() -> dict[int, str]:
        with engine.connect() as c:
            return dict(c.execute(text('SELECT id, state FROM handoffs')).all())

    try:
        command.upgrade(cfg, '33f4435e65f4')
        with engine.begin() as c:
            for hid, state in [(1, 'completed'), (2, 'sender_confirmed')]:
                c.execute(
                    text(
                        'INSERT INTO handoffs (id, title, notes, links, state, created_at, updated_at) '
                        "VALUES (:id, 't', 'n', '[]', :state, '2026-01-01', '2026-01-01')"
                    ),
                    {'id': hid, 'state': state},
                )
            rows = [
                (1, 'confirm', 'receiver_restated', 'sender_confirmed'),
                (1, 'complete', 'sender_confirmed', 'completed'),
                (2, 'confirm', 'receiver_restated', 'sender_confirmed'),
            ]
            for hid, event, src, dst in rows:
                c.execute(
                    text(
                        'INSERT INTO transitions (handoff_id, event, from_state, to_state, actor, created_at) '
                        "VALUES (:hid, :event, :src, :dst, 'sender', '2026-01-01')"
                    ),
                    {'hid': hid, 'event': event, 'src': src, 'dst': dst},
                )

        command.upgrade(cfg, 'head')
        assert states() == {1: 'completed', 2: 'completed'}
        assert history() == [
            (1, 'confirm', 'receiver_restated', 'completed'),
            (2, 'confirm', 'receiver_restated', 'completed'),
        ]

        command.downgrade(cfg, '33f4435e65f4')
        assert sorted(history()) == sorted(
            [
                (1, 'confirm', 'receiver_restated', 'sender_confirmed'),
                (1, 'complete', 'sender_confirmed', 'completed'),
                (2, 'confirm', 'receiver_restated', 'sender_confirmed'),
                (2, 'complete', 'sender_confirmed', 'completed'),
            ]
        )
    finally:
        get_settings.cache_clear()
