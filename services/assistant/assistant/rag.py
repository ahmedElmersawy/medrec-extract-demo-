"""Page search, shared by the endpoints and the team test page: cut and embed a document's pages, embed a
question. Stores nothing; the caller (the backend) keeps the chunks with the user_id on every row."""

from __future__ import annotations

import time

from assistant import logs
from assistant.config import Settings
from assistant.embed import Embedder, Kind
from assistant.errors import ServiceError
from assistant.pages import chunk_page
from assistant.schemas import Chunk, EmbeddingInfo, IndexPagesRequest, IndexPagesResponse
from medrec.deid import mask_text


def info(e: Embedder) -> EmbeddingInfo:
    return EmbeddingInfo(provider=e.name, model=e.model, dims=e.dims)


def _embed(embedder: Embedder, texts: list[str], kind: Kind, rid: str) -> list[list[float]]:
    try:
        return embedder.embed(texts, kind)
    except Exception as e:
        logs.event("error", request_id=rid, error_code="embedding_failed", reason=type(e).__name__)
        raise ServiceError("embedding_failed", "The embedding provider failed; nothing was indexed. Retry later.") \
            from e


def index_document(body: IndexPagesRequest, settings: Settings, embedder: Embedder, rid: str) -> IndexPagesResponse:
    """Chunks of every page (a chunk never spans two pages) with their vectors. The embedding is made from the
    chunk with names and ID numbers masked; the chunk text is returned unchanged for the backend to store."""
    t0 = time.perf_counter()
    warnings: list[str] = []
    pieces = [c for pg in body.pages for c in chunk_page(pg.page, pg.text, settings.chunk_chars)]
    if any(not pg.text.strip() for pg in body.pages):
        warnings.append("empty_pages")
    if len(pieces) > settings.max_chunks:
        pieces = pieces[: settings.max_chunks]
        warnings.append("too_many_chunks")
    masked = [mask_text(c.text) for c in pieces]
    vecs = _embed(embedder, [m for m, _ in masked], "document", rid) if pieces else []
    chunks = [Chunk(chunk_id=f"{body.document_id}:p{c.page}:{c.n}", user_id=body.user_id,
                    document_id=body.document_id, page=c.page, n=c.n, date=body.date, title=body.title, text=c.text,
                    embedding=v) for c, v in zip(pieces, vecs, strict=True)]
    logs.event("indexed", request_id=rid, provider=embedder.name, model=embedder.model, n_pages=len(body.pages),
               n_chunks=len(chunks), n_masked=sum(k for _, k in masked),
               duration_ms=round((time.perf_counter() - t0) * 1000))
    return IndexPagesResponse(request_id=rid, user_id=body.user_id, document_id=body.document_id,
                              embedding=info(embedder), chunks=chunks, warnings=warnings)


def embed_question(question: str, embedder: Embedder, rid: str) -> list[float]:
    masked, n = mask_text(question)
    vec = _embed(embedder, [masked], "query", rid)[0]
    logs.event("embedded", request_id=rid, provider=embedder.name, model=embedder.model, n_masked=n)
    return vec
