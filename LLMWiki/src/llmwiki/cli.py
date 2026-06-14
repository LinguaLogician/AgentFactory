from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer

from llmwiki.config import ConfigError, Settings, load_settings
from llmwiki.generation import Answerer, WikiBuilder
from llmwiki.indexing import VectorStore, chunk_documents
from llmwiki.ingestion import load_documents
from llmwiki.llm import LLMClient
from llmwiki.retrieval import Retriever
from llmwiki.utils.formatting import relative_to_root


app = typer.Typer(help="Build and query an LLM-backed Wiki from local source material.")


@app.command("index")
def index_sources(
    reset: bool = typer.Option(True, help="Clear existing vectors before indexing."),
) -> None:
    """Read source files, call the embedding model, and store vectors locally."""
    settings = _load_settings(require_api_key=True)
    documents = load_documents(settings.source_dir)
    if not documents:
        typer.echo(f"No source files found in {relative_to_root(settings.source_dir, settings.project_root)}.")
        raise typer.Exit(code=1)

    chunks = chunk_documents(documents, settings.chunk_chars, settings.chunk_overlap)
    if not chunks:
        typer.echo("No text chunks were produced from the source files.")
        raise typer.Exit(code=1)

    store = VectorStore(settings.storage_path)
    if reset:
        store.reset()
    client = LLMClient(settings)
    embeddings = client.embed_texts([chunk.text for chunk in chunks])
    store.upsert_chunks(chunks, embeddings)
    typer.echo(f"Indexed {len(chunks)} chunks from {len(documents)} source files.")


@app.command("ask")
def ask(
    question: str = typer.Argument(..., help="Question to answer from the indexed Wiki sources."),
    top_k: Optional[int] = typer.Option(None, "--top-k", help="Number of chunks to retrieve."),
) -> None:
    """Answer a question using retrieval and the configured chat model."""
    settings = _load_settings(require_api_key=True)
    client = _client(settings)
    answerer = Answerer(client, _retriever(settings, client))
    typer.echo(answerer.answer(question, top_k=top_k))


@app.command("write")
def write_article(
    topic: str = typer.Argument(..., help="Wiki article topic."),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output Markdown filename."),
    top_k: Optional[int] = typer.Option(None, "--top-k", help="Number of chunks to retrieve."),
) -> None:
    """Generate a Markdown Wiki article from retrieved sources."""
    settings = _load_settings(require_api_key=True)
    client = _client(settings)
    builder = WikiBuilder(client, _retriever(settings, client), settings.output_dir)
    output_path = builder.build_article(topic, output, top_k=top_k)
    typer.echo(f"Wrote {relative_to_root(output_path, settings.project_root)}")


@app.command("sources")
def list_sources() -> None:
    """Show source files currently stored in the local vector index."""
    settings = _load_settings(require_api_key=False)
    store = VectorStore(settings.storage_path)
    rows = store.list_sources()
    if not rows:
        typer.echo("Index is empty. Run llmwiki index first.")
        return
    for source_path, chunk_count in rows:
        typer.echo(f"{source_path}  chunks={chunk_count}")


@app.command("config")
def show_config() -> None:
    """Print effective non-secret configuration."""
    settings = _load_settings(require_api_key=False)
    rows = {
        "base_url": settings.base_url,
        "chat_model": settings.chat_model,
        "embedding_model": settings.embedding_model,
        "source_dir": relative_to_root(settings.source_dir, settings.project_root),
        "storage_path": relative_to_root(settings.storage_path, settings.project_root),
        "output_dir": relative_to_root(settings.output_dir, settings.project_root),
        "chunk_chars": str(settings.chunk_chars),
        "chunk_overlap": str(settings.chunk_overlap),
        "retrieval_top_k": str(settings.retrieval_top_k),
        "embedding_batch_size": str(settings.embedding_batch_size),
    }
    for key, value in rows.items():
        typer.echo(f"{key}: {value}")


def _client(settings: Settings) -> LLMClient:
    return LLMClient(settings)


def _retriever(settings: Settings, client: LLMClient) -> Retriever:
    return Retriever(client, VectorStore(settings.storage_path), settings.retrieval_top_k)


def _load_settings(require_api_key: bool) -> Settings:
    try:
        return load_settings(require_api_key=require_api_key)
    except ConfigError as exc:
        typer.echo(f"Configuration error: {exc}", err=True)
        raise typer.Exit(code=2) from exc
