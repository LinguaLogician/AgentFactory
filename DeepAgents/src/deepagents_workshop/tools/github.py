from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from langchain_core.tools import tool

from deepagents_workshop.config import load_settings
from deepagents_workshop.tools.http_client import request_json
from deepagents_workshop.tools.serialization import compact_json, limit_items


GITHUB_API = "https://api.github.com"


def _headers() -> dict[str, str]:
    settings = load_settings()
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"
    return headers


@tool
def get_github_repository(owner: str, name: str) -> str:
    """Fetch live metadata for a public or token-accessible GitHub repository."""
    data = request_json(
        "GET",
        f"{GITHUB_API}/repos/{owner}/{name}",
        headers=_headers(),
    )
    selected = {
        "full_name": data.get("full_name"),
        "description": data.get("description"),
        "default_branch": data.get("default_branch"),
        "stars": data.get("stargazers_count"),
        "forks": data.get("forks_count"),
        "open_issues": data.get("open_issues_count"),
        "license": (data.get("license") or {}).get("spdx_id"),
        "pushed_at": data.get("pushed_at"),
        "created_at": data.get("created_at"),
        "updated_at": data.get("updated_at"),
        "homepage": data.get("homepage"),
        "html_url": data.get("html_url"),
    }
    return compact_json(selected)


@tool
def get_github_releases(owner: str, name: str, max_results: int = 8) -> str:
    """Fetch recent GitHub releases for a repository."""
    data = request_json(
        "GET",
        f"{GITHUB_API}/repos/{owner}/{name}/releases",
        params={"per_page": max(1, min(max_results, 20))},
        headers=_headers(),
    )
    releases = [
        {
            "tag_name": item.get("tag_name"),
            "name": item.get("name"),
            "draft": item.get("draft"),
            "prerelease": item.get("prerelease"),
            "published_at": item.get("published_at"),
            "html_url": item.get("html_url"),
            "body": (item.get("body") or "")[:1200],
        }
        for item in data
    ]
    return compact_json(releases)


@tool
def get_recent_github_commits(
    owner: str,
    name: str,
    branch: str | None = None,
    since_days: int = 14,
    max_results: int = 10,
) -> str:
    """Fetch recent commits from a GitHub repository."""
    since = datetime.now(timezone.utc) - timedelta(days=max(1, min(since_days, 90)))
    params: dict[str, Any] = {
        "since": since.isoformat().replace("+00:00", "Z"),
        "per_page": max(1, min(max_results, 30)),
    }
    if branch:
        params["sha"] = branch
    data = request_json(
        "GET",
        f"{GITHUB_API}/repos/{owner}/{name}/commits",
        params=params,
        headers=_headers(),
    )
    commits = [
        {
            "sha": item.get("sha"),
            "html_url": item.get("html_url"),
            "message": ((item.get("commit") or {}).get("message") or "").splitlines()[0],
            "author": (((item.get("commit") or {}).get("author") or {}).get("name")),
            "date": (((item.get("commit") or {}).get("author") or {}).get("date")),
        }
        for item in data
    ]
    return compact_json(commits)


@tool
def search_github_issues(query: str, max_results: int = 10) -> str:
    """Search live GitHub issues or pull requests using GitHub search syntax."""
    data = request_json(
        "GET",
        f"{GITHUB_API}/search/issues",
        params={
            "q": query,
            "sort": "updated",
            "order": "desc",
            "per_page": max(1, min(max_results, 20)),
        },
        headers=_headers(),
    )
    items = [
        {
            "number": item.get("number"),
            "title": item.get("title"),
            "state": item.get("state"),
            "html_url": item.get("html_url"),
            "updated_at": item.get("updated_at"),
            "comments": item.get("comments"),
            "labels": [label.get("name") for label in item.get("labels", [])],
            "body": (item.get("body") or "")[:1200],
        }
        for item in limit_items(data.get("items", []), max_results)
    ]
    return compact_json({"total_count": data.get("total_count"), "items": items})


@tool
def create_github_issue(title: str, body: str, labels: list[str] | None = None) -> str:
    """Create a GitHub issue in the configured repository after human approval."""
    settings = load_settings()
    if not settings.github_token:
        raise RuntimeError("GITHUB_TOKEN is required to create a GitHub issue.")
    if not settings.github_repository:
        raise RuntimeError("GITHUB_REPOSITORY or --repo is required to create a GitHub issue.")

    payload: dict[str, Any] = {"title": title, "body": body}
    if labels:
        payload["labels"] = labels

    data = request_json(
        "POST",
        f"{GITHUB_API}/repos/{settings.github_repository}/issues",
        json_body=payload,
        headers=_headers(),
    )
    return compact_json(
        {
            "number": data.get("number"),
            "title": data.get("title"),
            "state": data.get("state"),
            "html_url": data.get("html_url"),
        }
    )
