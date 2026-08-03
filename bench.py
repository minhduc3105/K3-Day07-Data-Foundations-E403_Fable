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
            if len(section) <= self.chunk_size:
                chunks.append(section)
                continue

            body_limit = max(1, self.chunk_size - len(heading) - 1)
            pieces = RecursiveChunker(chunk_size=body_limit).chunk(body)
            chunks.extend(
                f"{heading}\n{piece}".strip() if heading else piece
                for piece in pieces
            )
        return chunks


BENCHMARKS = [
    {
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
    },
]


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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
