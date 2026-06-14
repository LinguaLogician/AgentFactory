from __future__ import annotations

from harness.config import Settings
from harness.tools.sqlite_tools import OpsStore


def bootstrap_demo_data(settings: Settings, force: bool = False) -> None:
    settings.ensure_directories()
    store = OpsStore(settings.database_path, settings.seed_sql_path)
    store.initialize(force=force)
