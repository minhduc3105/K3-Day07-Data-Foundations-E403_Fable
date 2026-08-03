<<<<<<< HEAD
from __future__ import annotations

import json
import hashlib
import math
import os
import re
from pathlib import Path

from ingest import build_knowledge_base
from main import _select_embedder
from src import FixedSizeChunker, KnowledgeBaseAgent, RecursiveChunker, SentenceChunker


DATA_DIR = Path(os.getenv("BENCH_DATA_DIR", "data/multi_university_regulations"))
TOP_K = 3


class LexicalHashEmbedder:
    """Dependency-free lexical vectors for meaningful offline retrieval."""

    def __init__(self, dim: int = 2048) -> None:
        self.dim = dim
        self._backend_name = f"lexical hashing ({dim} dimensions)"

    def __call__(self, text: str) -> list[float]:
        tokens = re.findall(r"\w+", text.lower(), flags=re.UNICODE)
        features = tokens + [f"{left}_{right}" for left, right in zip(tokens, tokens[1:])]
        vector = [0.0] * self.dim
        for feature in features:
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
            vector[int.from_bytes(digest, "big") % self.dim] += 1.0
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


class HeadingRecursiveChunker:
    """Keep Markdown sections intact, then recursively split oversized sections."""

    def __init__(self, chunk_size: int = 500) -> None:
        self.chunk_size = chunk_size

    def chunk(self, text: str) -> list[str]:
        sections = [part.strip() for part in re.split(r"(?m)(?=^#{1,6} )", text) if part.strip()]
        chunks: list[str] = []
        for section in sections:
            lines = section.splitlines()
            heading = lines[0] if lines and lines[0].startswith("#") else ""
            body = "\n".join(lines[1:]).strip() if heading else section
            if heading and not body:
                continue
=======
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

>>>>>>> 9150ea9ab933401f9dc757e76f35b2fa7fc486fd
            if len(section) <= self.chunk_size:
                chunks.append(section)
                continue

<<<<<<< HEAD
            body_limit = max(1, self.chunk_size - len(heading) - 1)
            pieces = RecursiveChunker(chunk_size=body_limit).chunk(body)
            chunks.extend(
                f"{heading}\n{piece}".strip() if heading else piece
                for piece in pieces
            )
=======
            available = max(40, self.chunk_size - len(heading) - 2)
            body_parts = RecursiveChunker(chunk_size=available).chunk(body)
            chunks.extend(f"{heading}\n\n{part}" for part in body_parts if part.strip())

>>>>>>> 9150ea9ab933401f9dc757e76f35b2fa7fc486fd
        return chunks


BENCHMARKS = [
    {
<<<<<<< HEAD
        "query": (
            "At York St John University, what may happen if a student fails to engage with Finance "
            "or follow an agreed payment plan?"
        ),
        "gold_answer": (
            "YSJU may remove learning-material access, suspend or withdraw the student, refuse "
            "re-enrolment, exclude the student from graduation, withhold records, and refer unpaid "
            "debt for external collection."
        ),
        "expected_doc_id": "ysju-student-financial-regulations",
        "required_phrase": "failure to engage with finance",
        "metadata_filter": None,
    },
    {
        "query": "What is the 2026 NWU registration fee, and can it be paid in monthly instalments?",
        "gold_answer": (
            "The NWU registration fee is R2,525. It is non-refundable and cannot be paid in monthly instalments."
        ),
        "expected_doc_id": "nwu-fees-financial-rules",
        "required_phrase": "registration fee is r2,525",
        "metadata_filter": None,
    },
    {
        "query": "Must VinUniversity first-year students live in the dormitory, and how do residents access rooms?",
        "gold_answer": (
            "All first-year students are required to live in the VinUni dormitory, and residents use their "
            "Student ID card to access their room."
        ),
        "expected_doc_id": "vinuni-undergraduate-student-guide",
        "required_phrase": "all first-year students are required to live",
        "metadata_filter": None,
    },
    {
        "query": "At VinUniversity, what must a student do when a planned absence is known in advance?",
        "gold_answer": (
            "The student must inform the instructor or teaching assistant in advance, provide complete "
            "justification, and seek permission."
        ),
        "expected_doc_id": "vinuni-undergraduate-academic-regulations",
        "required_phrase": "planned absence must be reported in advance",
        "metadata_filter": {"audience": "student", "institution": "vinuniversity"},
    },
    {
        "query": "What IELTS Academic score is required for full undergraduate admission at VinUniversity?",
        "gold_answer": "An overall IELTS Academic score of 6.5 with no individual band below 6.0 is required.",
        "expected_doc_id": "vinuni-english-admission-requirements",
        "required_phrase": "overall score of 6.5",
        "metadata_filter": None,
=======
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
>>>>>>> 9150ea9ab933401f9dc757e76f35b2fa7fc486fd
    },
]


