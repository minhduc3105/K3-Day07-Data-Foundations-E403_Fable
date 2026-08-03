"""Run the shared VNU benchmark with the built-in and section-aware chunkers.

Usage (PowerShell):
    $env:HF_HOME = "$PWD\\_hf_cache"
    python scripts/evaluate_vnu.py
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ingest import build_knowledge_base
from src import FixedSizeChunker, LocalEmbedder, RecursiveChunker, SentenceChunker


DATA_DIR = PROJECT_ROOT / "data" / "vnu"
BENCHMARKS = [
    {
        "query": "VNU-TESTS tháng 7 năm 2026 thi vào ngày nào và hạn nộp hồ sơ trực tuyến đến khi nào?",
        "expected_doc_id": "vnu-tests-july-2026",
        "metadata_filter": None,
    },
    {
        "query": "Trên StudentHub, sinh viên thực hiện khảo sát nhu cầu học kỳ phụ theo các bước nào?",
        "expected_doc_id": "summer-semester-demand-survey-2026",
        "metadata_filter": None,
    },
    {
        "query": "Sinh viên chưa hoàn thành kỹ năng bổ trợ phải đăng ký trước hạn nào?",
        "expected_doc_id": "conditional-courses-summer-2026",
        "metadata_filter": None,
    },
    {
        "query": "Sau khi lớp học phần bị hủy, sinh viên đăng ký bổ sung vào lớp còn sĩ số bằng cách nào và trước ngày nào?",
        "expected_doc_id": "summer-registration-results-2026",
        "metadata_filter": {"category": "course-registration"},
    },
    {
        "query": "Lịch thi chính thức học kỳ Hè 2025-2026 được thông báo ngày nào?",
        "expected_doc_id": "summer-exam-schedule-2026",
        "metadata_filter": {"audience": "student"},
    },
]


class HeadingChunker:
    """Keep Markdown sections together, with recursive fallback for long sections."""

    def __init__(self, chunk_size: int = 500) -> None:
        self.chunk_size = chunk_size
        self._fallback = RecursiveChunker(chunk_size=chunk_size)

    def chunk(self, text: str) -> list[str]:
        sections = [
            section.strip()
            for section in re.split(r"(?m)(?=^#{1,6}\s+)", text.strip())
            if section.strip()
        ]
        chunks: list[str] = []
        buffer = ""
        for section in sections:
            pieces = (
                self._fallback.chunk(section)
                if len(section) > self.chunk_size
                else [section]
            )
            for piece in pieces:
                if buffer and len(buffer) + len(piece) + 2 > self.chunk_size:
                    chunks.append(buffer)
                    buffer = ""
                buffer = f"{buffer}\n\n{piece}".strip()
        if buffer:
            chunks.append(buffer)
        return chunks


def main() -> None:
    # Keep the optional model cache inside the project when no cache is configured.
    os.environ.setdefault("HF_HOME", str(PROJECT_ROOT / "_hf_cache"))
    embedder = LocalEmbedder()
    strategies = {
        "fixed_size": FixedSizeChunker(chunk_size=500, overlap=50),
        "by_sentences": SentenceChunker(max_sentences_per_chunk=3),
        "recursive": RecursiveChunker(
            separators=["\n\n", "\n", ". ", " ", ""], chunk_size=500
        ),
        "by_headings": HeadingChunker(chunk_size=500),
    }

    for name, chunker in strategies.items():
        store = build_knowledge_base(
            DATA_DIR,
            embedding_fn=embedder,
            chunker=chunker,
            collection_name=f"vnu_{name}",
        )
        ranks = []
        for item in BENCHMARKS:
            results = store.search_with_filter(
                item["query"], top_k=3, metadata_filter=item["metadata_filter"]
            )
            doc_ids = [result["metadata"]["doc_id"] for result in results]
            rank = doc_ids.index(item["expected_doc_id"]) + 1 if item["expected_doc_id"] in doc_ids else 0
            ranks.append(rank)
        print(
            f"{name}: chunks={store.get_collection_size()}, "
            f"top-3 relevant={sum(rank > 0 for rank in ranks)}/5, ranks={ranks}"
        )


if __name__ == "__main__":
    main()
