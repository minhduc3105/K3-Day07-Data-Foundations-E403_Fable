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
        metadata = dict(doc.metadata)
        # Raw documents in the unit tests do not include doc_id, whereas
        # chunked documents created by ingest.py do.  Normalising here makes
        # deletion and metadata filtering work in both cases.
        metadata.setdefault("doc_id", doc.id)
        return {
            "id": doc.id,
            "content": doc.content,
            "metadata": metadata,
            "embedding": self._embedding_fn(doc.content),
        }

    def _search_records(self, query: str, records: list[dict[str, Any]], top_k: int) -> list[dict[str, Any]]:
        if top_k <= 0:
            return []
        query_embedding = self._embedding_fn(query)
        results = [
            {
                "id": record["id"],
                "content": record["content"],
                "metadata": dict(record["metadata"]),
                "score": _dot(query_embedding, record["embedding"]),
            }
            for record in records
        ]
        return sorted(results, key=lambda result: result["score"], reverse=True)[:top_k]

    def add_documents(self, docs: list[Document]) -> None:
        """
        Embed each document's content and store it.

        For ChromaDB: use collection.add(ids=[...], documents=[...], embeddings=[...])
        For in-memory: append dicts to self._store
        """
        if not docs:
            return
        records = [self._make_record(doc) for doc in docs]
        if self._use_chroma and self._collection is not None:
            chroma_ids = []
            for record in records:
                chroma_id = f"{self._collection_name}-{self._next_index}"
                self._next_index += 1
                self._chroma_ids[chroma_id] = record["id"]
                chroma_ids.append(chroma_id)
            self._collection.add(
                ids=chroma_ids,
                documents=[record["content"] for record in records],
                metadatas=[record["metadata"] for record in records],
                embeddings=[record["embedding"] for record in records],
            )
            return
        self._store.extend(records)

    def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """
        Find the top_k most similar documents to query.

        For in-memory: compute dot product of query embedding vs all stored embeddings.
        """
        if self._use_chroma and self._collection is not None:
            return self._search_chroma(query, top_k)
        return self._search_records(query, self._store, top_k)

    def get_collection_size(self) -> int:
        """Return the total number of stored chunks."""
        if self._use_chroma and self._collection is not None:
            return self._collection.count()
        return len(self._store)

    def search_with_filter(self, query: str, top_k: int = 3, metadata_filter: dict = None) -> list[dict]:
        """
        Search with optional metadata pre-filtering.

        First filter stored chunks by metadata_filter, then run similarity search.
        """
        if not metadata_filter:
            return self.search(query, top_k)
        if self._use_chroma and self._collection is not None:
            return self._search_chroma(query, top_k, metadata_filter)
        records = [
            record
            for record in self._store
            if all(record["metadata"].get(key) == value for key, value in metadata_filter.items())
        ]
        return self._search_records(query, records, top_k)

    def delete_document(self, doc_id: str) -> bool:
        """
        Remove all chunks belonging to a document.

        Returns True if any chunks were removed, False otherwise.
        """
        if self._use_chroma and self._collection is not None:
            matches = self._collection.get(where={"doc_id": doc_id}, include=[])
            ids = matches.get("ids", [])
            if not ids:
                return False
            self._collection.delete(ids=ids)
            for chroma_id in ids:
                self._chroma_ids.pop(chroma_id, None)
            return True

        before = len(self._store)
        self._store = [
            record for record in self._store if record["metadata"].get("doc_id") != doc_id
        ]
        return len(self._store) != before

    def _search_chroma(
        self, query: str, top_k: int, metadata_filter: dict | None = None
    ) -> list[dict[str, Any]]:
        """Run a Chroma query and normalise its response to the public API."""
        if top_k <= 0 or self._collection is None:
            return []
        candidate_count = self._collection.count() if not metadata_filter else len(
            self._collection.get(where=metadata_filter, include=[]).get("ids", [])
        )
        if candidate_count == 0:
            return []
        response = self._collection.query(
            query_embeddings=[self._embedding_fn(query)],
            n_results=min(top_k, candidate_count),
            where=metadata_filter,
            include=["documents", "metadatas", "distances"],
        )
        ids = response.get("ids", [[]])[0]
        documents = response.get("documents", [[]])[0]
        metadatas = response.get("metadatas", [[]])[0]
        distances = response.get("distances", [[]])[0]
        return [
            {
                "id": self._chroma_ids.get(chroma_id, metadata.get("doc_id", chroma_id)),
                "content": content,
                "metadata": metadata or {},
                "score": 1.0 - distance,
            }
            for chroma_id, content, metadata, distance in zip(ids, documents, metadatas, distances)
        ]
