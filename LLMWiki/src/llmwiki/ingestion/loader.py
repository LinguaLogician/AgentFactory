from __future__ import annotations

from pathlib import Path

from llmwiki.domain import Document


SUPPORTED_SUFFIXES = {".md", ".txt", ".rst"}


def load_documents(source_dir: Path) -> list[Document]:
    if not source_dir.exists():
        raise FileNotFoundError(f"Source directory does not exist: {source_dir}")

    documents: list[Document] = []
    for path in sorted(source_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_SUFFIXES:
            continue
        if any(part.startswith(".") for part in path.parts):
            continue

        text = path.read_text(encoding="utf-8")
        documents.append(
            Document(
                source_path=path,
                title=_extract_title(path, text),
                text=text,
                metadata={"suffix": path.suffix.lower()},
            )
        )
    return documents


def _extract_title(path: Path, text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped.removeprefix("# ").strip()
    return path.stem.replace("-", " ").replace("_", " ").title()
