from typing import Callable

from .store import EmbeddingStore


class KnowledgeBaseAgent:
    """
    An agent that answers questions using a vector knowledge base.

    Retrieval-augmented generation (RAG) pattern:
        1. Retrieve top-k relevant chunks from the store.
        2. Build a prompt with the chunks as context.
        3. Call the LLM to generate an answer.
    """

    def __init__(self, store: EmbeddingStore, llm_fn: Callable[[str], str]) -> None:
        self.store = store
        self.llm_fn = llm_fn

    def answer(self, question: str, top_k: int = 3) -> str:
        results = self.store.search(question, top_k=top_k)
        if not results:
            return "Không tìm thấy ngữ cảnh phù hợp trong cơ sở tri thức."

        context_parts = []
        for index, result in enumerate(results, start=1):
            metadata = result.get("metadata", {})
            source = metadata.get("source_url") or metadata.get("source") or "không rõ nguồn"
            doc_id = metadata.get("doc_id", result.get("id", "không rõ"))
            context_parts.append(
                f"[{index}] doc_id={doc_id}; source={source}\n{result['content']}"
            )

        prompt = (
            "Chỉ trả lời dựa trên ngữ cảnh được cung cấp. "
            "Nếu ngữ cảnh không đủ, hãy nói rõ rằng chưa đủ thông tin. "
            "Khi có thể, hãy dẫn số đoạn [1], [2], ... dùng làm căn cứ.\n\n"
            "Context:\n"
            + "\n\n".join(context_parts)
            + f"\n\nQuestion: {question}\nAnswer:"
        )
        return self.llm_fn(prompt)
