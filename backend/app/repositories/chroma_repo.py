"""Persistent ChromaDB repository for section-aware document chunks."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import chromadb

from app.exceptions import ExternalServiceError


@dataclass(frozen=True)
class DocumentChunk:
    """Section-aware document chunk with retrieval metadata."""

    chunk_id: str
    doc_id: str
    doc_type: str
    job_index: int | None
    doc_label: str
    section: str
    text: str

    def to_metadata(self) -> dict[str, str | int]:
        meta: dict[str, str | int] = {
            "doc_id": self.doc_id,
            "doc_type": self.doc_type,
            "doc_label": self.doc_label,
            "section": self.section,
            "chunk_id": self.chunk_id,
        }
        if self.job_index is not None:
            meta["job_index"] = self.job_index
        return meta


@dataclass(frozen=True)
class RetrievedChunk:
    """Chunk returned from vector similarity search."""

    chunk_id: str
    doc_id: str
    doc_type: str
    doc_label: str
    section: str
    text: str
    similarity_score: float


class ChromaRepository:
    """Persistent vector store wrapper around ChromaDB."""

    COLLECTION_NAME = "career_documents"

    def __init__(self, chroma_path: str) -> None:
        self._chroma_path = chroma_path
        Path(chroma_path).mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=chroma_path)
        self._collection = self._client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def health_check(self) -> tuple[bool, str]:
        """Verify ChromaDB collection responsiveness."""
        try:
            count = self._collection.count()
            return True, f"ChromaDB ready ({count} chunks)"
        except Exception as exc:
            return False, f"ChromaDB error: {exc}"

    def upsert_chunks(self, chunks: list[DocumentChunk], embeddings: list[list[float]]) -> None:
        """Upsert chunk texts, embeddings, and metadata into ChromaDB."""
        if not chunks:
            return
        if len(chunks) != len(embeddings):
            raise ExternalServiceError("Chunk count does not match embedding count.")

        try:
            self._collection.upsert(
                ids=[c.chunk_id for c in chunks],
                documents=[c.text for c in chunks],
                embeddings=embeddings,
                metadatas=[c.to_metadata() for c in chunks],
            )
        except Exception as exc:
            raise ExternalServiceError(f"Failed to upsert chunks into ChromaDB: {exc}") from exc

    def delete_by_doc_id(self, doc_id: str) -> None:
        """Remove all vector chunks belonging to doc_id."""
        try:
            self._collection.delete(where={"doc_id": doc_id})
        except Exception as exc:
            raise ExternalServiceError(f"Failed to delete chunks from ChromaDB: {exc}") from exc

    def query(
        self,
        query_embedding: list[float],
        top_k: int = 8,
        where: dict[str, Any] | None = None,
    ) -> list[RetrievedChunk]:
        """Query top-K chunks ordered by cosine similarity descending."""
        try:
            total_count = self._collection.count()
            if total_count == 0:
                return []
            n_results = min(top_k, total_count)
            kwargs: dict[str, Any] = {
                "query_embeddings": [query_embedding],
                "n_results": n_results,
                "include": ["documents", "metadatas", "distances"],
            }
            if where:
                kwargs["where"] = where

            raw = self._collection.query(**kwargs)
        except Exception as exc:
            raise ExternalServiceError(f"ChromaDB retrieval failed: {exc}") from exc

        ids = (raw.get("ids") or [[]])[0]
        docs = (raw.get("documents") or [[]])[0]
        metas = (raw.get("metadatas") or [[]])[0]
        distances = (raw.get("distances") or [[]])[0]

        results: list[RetrievedChunk] = []
        for idx, chunk_id in enumerate(ids):
            meta = metas[idx] or {}
            distance = float(distances[idx]) if idx < len(distances) else 1.0
            similarity = round(max(0.0, min(1.0, 1.0 - distance)), 4)
            results.append(
                RetrievedChunk(
                    chunk_id=str(chunk_id),
                    doc_id=str(meta.get("doc_id", "")),
                    doc_type=str(meta.get("doc_type", "")),
                    doc_label=str(meta.get("doc_label", "")),
                    section=str(meta.get("section", "General")),
                    text=str(docs[idx]) if idx < len(docs) else "",
                    similarity_score=similarity,
                )
            )
        return results