<<<<<<< HEAD
class FilteredStoreView:
    def __init__(self, store, metadata_filter: dict | None) -> None:
        self.store = store
        self.metadata_filter = metadata_filter

    def search(self, query: str, top_k: int = 3):
        return self.store.search_with_filter(
            query,
            top_k=top_k,
            metadata_filter=self.metadata_filter,
        )


def extractive_llm(prompt: str) -> str:
    """Select context sentences with the largest question-token overlap."""
    context = prompt.split("Retrieved context:\n", 1)[-1].split("\n\nQuestion:", 1)[0]
    question = prompt.split("Question:", 1)[-1].split("\nAnswer:", 1)[0]
    stopwords = {"what", "when", "where", "which", "with", "that", "this", "from", "does", "have"}
    def terms(text: str) -> set[str]:
        return {
            token[:-1] if token.endswith("s") and len(token) > 4 else token
            for token in re.findall(r"[a-z0-9]+", text.lower())
            if len(token) > 3 and token not in stopwords
        }

    query_terms = terms(question)
    content_lines = [
        line.strip()
        for line in context.splitlines()
        if line.strip()
        and not re.match(r"^\[\d+\]\s+doc_id=", line.strip())
        and not line.lstrip().startswith("#")
    ]
    clean_context = " ".join(content_lines)
    sentences = [
        part.strip()
        for part in re.split(r"(?<=[.!?])\s+", clean_context)
        if part.strip()
    ]
    remaining = set(query_terms)
    useful: list[str] = []
    candidates = list(sentences)
    while candidates and remaining and len(useful) < 4:
        best = max(candidates, key=lambda sentence: len(remaining & terms(sentence)))
        covered = remaining & terms(best)
        if not covered:
            break
        useful.append(best)
        remaining -= covered
        candidates.remove(best)
    return " ".join(useful[:4]) if useful else "The retrieved context is insufficient."


def normalize(text: str) -> str:
    return " ".join(text.lower().split())


def result_is_relevant(result: dict, benchmark: dict) -> bool:
    return (
        result["metadata"].get("doc_id") == benchmark["expected_doc_id"]
        and normalize(benchmark["required_phrase"]) in normalize(result["content"])
    )


def public_result(result: dict, relevant: bool) -> dict:
    return {
        "id": result["id"],
        "score": round(float(result["score"]), 6),
        "metadata": result["metadata"],
        "content": result["content"],
        "relevant": relevant,
    }


def compare_strategies(embedder) -> list[dict]:
    """Run the fixed benchmark over the three baselines and this submission."""
    strategies = [
        ("FixedSizeChunker(500, overlap=50)", FixedSizeChunker(chunk_size=500, overlap=50)),
        ("SentenceChunker(3 sentences)", SentenceChunker(max_sentences_per_chunk=3)),
        ("RecursiveChunker(500)", RecursiveChunker(chunk_size=500)),
        ("HeadingRecursiveChunker(700)", HeadingRecursiveChunker(chunk_size=700)),
    ]
    comparison = []
    for name, strategy in strategies:
        strategy_store = build_knowledge_base(DATA_DIR, embedding_fn=embedder, chunker=strategy)
        ranks: list[int] = []
        for benchmark in BENCHMARKS:
            results = strategy_store.search_with_filter(
                benchmark["query"],
                top_k=TOP_K,
                metadata_filter=benchmark["metadata_filter"],
            )
            rank = next(
                (
                    index
                    for index, result in enumerate(results, start=1)
                    if result_is_relevant(result, benchmark)
                ),
                0,
            )
            ranks.append(rank)
        comparison.append(
            {
                "strategy": name,
                "stored_chunks": strategy_store.get_collection_size(),
                "top_3_hits": sum(rank > 0 for rank in ranks),
                "relevant_ranks": ranks,
            }
        )
    return comparison


