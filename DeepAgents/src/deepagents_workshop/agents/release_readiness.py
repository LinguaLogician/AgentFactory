from __future__ import annotations

from deepagents import create_deep_agent

from deepagents_workshop.config import RuntimeSettings, load_settings
from deepagents_workshop.tools.github import (
    get_github_releases,
    get_github_repository,
    get_recent_github_commits,
    search_github_issues,
)
from deepagents_workshop.tools.news import search_gdelt_news
from deepagents_workshop.tools.packages import get_npm_package, get_pypi_package


SYSTEM_PROMPT = """
You are a senior release readiness analyst for engineering leadership.

Use real tool results only. Do not invent metrics, incidents, package versions, or news.
Break the work into investigation notes, repository findings, ecosystem signals, and a final risk brief.
Write useful intermediate notes to the virtual file system before the final answer.

Final answer requirements:
- Start with a concise readiness verdict.
- List the strongest release blockers or risks, each with evidence and source URLs when available.
- Include recent activity, packaging signals, ecosystem or news signals, and recommended next actions.
- Call out uncertainty explicitly when public data is thin or an API rate limit blocks evidence.
""".strip()


def build_release_readiness_agent(settings: RuntimeSettings | None = None):
    active_settings = settings or load_settings()
    return create_deep_agent(
        model=active_settings.agent_model,
        system_prompt=SYSTEM_PROMPT,
        tools=[
            get_github_repository,
            get_github_releases,
            get_recent_github_commits,
            search_github_issues,
            get_pypi_package,
            get_npm_package,
            search_gdelt_news,
        ],
        subagents=[
            {
                "name": "repository-analyst",
                "description": "Investigates repository health, recent commits, releases, and issue signals.",
                "system_prompt": (
                    "Analyze only repository evidence. Prefer GitHub repository, release, commit, "
                    "and issue tools. Save concise findings to repo_findings.md."
                ),
                "tools": [
                    get_github_repository,
                    get_github_releases,
                    get_recent_github_commits,
                    search_github_issues,
                ],
            },
            {
                "name": "ecosystem-researcher",
                "description": "Investigates package registry metadata and public news signals.",
                "system_prompt": (
                    "Analyze package and external ecosystem evidence. Use PyPI, npm, and GDELT tools. "
                    "Save concise findings to ecosystem_findings.md."
                ),
                "tools": [get_pypi_package, get_npm_package, search_gdelt_news],
            },
            {
                "name": "risk-editor",
                "description": "Synthesizes evidence into an executive release risk brief.",
                "system_prompt": (
                    "Use the files already written by other agents and produce a crisp risk brief. "
                    "Do not fetch new data unless a cited claim needs verification."
                ),
            },
        ],
    )


def build_release_prompt(repo: str, package_name: str | None, topic: str, days: int) -> str:
    package_line = f"Package registry target: {package_name}" if package_name else "No package target supplied."
    return f"""
Assess release readiness for:
- GitHub repository: {repo}
- Topic: {topic}
- Evidence window: last {days} days where tools support time filtering
- {package_line}

Tasks:
1. Parse the repository owner/name and inspect repository metadata, recent releases, recent commits, and active issue signals.
2. Inspect package registry metadata when a package name is available.
3. Search recent public news or ecosystem signals related to the topic.
4. Save intermediate notes, then produce the final risk brief.
""".strip()
