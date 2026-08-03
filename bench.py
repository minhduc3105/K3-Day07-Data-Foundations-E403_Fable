"""Benchmark retrieval strategy cá nhân của Trần Huy Hoàng.

Chạy từ thư mục gốc:
    .venv\Scripts\python.exe bench.py

Script dùng cùng corpus và 5 query cố định, chỉ thay strategy chunking bằng
HeadingSectionChunker. Kết quả đầy đủ được ghi vào report/benchmark_results.json.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from ingest import build_knowledge_base, load_documents
from src import (
    ChunkingStrategyComparator,
    LocalEmbedder,
    RecursiveChunker,
    _mock_embed,
)


DATA_DIR = Path("data/uet_summer_2025_2026")
OUTPUT_PATH = Path("report/benchmark_results.json")


class HeadingSectionChunker:
    """Tách theo heading Markdown, rồi recursive-split section quá dài.

    Tiêu đề được gắn lại vào từng mảnh con để các mảnh sau không mất ngữ cảnh.
    """

    def __init__(self, chunk_size: int = 500) -> None:
        self.chunk_size = max(80, chunk_size)

    def chunk(self, text: str) -> list[str]:
        if not text.strip():
            return []

        matches = list(re.finditer(r"(?m)^(#{1,6}\s+.+)$", text))
        if not matches:
            return RecursiveChunker(chunk_size=self.chunk_size).chunk(text)

        chunks: list[str] = []
        prefix = text[: matches[0].start()].strip()
        if prefix:
            chunks.extend(RecursiveChunker(chunk_size=self.chunk_size).chunk(prefix))

        for index, match in enumerate(matches):
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            section = text[match.start() : end].strip()
            heading = match.group(1).strip()
            body = section[len(match.group(1)) :].strip()

            # A heading without body is useful as structure, not as a retrieval
            # record.  Keeping it would let a topic-only chunk occupy top-k
            # without carrying any evidence for the answer.
            if not body:
                continue

            if len(section) <= self.chunk_size:
                chunks.append(section)
                continue

            available = max(40, self.chunk_size - len(heading) - 2)
            body_parts = RecursiveChunker(chunk_size=available).chunk(body)
            chunks.extend(f"{heading}\n\n{part}" for part in body_parts if part.strip())

        return chunks


BENCHMARKS = [
    {
        "id": 1,
        "query": "Sinh viên thực hiện khảo sát nhu cầu học kỳ phụ trên StudentHub theo các bước nào và hạn cuối là khi nào?",
        "gold_answer": (
            "Đăng nhập StudentHub, chọn Thông tin đào tạo → Tư vấn học vụ, kéo thả "
            "học phần vào mục Học kỳ phụ 2025-2026; thực hiện từ 14h00 ngày "
            "15/05/2026 đến hết 21/05/2026."
        ),
        "gold_doc_id": "uet-summer-course-demand-survey-2025-2026",
        "evidence": "Thông tin đào tạo → Tư vấn học vụ",
        "metadata_filter": None,
    },
    {
        "id": 2,
        "query": "Đợt học ghép GDQPAN nào trong học kỳ phụ có bao gồm GDTC và thời gian học ra sao?",
        "gold_answer": (
            "Hai đợt có GDTC là Trường ĐH Khoa học Tự nhiên từ 13/07/2026 đến "
            "23/08/2026 và Trường ĐH Việt Nhật từ 20/07/2026 đến 30/08/2026."
        ),
        "gold_doc_id": "uet-summer-prerequisite-courses-2025-2026",
        "evidence": "13/07/2026 - 23/08/2026",
        "metadata_filter": None,
    },
    {
        "id": 3,
        "query": "Những lớp học phần nào bị hủy trong học kỳ phụ 2025-2026 và sinh viên phải đăng ký bổ sung trước ngày nào?",
        "gold_answer": (
            "Bốn lớp bị hủy: Đại số 4 mã MAT1093 lớp 82 và 83; Kết cấu bê tông "
            "cốt thép mã CTE3052 lớp 80; Tư duy tính toán mã UET.COM1050 lớp 80. "
            "Sinh viên gửi email đăng ký bổ sung trước ngày 06/07/2026."
        ),
        "gold_doc_id": "uet-summer-registration-results-2025-2026",
        "evidence": "Ấn định danh sách gồm có 04 lớp",
        "metadata_filter": None,
    },
    {
        "id": 4,
        "query": "Kỳ thi VNU-TESTS tháng 7/2026 tổ chức ngày nào và thời hạn nộp hồ sơ trực tuyến là bao giờ?",
        "gold_answer": (
            "Ngày thi là 25/07/2026; thời hạn nộp hồ sơ và lệ phí trực tuyến từ "
            "02/07/2026 đến 07/07/2026."
        ),
        "gold_doc_id": "vnu-tests-july-2026",
        "evidence": "Ngày thi: 25/7/2026",
        "metadata_filter": None,
    },
    {
        "id": 5,
        "query": "Tôi cần phản hồi về việc học hoặc đăng ký học kỳ phụ thì liên hệ ở đâu?",
        "gold_answer": (
            "Sinh viên liên hệ Phòng Đào tạo tại phòng 107-G2, số 024.3202.6858, "
            "email daotao_dhcn@vnu.edu.vn."
        ),
        "gold_doc_id": "uet-summer-course-demand-survey-2025-2026",
        "evidence": "Phòng Đào tạo: 107-G2",
        "metadata_filter": {"audience": "student"},
    },
]


def extractive_llm(prompt: str) -> str:
    """Fallback không sinh fact: trả nguyên bằng chứng top-1 kèm citation."""
    match = re.search(
        r"\[1\][^\n]*\n(.*?)(?=\n\n\[2\]|\n\nQuestion:)",
        prompt,
        flags=re.DOTALL,
    )
    if not match:
        return "Ngữ cảnh truy xuất chưa đủ để trả lời."
    evidence = re.sub(r"\s+", " ", match.group(1)).strip()
    return f"Bằng chứng [1]: {evidence[:1000]}"


def answer_from_results(question: str, results: list[dict]) -> str:
    """Tạo câu trả lời extractive từ đúng tập top-k đã lọc hoặc chưa lọc."""
    if not results:
        return "Không tìm thấy ngữ cảnh phù hợp trong cơ sở tri thức."
    context = []
    for index, result in enumerate(results, start=1):
        metadata = result["metadata"]
        context.append(
            f"[{index}] doc_id={metadata.get('doc_id')}; "
            f"source={metadata.get('source_url', 'không rõ nguồn')}\n{result['content']}"
        )
    prompt = (
        "Chỉ dùng context; nói rõ khi context không đủ.\n\nContext:\n"
        + "\n\n".join(context)
        + f"\n\nQuestion: {question}\nAnswer:"
    )
    return extractive_llm(prompt)


def choose_embedder():
    try:
        embedder = LocalEmbedder()
        return embedder, embedder._backend_name
    except Exception as exc:  # pragma: no cover - phụ thuộc môi trường/mạng
        return _mock_embed, f"mock fallback ({type(exc).__name__}: {exc})"


def baseline_stats() -> dict:
    comparator = ChunkingStrategyComparator()
    baseline: dict = {}
    for doc in load_documents(DATA_DIR)[:3]:
        compared = comparator.compare(doc.content, chunk_size=500)
        baseline[doc.id] = {
            name: {"count": stats["count"], "avg_length": round(stats["avg_length"], 2)}
            for name, stats in compared.items()
        }
    return baseline


def serialize_results(results: list[dict]) -> list[dict]:
    return [
        {
            "rank": rank,
            "score": round(float(result["score"]), 6),
            "doc_id": result["metadata"].get("doc_id"),
            "chunk_index": result["metadata"].get("chunk_index"),
            "content": result["content"],
        }
        for rank, result in enumerate(results, start=1)
    ]


def main() -> int:
    embedder, backend = choose_embedder()
    chunker = HeadingSectionChunker(chunk_size=500)
    store = build_knowledge_base(DATA_DIR, embedding_fn=embedder, chunker=chunker)

    runs = []
    for benchmark in BENCHMARKS:
        query = benchmark["query"]
        metadata_filter = benchmark["metadata_filter"]
        unfiltered = store.search(query, top_k=3)
        filtered = (
            store.search_with_filter(query, top_k=3, metadata_filter=metadata_filter)
            if metadata_filter
            else unfiltered
        )
        active = filtered if metadata_filter else unfiltered
        evidence_found = any(benchmark["evidence"] in item["content"] for item in active)
        gold_doc_found = any(
            item["metadata"].get("doc_id") == benchmark["gold_doc_id"] for item in active
        )

        agent_answer = answer_from_results(query, active)
        runs.append(
            {
                **benchmark,
                "evidence_found_in_top3": evidence_found,
                "gold_doc_found_in_top3": gold_doc_found,
                "agent_answer": agent_answer,
                "filter_changed_ranking": (
                    [item["id"] for item in filtered] != [item["id"] for item in unfiltered]
                ),
                "top3": serialize_results(active),
                "unfiltered_top3": serialize_results(unfiltered),
            }
        )

    output = {
        "student": "Trần Huy Hoàng - 2A202601709",
        "group": "Fable",
        "date": "2026-08-03",
        "strategy": "HeadingSectionChunker(chunk_size=500) + Recursive fallback",
        "embedding_backend": backend,
        "corpus": str(DATA_DIR),
        "collection_size": store.get_collection_size(),
        "baseline": baseline_stats(),
        "benchmarks": runs,
        "summary": {
            "evidence_in_top3": sum(run["evidence_found_in_top3"] for run in runs),
            "gold_doc_in_top3": sum(run["gold_doc_found_in_top3"] for run in runs),
            "total": len(runs),
        },
    }
    OUTPUT_PATH.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Embedding backend: {backend}")
    print(f"Strategy: {output['strategy']}")
    print(f"Chunks loaded: {output['collection_size']}")
    for run in runs:
        top1 = run["top3"][0] if run["top3"] else {}
        print(
            f"Q{run['id']}: evidence={run['evidence_found_in_top3']} "
            f"top1={top1.get('doc_id')} score={top1.get('score')}"
        )
    print(f"Evidence in top-3: {output['summary']['evidence_in_top3']}/5")
    print(f"Wrote {OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
