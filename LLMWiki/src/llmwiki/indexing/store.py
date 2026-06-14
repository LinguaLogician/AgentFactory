from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np

from llmwiki.domain import Chunk, SearchResult


class VectorStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()

    def reset(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM chunks")
            conn.execute("DELETE FROM store_metadata")
            conn.commit()

    def upsert_chunks(self, chunks: list[Chunk], embeddings: list[list[float]]) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("Chunk count and embedding count differ.")

        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO chunks (
                    id, source_path, document_title, chunk_index, content_hash, text,
                    metadata_json, embedding_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    source_path=excluded.source_path,
                    document_title=excluded.document_title,
                    chunk_index=excluded.chunk_index,
                    content_hash=excluded.content_hash,
                    text=excluded.text,
                    metadata_json=excluded.metadata_json,
                    embedding_json=excluded.embedding_json
                """,
                [
                    (
                        chunk.id,
                        chunk.source_path.as_posix(),
                        chunk.document_title,
                        chunk.chunk_index,
                        chunk.content_hash,
                        chunk.text,
                        json.dumps(chunk.metadata, ensure_ascii=False),
                        json.dumps(vector),
                    )
                    for chunk, vector in zip(chunks, embeddings)
                ],
            )
            conn.commit()

    def search(self, query_embedding: list[float], top_k: int) -> list[SearchResult]:
        query = np.array(query_embedding, dtype=np.float32)
        results: list[SearchResult] = []
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, source_path, document_title, chunk_index, content_hash,
                       text, metadata_json, embedding_json
                FROM chunks
                """
            ).fetchall()

        for row in rows:
            vector = np.array(json.loads(row["embedding_json"]), dtype=np.float32)
            score = _cosine_similarity(query, vector)
            chunk = Chunk(
                id=row["id"],
                source_path=Path(row["source_path"]),
                document_title=row["document_title"],
                chunk_index=row["chunk_index"],
                content_hash=row["content_hash"],
                text=row["text"],
                metadata=json.loads(row["metadata_json"] or "{}"),
            )
            results.append(SearchResult(chunk=chunk, score=score))

        return sorted(results, key=lambda item: item.score, reverse=True)[:top_k]

    def count_chunks(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS total FROM chunks").fetchone()
        return int(row["total"])

    def list_sources(self) -> list[tuple[str, int]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT source_path, COUNT(*) AS chunk_count
                FROM chunks
                GROUP BY source_path
                ORDER BY source_path
                """
            ).fetchall()
        return [(row["source_path"], int(row["chunk_count"])) for row in rows]

    def _ensure_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS chunks (
                    id TEXT PRIMARY KEY,
                    source_path TEXT NOT NULL,
                    document_title TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    content_hash TEXT NOT NULL,
                    text TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    embedding_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS store_metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn


def _cosine_similarity(left: np.ndarray, right: np.ndarray) -> float:
    denominator = float(np.linalg.norm(left) * np.linalg.norm(right))
    if denominator == 0:
        return 0.0
    return float(np.dot(left, right) / denominator)
