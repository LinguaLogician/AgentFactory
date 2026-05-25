from __future__ import annotations

import argparse
import os
from uuid import uuid4

from deepagents_workshop.agents.field_operations import (
    build_field_operations_agent,
    build_field_prompt,
)
from deepagents_workshop.agents.human_review import (
    build_human_review_agent,
    build_review_prompt,
)
from deepagents_workshop.agents.release_readiness import (
    build_release_prompt,
    build_release_readiness_agent,
)
from deepagents_workshop.config import load_settings, require_configured_model_key
from deepagents_workshop.runtime.human_loop import print_review_result, resolve_interrupts
from deepagents_workshop.runtime.output import print_final
from deepagents_workshop.runtime.streaming import stream_agent


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    settings = load_settings()
    require_configured_model_key(settings)

    if args.command == "release":
        run_release(args)
    elif args.command == "stream-release":
        run_stream_release(args)
    elif args.command == "field":
        run_field(args)
    elif args.command == "review":
        run_review(args)
    else:
        parser.print_help()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="deepagents-run")
    subparsers = parser.add_subparsers(dest="command", required=True)

    release = subparsers.add_parser("release", help="Analyze release readiness")
    add_release_args(release)

    stream_release = subparsers.add_parser("stream-release", help="Stream release readiness analysis")
    add_release_args(stream_release)

    field = subparsers.add_parser("field", help="Build a field operations plan")
    field.add_argument("--place", required=True)
    field.add_argument("--mission", required=True)
    field.add_argument("--days", type=int, default=3)

    review = subparsers.add_parser("review", help="Run an incident review with human approval")
    review.add_argument("--repo", required=True)
    review.add_argument("--incident", required=True)
    review.add_argument("--days", type=int, default=14)

    return parser


def add_release_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--repo", required=True, help="Repository in owner/name form")
    parser.add_argument("--package", dest="package_name")
    parser.add_argument("--topic", required=True)
    parser.add_argument("--days", type=int, default=14)


def run_release(args: argparse.Namespace) -> None:
    agent = build_release_readiness_agent()
    prompt = build_release_prompt(args.repo, args.package_name, args.topic, args.days)
    result = agent.invoke({"messages": [{"role": "user", "content": prompt}]}, version="v2")
    print_final(result, title="Release Readiness")


def run_stream_release(args: argparse.Namespace) -> None:
    agent = build_release_readiness_agent()
    prompt = build_release_prompt(args.repo, args.package_name, args.topic, args.days)
    payload = {"messages": [{"role": "user", "content": prompt}]}
    stream_agent(agent, payload)


def run_field(args: argparse.Namespace) -> None:
    agent = build_field_operations_agent()
    prompt = build_field_prompt(args.place, args.mission, args.days)
    result = agent.invoke({"messages": [{"role": "user", "content": prompt}]}, version="v2")
    print_final(result, title="Field Operations Plan")


def run_review(args: argparse.Namespace) -> None:
    os.environ["GITHUB_REPOSITORY"] = args.repo
    agent = build_human_review_agent()
    prompt = build_review_prompt(args.repo, args.incident, args.days)
    config = {"configurable": {"thread_id": f"incident-{uuid4()}"}}
    result = agent.invoke(
        {"messages": [{"role": "user", "content": prompt}]},
        config=config,
        version="v2",
    )
    resolved = resolve_interrupts(agent, result, config)
    print_review_result(resolved)


if __name__ == "__main__":
    main()
