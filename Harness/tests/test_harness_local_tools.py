from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from harness.config import Settings
from harness.runtime import bootstrap_demo_data
from harness.tools import build_default_registry


def _temp_settings(project_root: Path, temp_dir: Path) -> Settings:
    base = Settings.from_env(project_root)
    return Settings(
        project_root=base.project_root,
        llm_model=base.llm_model,
        llm_api_url=base.llm_api_url,
        llm_api_base_url=base.llm_api_base_url,
        llm_api_key=base.llm_api_key,
        database_path=temp_dir / "ops-demo.db",
        output_dir=temp_dir / "outputs",
        knowledge_base_dir=base.knowledge_base_dir,
        seed_sql_path=base.seed_sql_path,
    )


def test_operations_tools_use_real_sqlite_database() -> None:
    project_root = Path(__file__).resolve().parents[1]
    with TemporaryDirectory() as raw_dir:
        settings = _temp_settings(project_root, Path(raw_dir))
        bootstrap_demo_data(settings, force=True)
        registry = build_default_registry(settings)

        observation = registry.get("get_incident_context").run(
            {"incident_id": "INC-2026-0525-001"}
        )
        assert observation["ok"] is True
        assert observation["data"]["incident"]["service"] == "checkout-api"

        impact = registry.get("calculate_customer_impact").run(
            {"since": "2026-05-25T20:00:00+08:00"}
        )
        assert impact["ok"] is True
        assert impact["data"]["totals"]["failed_payments"] >= 1


def test_knowledge_base_search_reads_real_markdown() -> None:
    project_root = Path(__file__).resolve().parents[1]
    with TemporaryDirectory() as raw_dir:
        settings = _temp_settings(project_root, Path(raw_dir))
        bootstrap_demo_data(settings, force=True)
        registry = build_default_registry(settings)
        observation = registry.get("search_runbooks").run(
            {"query": "payment_provider_retry_v2 provider_timeout rollback", "top_k": 3}
        )
        assert observation["ok"] is True
        paths = [match["path"] for match in observation["data"]["matches"]]
        assert "runbooks/payment-provider-timeout.md" in paths
