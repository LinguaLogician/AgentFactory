from __future__ import annotations

from urllib.parse import quote

from langchain_core.tools import tool

from deepagents_workshop.tools.http_client import request_json
from deepagents_workshop.tools.serialization import compact_json


@tool
def get_pypi_package(package_name: str) -> str:
    """Fetch live package metadata from the PyPI JSON API."""
    data = request_json("GET", f"https://pypi.org/pypi/{quote(package_name)}/json")
    info = data.get("info", {})
    releases = data.get("releases", {})
    latest_version = info.get("version")
    latest_files = releases.get(latest_version, [])
    selected = {
        "name": info.get("name"),
        "version": latest_version,
        "summary": info.get("summary"),
        "requires_python": info.get("requires_python"),
        "project_urls": info.get("project_urls"),
        "release_file_count": len(latest_files),
        "latest_uploads": [
            {
                "filename": item.get("filename"),
                "packagetype": item.get("packagetype"),
                "python_version": item.get("python_version"),
                "upload_time_iso_8601": item.get("upload_time_iso_8601"),
                "size": item.get("size"),
            }
            for item in latest_files[:8]
        ],
    }
    return compact_json(selected)


@tool
def get_npm_package(package_name: str) -> str:
    """Fetch live package metadata from the npm registry."""
    data = request_json("GET", f"https://registry.npmjs.org/{quote(package_name, safe='')}")
    dist_tags = data.get("dist-tags", {})
    latest = dist_tags.get("latest")
    version_info = (data.get("versions") or {}).get(latest, {})
    selected = {
        "name": data.get("name"),
        "description": data.get("description"),
        "dist_tags": dist_tags,
        "latest_version": latest,
        "latest_dependencies": version_info.get("dependencies"),
        "latest_peer_dependencies": version_info.get("peerDependencies"),
        "license": version_info.get("license") or data.get("license"),
        "homepage": data.get("homepage"),
        "repository": data.get("repository"),
        "time": {
            "created": (data.get("time") or {}).get("created"),
            "modified": (data.get("time") or {}).get("modified"),
            "latest": (data.get("time") or {}).get(latest),
        },
    }
    return compact_json(selected)
