from pathlib import Path

from llmwiki.domain import Chunk
from llmwiki.indexing.store import VectorStore


def test_vector_store_returns_nearest_chunk(tmp_path: Path) -> None:
    store = VectorStore(tmp_path / "index.sqlite3")
    chunks = [
        Chunk(
            id="one",
            document_title="One",
            source_path=Path("one.md"),
            text="alpha",
            chunk_index=0,
            content_hash="hash-one",
        ),
        Chunk(
            id="two",
            document_title="Two",
            source_path=Path("two.md"),
            text="beta",
            chunk_index=0,
            content_hash="hash-two",
        ),
    ]

    store.upsert_chunks(chunks, [[1.0, 0.0], [0.0, 1.0]])
    results = store.search([0.9, 0.1], top_k=1)

    assert results[0].chunk.id == "one"
    assert results[0].score > 0.9
