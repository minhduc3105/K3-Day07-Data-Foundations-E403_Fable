from __future__ import annotations

from typing import Any, Callable

from .chunking import _dot
from .embeddings import _mock_embed
from .models import Document


class EmbeddingStore:
    """
    A vector store for text chunks.

    Tries to use ChromaDB if available; falls back to an in-memory store.
    The embedding_fn parameter allows injection of mock embeddings for tests.
    """

    def __init__(
        self,
        collection_name: str = "documents",
        embedding_fn: Callable[[str], list[float]] | None = None,
    ) -> None:
        self._embedding_fn = embedding_fn or _mock_embed
        self._collection_name = collection_name
        self._use_chroma = False
        self._store: list[dict[str, Any]] = []
        self._collection = None
        self._next_index = 0
        self._chroma_ids: dict[str, str] = {}

        try:
            import chromadb

            client = chromadb.Client()
            self._collection = client.create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            self._use_chroma = True
        except Exception:
            self._use_chroma = False
            self._collection = None

    def _make_record(self, doc: Document) -> dict[str, Any]:
        return {
            "id": doc.id,
            "content": doc.content,
            "metadata": dict(doc.metadata) if doc.metadata is not None else {},
            "embedding": self._embedding_fn(doc.content),
        }

    def _search_records(self, query: str, records: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        query_embedding = self._embedding_fn(query)
        scored: list[tuple[float, dict[str, Any]]] = []
        for record in records:
            similarity = _dot(query_embedding, record["embedding"])
            scored.append((similarity, record))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            {
                "id": record["id"],
                "content": record["content"],
                "metadata": record["metadata"],
                "score": score,
            }
            for score, record in scored[:top_k]
        ]

    def add_documents(self, docs: list[Document]) -> None:
        if self._use_chroma:
            try:
                ids = [doc.id for doc in docs]
                documents = [doc.content for doc in docs]
                embeddings = [self._embedding_fn(doc.content) for doc in docs]
                self._collection.add(ids=ids, documents=documents, embeddings=embeddings)
                return
            except Exception:
                self._use_chroma = False

        for doc in docs:
            record = self._make_record(doc)
            self._store.append(record)
            self._next_index += 1

    def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        if self._use_chroma:
            try:
                results = self._collection.query(query_texts=[query], n_results=top_k)
                return [
                    {
                        "id": r["id"],
                        "content": r["document"],
                        "metadata": r.get("metadata", {}),
                        "score": float(r.get("distance", 0.0)),
                    }
                    for r in results["results"][0]["documents"]
                ]
            except Exception:
                self._use_chroma = False

        return self._search_records(query, self._store, top_k)

    def get_collection_size(self) -> int:
        if self._use_chroma and self._collection is not None:
            try:
                return self._collection.count()
            except Exception:
                self._use_chroma = False
        return len(self._store)

    def search_with_filter(self, query: str, top_k: int = 3, metadata_filter: dict = None) -> list[dict]:
        if metadata_filter is None:
            return self.search(query, top_k=top_k)

        filtered = [record for record in self._store if all(record["metadata"].get(key) == value for key, value in metadata_filter.items())]
        return self._search_records(query, filtered, top_k)

    def delete_document(self, doc_id: str) -> bool:
        initial_len = len(self._store)
        self._store = [record for record in self._store if record.get("id") != doc_id]
        return len(self._store) < initial_len
