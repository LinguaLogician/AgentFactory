from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from harness.agents import IncidentCommanderAgent
from harness.config import Settings
from harness.reports import render_markdown_report
from harness.runtime import AgentRunner, bootstrap_demo_data
from harness.runtime.evaluator import DeterministicEvaluator
from harness.runtime.trace import load_trace
from harness.scenarios import get_scenario, list_scenarios
from harness.tools import build_default_registry
from harness.tools.sqlite_tools import OpsStore


def _settings() -> Settings:
    settings = Settings.from_env()
    settings.ensure_directories()
    return settings


def cmd_init(args: argparse.Namespace) -> int:
    settings = _settings()
    bootstrap_demo_data(settings, force=args.reset)
    print(f"Initialized SQLite database: {settings.database_path}")
    return 0


def cmd_list_tools(_: argparse.Namespace) -> int:
    settings = _settings()
    bootstrap_demo_data(settings, force=False)
    registry = build_default_registry(settings)
    print(registry.render_for_prompt())
    return 0


def cmd_list_scenarios(_: argparse.Namespace) -> int:
    scenarios = [
        {"id": scenario.id, "title": scenario.title, "metadata": scenario.metadata}
        for scenario in list_scenarios()
    ]
    print(json.dumps(scenarios, ensure_ascii=False, indent=2))
    return 0


def cmd_query(args: argparse.Namespace) -> int:
    settings = _settings()
    bootstrap_demo_data(settings, force=False)
    store = OpsStore(settings.database_path, settings.seed_sql_path)
    rows = store.query(args.sql)
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    settings = _settings()
    bootstrap_demo_data(settings, force=args.reset_db)
    scenario = get_scenario(args.scenario)
    registry = build_default_registry(settings)
    runner = AgentRunner(
        settings=settings,
        agent=IncidentCommanderAgent(),
        registry=registry,
    )
    result = runner.run(scenario, max_steps=args.max_steps)
    report_path = settings.output_dir / "reports" / f"{result.run_id}.md"
    render_markdown_report(result, scenario, report_path)
    print(json.dumps(result.final, ensure_ascii=False, indent=2))
    print(f"\nTrace: {result.trace_path}")
    print(f"Report: {report_path}")
    print(f"Evaluation: {json.dumps(result.evaluation.as_dict(), ensure_ascii=False)}")
    return 0 if result.evaluation.passed else 2


def cmd_evaluate(args: argparse.Namespace) -> int:
    scenario = get_scenario(args.scenario)
    events = load_trace(Path(args.trace))
    result = DeterministicEvaluator().evaluate(scenario, events)
    print(json.dumps(result.as_dict(), ensure_ascii=False, indent=2))
    return 0 if result.passed else 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m harness.cli",
        description="Agent Harness demo CLI.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    init = subparsers.add_parser("init", help="Initialize the local SQLite demo database.")
    init.add_argument("--reset", action="store_true", help="Recreate the SQLite database.")
    init.set_defaults(func=cmd_init)

    list_tools = subparsers.add_parser("list-tools", help="Print the tool catalog.")
    list_tools.set_defaults(func=cmd_list_tools)

    list_scenario_cmd = subparsers.add_parser("list-scenarios", help="Print scenario catalog.")
    list_scenario_cmd.set_defaults(func=cmd_list_scenarios)

    query = subparsers.add_parser("query", help="Run a direct SQLite query for inspection.")
    query.add_argument("sql")
    query.set_defaults(func=cmd_query)

    run = subparsers.add_parser("run", help="Run a complete Agent Harness scenario.")
    run.add_argument("--scenario", default="incident_payment_latency")
    run.add_argument("--max-steps", type=int, default=10)
    run.add_argument("--reset-db", action="store_true")
    run.set_defaults(func=cmd_run)

    evaluate = subparsers.add_parser("evaluate", help="Evaluate an existing trace.")
    evaluate.add_argument("--scenario", default="incident_payment_latency")
    evaluate.add_argument("--trace", required=True)
    evaluate.set_defaults(func=cmd_evaluate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
