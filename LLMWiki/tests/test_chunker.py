from pathlib import Path

from llmwiki.domain import Document
from llmwiki.indexing.chunker import chunk_document


def test_chunk_document_preserves_source_and_title() -> None:
    document = Document(
        source_path=Path("content/source/release.md"),
        title="Release Notes",
        text="# Release Notes\n\nFirst section.\n\nSecond section with more details.",
    )

    chunks = chunk_document(document, chunk_chars=40, chunk_overlap=5)

    assert len(chunks) >= 2
    assert chunks[0].document_title == "Release Notes"
    assert chunks[0].source_path == Path("content/source/release.md")
    assert chunks[0].content_hash