def main() -> int:
    provider = os.getenv("BENCH_EMBEDDING_PROVIDER", "lexical").strip().lower()
    embedder = _select_embedder() if provider == "runtime" else LexicalHashEmbedder()
    backend = getattr(embedder, "_backend_name", embedder.__class__.__name__)

    # This is the strategy-specific line for this submission.
    chunker = HeadingRecursiveChunker(chunk_size=700)
    store = build_knowledge_base(DATA_DIR, embedding_fn=embedder, chunker=chunker)

    print(f"Data directory: {DATA_DIR}")
    print(f"Strategy: {chunker.__class__.__name__}(chunk_size={chunker.chunk_size})")
    print(f"Embedding backend: {backend}")
    print(f"Stored chunks: {store.get_collection_size()}")

    run = {
        "data_dir": str(DATA_DIR),
        "strategy": chunker.__class__.__name__,
        "chunk_size": chunker.chunk_size,
        "embedding_backend": backend,
        "stored_chunks": store.get_collection_size(),
        "benchmarks": [],
    }

    for number, benchmark in enumerate(BENCHMARKS, start=1):
        metadata_filter = benchmark["metadata_filter"]
        results = store.search_with_filter(
            benchmark["query"],
            top_k=TOP_K,
            metadata_filter=metadata_filter,
        )
        relevance = [result_is_relevant(result, benchmark) for result in results]
        agent = KnowledgeBaseAgent(
            store=FilteredStoreView(store, metadata_filter),
            llm_fn=extractive_llm,
        )
        answer = agent.answer(benchmark["query"], top_k=TOP_K)

        print(f"\n[{number}] {benchmark['query']}")
        print(f"Filter: {metadata_filter}")
        for rank, (result, relevant) in enumerate(zip(results, relevance), start=1):
            metadata = result["metadata"]
            preview = " ".join(result["content"].split())[:180]
            print(
                f"  {rank}. score={result['score']:.4f} relevant={relevant} "
                f"doc_id={metadata.get('doc_id')} chunk={metadata.get('chunk_index')}"
            )
            print(f"     source={metadata.get('source_url')}")
            print(f"     {preview}")
        print(f"Gold answer: {benchmark['gold_answer']}")
        print(f"Agent answer: {answer}")

        comparison = None
        if metadata_filter:
            unfiltered = store.search(benchmark["query"], top_k=TOP_K)
            comparison = {
                "unfiltered_doc_ids": [item["metadata"].get("doc_id") for item in unfiltered],
                "filtered_doc_ids": [item["metadata"].get("doc_id") for item in results],
            }
            print(f"A/B filter: {comparison}")

        run["benchmarks"].append(
            {
                **benchmark,
                "top_k_has_relevant_chunk": any(relevance),
                "results": [
                    public_result(result, relevant)
                    for result, relevant in zip(results, relevance)
                ],
                "agent_answer": answer,
                "filter_comparison": comparison,
            }
        )

    run["strategy_comparison"] = compare_strategies(embedder)
    print("\nStrategy comparison:")
    for item in run["strategy_comparison"]:
        print(
            f"  {item['strategy']}: chunks={item['stored_chunks']} "
            f"top-3={item['top_3_hits']}/{len(BENCHMARKS)} "
            f"ranks={item['relevant_ranks']}"
        )

    output_path = Path("benchmark_results.json")
    output_path.write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
    passed = sum(item["top_k_has_relevant_chunk"] for item in run["benchmarks"])
    print(f"\nRelevant chunk in top-{TOP_K}: {passed}/{len(BENCHMARKS)}")
    print(f"Saved: {output_path}")
=======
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
>>>>>>> 9150ea9ab933401f9dc757e76f35b2fa7fc486fd
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
