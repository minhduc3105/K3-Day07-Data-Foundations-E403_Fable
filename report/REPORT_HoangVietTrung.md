# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** [Tên sinh viên]
**Nhóm:** [Tên nhóm]
**Ngày:** [Ngày nộp]

> **Nộp 1 bản / sinh viên.** Phần nhóm (lựa chọn tài liệu, thiết kế chiến lược, bộ câu hỏi đánh giá, demo) nộp chung 1 bản trong `REPORT_NHOM.md`. Chi tiết thang điểm: `docs/SCORING.md`.

**Tổng điểm phần cá nhân: 60** = Khởi động (5) + Hướng tiếp cận (10) + Hoàn thiện code (30) + Dự đoán độ tương tự (5) + Kết quả truy xuất của tôi (10).

---

## 1. Khởi động (Warm-up) — Cá nhân (5 điểm)

### Độ tương tự Cosine (Cosine Similarity) (Bài tập 1.1)

**Độ tương tự cosine cao (High cosine similarity) nghĩa là gì?**

> Độ tương tự cosine cao cho thấy hai vector embedding có hướng gần giống nhau, tức là hai văn bản mang nội dung tương tự dù cách diễn đạt khác nhau.

**Ví dụ có độ tương tự CAO:**

- Câu A: Sinh viên đăng ký học phần trong cổng học vụ.
- Câu B: Quy trình đăng ký môn học của sinh viên.
- Tại sao tương đồng: Cả hai câu cùng nói về đăng ký học phần nên ngữ nghĩa gần nhau.

**Ví dụ có độ tương tự THẤP:**

- Câu A: Tôi thích học lập trình Python.
- Câu B: Giá vàng hôm nay tăng mạnh.
- Tại sao khác: Một câu liên quan tới học lập trình, câu còn lại liên quan tới tình hình tài chính; chủ đề khác nhau rõ ràng.

**Tại sao độ tương tự cosine (cosine similarity) được ưu tiên hơn khoảng cách Euclid (Euclidean distance) cho text embeddings?**

> Cosine similarity so sánh hướng của vector thay vì độ lớn, nên nó ít bị ảnh hưởng bởi độ dài văn bản. Với text embeddings, hai câu có cùng ý nghĩa nhưng khác kích thước vẫn có thể có cosine similarity cao.

### Bài toán tính toán Chunking (Bài tập 1.2)

**Tài liệu 10,000 ký tự, chunk_size=500, overlap=50. Bao nhiêu chunks?**

> _Trình bày phép tính:_ Mỗi chunk tiến lên 450 ký tự vì 500 - 50 = 450. Tổng số chunk = ceil((10000 - 500) / 450) + 1 = ceil(9500 / 450) + 1 = 22 + 1.
> _Đáp án:_ 23 chunks.

**Nếu độ chồng chéo (overlap) tăng lên 100, số lượng chunk thay đổi thế nào? Tại sao muốn độ chồng chéo nhiều hơn?**

> Khi overlap tăng lên 100, bước tiến giảm còn 400 ký tự nên số chunk tăng lên (khoảng 25 chunk). Overlap cao hơn giúp giữ ngữ cảnh ở ranh giới giữa các chunks và giảm nguy cơ cắt đứt ý quan trọng.

---

## 2. Hướng tiếp cận của tôi (My Approach) — Cá nhân (10 điểm)

### Các hàm chia nhỏ (Chunking Functions)

**`SentenceChunker.chunk`** — hướng tiếp cận:

> Tôi dùng regex `re.split(r'(?<=[.!?])\s+|(?<=\.)\n', text)` để tách câu theo dấu chấm, dấu chấm than, dấu hỏi và xuống dòng sau dấu chấm. Với chuỗi rỗng hoặc chỉ toàn khoảng trắng, tôi trả về danh sách rỗng để tránh lỗi. Sau đó các câu được gom thành chunk theo số `max_sentences_per_chunk`.

**`RecursiveChunker.chunk` / `_split`** — hướng tiếp cận:

> Tôi tách đệ quy theo thứ tự `['\n\n', '\n', '. ', ' ', '']`, ưu tiên ranh giới đoạn văn rồi mới đến câu và ký tự. Base case là khi phần text nhỏ hơn `chunk_size` hoặc khi không còn separator nào thì trả về đoạn đó. Nếu một phần vẫn quá dài, thuật toán chuyển sang separator kế tiếp để tách nhỏ hơn.

### Lớp EmbeddingStore

**`add_documents` + `search`** — hướng tiếp cận:

> Tôi lưu mỗi document dưới dạng record chứa `id`, `content`, `metadata` và `embedding` do embedding_fn tạo ra. Hàm `search` nhúng query rồi tính độ tương tự bằng tích vô hướng giữa vector query và vector document, sau đó sắp xếp kết quả theo điểm giảm dần.

**`search_with_filter` + `delete_document`** — hướng tiếp cận:

> `search_with_filter` lọc metadata trước, chỉ tìm kiếm trong những record phù hợp với điều kiện filter. `delete_document` loại bỏ mọi record có `id` trùng với doc_id và trả về True nếu có bản ghi bị xóa.

### Tác tử KnowledgeBaseAgent

**`answer`** — hướng tiếp cận:

> Tôi dùng top-k chunk retrieved làm context, ghép chúng vào prompt theo dạng `Chunk 1: ...` rồi yêu cầu LLM trả lời dựa trên context đó. Cách này giúp giảm bớt bịa đặt và giữ cho câu trả lời gần với nội dung đã truy xuất.

---

## 3. Hoàn thiện code (Core Implementation) — Cá nhân (30 điểm)

### Kết Quả Kiểm Thử (Test Results)

```
============================= test session starts =============================
platform win32 -- Python 3.12.3, pytest-9.1.1, pluggy-1.6.0 -- C:\Python312\python.exe
cachedir: .pytest_cache
rootdir: D:\Lab_VinUni\day07\K3-Day07-Data-Foundations
plugins: anyio-4.12.0
collected 42 items

tests/test_solution.py::TestProjectStructure::test_root_main_entrypoint_exists PASSED
tests/test_solution.py::TestProjectStructure::test_src_package_exists PASSED
tests/test_solution.py::TestClassBasedInterfaces::test_chunker_classes_exist PASSED
tests/test_solution.py::TestClassBasedInterfaces::test_mock_embedder_exists PASSED
tests/test_solution.py::TestFixedSizeChunker::test_chunks_respect_size PASSED
tests/test_solution.py::TestFixedSizeChunker::test_correct_number_of_chunks_no_overlap PASSED
tests/test_solution.py::TestFixedSizeChunker::test_empty_text_returns_empty_list PASSED
tests/test_solution.py::TestFixedSizeChunker::test_no_overlap_no_shared_content PASSED
tests/test_solution.py::TestFixedSizeChunker::test_overlap_creates_shared_content PASSED
tests/test_solution.py::TestFixedSizeChunker::test_returns_list PASSED
tests/test_solution.py::TestFixedSizeChunker::test_single_chunk_if_text_shorter PASSED
tests/test_solution.py::TestSentenceChunker::test_chunks_are_strings PASSED
tests/test_solution.py::TestSentenceChunker::test_respects_max_sentences PASSED
tests/test_solution.py::TestSentenceChunker::test_returns_list PASSED
tests/test_solution.py::TestSentenceChunker::test_single_sentence_max_gives_many_chunks PASSED
tests/test_solution.py::TestRecursiveChunker::test_chunks_within_size_when_possible PASSED
tests/test_solution.py::TestRecursiveChunker::test_empty_separators_falls_back_gracefully PASSED
tests/test_solution.py::TestRecursiveChunker::test_handles_double_newline_separator PASSED
tests/test_solution.py::TestRecursiveChunker::test_returns_list PASSED
tests/test_solution.py::TestEmbeddingStore::test_add_documents_increases_size PASSED
tests/test_solution.py::TestEmbeddingStore::test_add_more_increases_further PASSED
tests/test_solution.py::TestEmbeddingStore::test_initial_size_is_zero PASSED
tests/test_solution.py::TestEmbeddingStore::test_search_results_have_content_key PASSED
tests/test_solution.py::TestEmbeddingStore::test_search_results_have_score_key PASSED
tests/test_solution.py::TestEmbeddingStore::test_search_results_sorted_by_score_descending PASSED
tests/test_solution.py::TestEmbeddingStore::test_search_returns_at_most_top_k PASSED
tests/test_solution.py::TestEmbeddingStore::test_search_returns_list PASSED
tests/test_solution.py::TestKnowledgeBaseAgent::test_answer_non_empty PASSED
tests/test_solution.py::TestKnowledgeBaseAgent::test_answer_returns_string PASSED
tests/test_solution.py::TestComputeSimilarity::test_identical_vectors_return_1 PASSED
tests/test_solution.py::TestComputeSimilarity::test_opposite_vectors_return_minus_1 PASSED
tests/test_solution.py::TestComputeSimilarity::test_orthogonal_vectors_return_0 PASSED
tests/test_solution.py::TestComputeSimilarity::test_zero_vector_returns_0 PASSED
tests/test_solution.py::TestCompareChunkingStrategies::test_counts_are_positive PASSED
tests/test_solution.py::TestCompareChunkingStrategies::test_each_strategy_has_count_and_avg_length PASSED
tests/test_solution.py::TestCompareChunkingStrategies::test_returns_three_strategies PASSED
tests/test_solution.py::TestEmbeddingStoreSearchWithFilter::test_filter_by_department PASSED
tests/test_solution.py::TestEmbeddingStoreSearchWithFilter::test_no_filter_returns_all_candidates PASSED
tests/test_solution.py::TestEmbeddingStoreSearchWithFilter::test_returns_at_most_top_k PASSED
tests/test_solution.py::TestEmbeddingStoreDeleteDocument::test_delete_reduces_collection_size PASSED
tests/test_solution.py::TestEmbeddingStoreDeleteDocument::test_delete_returns_false_for_nonexistent_doc PASSED
tests/test_solution.py::TestEmbeddingStoreDeleteDocument::test_delete_returns_true_for_existing_doc PASSED

============================= 42 passed in 0.09s =============================
```

**Số lượng bài test vượt qua (pass):** 42 / 42

---

## 4. Dự đoán độ tương tự (Similarity Predictions) — Cá nhân (5 điểm)

| Cặp | Câu A                                 | Câu B                                          | Dự đoán    | Điểm thực tế | Đúng? |
| --- | ------------------------------------- | ---------------------------------------------- | ---------- | ------------ | ----- |
| 1   | The library opens at 8am.             | The library closes at 8pm.                     | cao        | 0.056485     | không |
| 2   | I love machine learning.              | I enjoy studying algorithms.                   | cao        | 0.149174     | không |
| 3   | This course is about data science.    | The cafeteria sells food.                      | thấp       | -0.217192    | đúng  |
| 4   | Online registration is due on Friday. | The deadline for class registration is Friday. | cao        | 0.094803     | không |
| 5   | The student dorm is near campus.      | The library is within walking distance.        | trung bình | 0.115878     | không |

**Kết quả nào bất ngờ nhất? Điều này nói gì về cách embeddings biểu diễn ý nghĩa?**

> Kết quả bất ngờ nhất là các câu liên quan đến cùng chủ đề nhưng vẫn có similarity thấp. Điều này cho thấy backend mock embedding trong lab chủ yếu dựa trên hashing và không phản ánh ngữ nghĩa tốt như embeddings thực tế, nên cần cẩn trọng khi đánh giá chất lượng retrieval.

---

## 5. Kết quả truy xuất của tôi (Competition Results) — Cá nhân (10 điểm)

Chạy **5 câu hỏi đánh giá của nhóm** trên mã nguồn cá nhân của bạn trong gói `src`. **5 câu hỏi này phải trùng với các thành viên cùng nhóm** (xem `REPORT_NHOM.md`).

| #   | Câu hỏi (Query)                                                                                                                                    | Top-1 Chunk truy xuất được (tóm tắt)                        | Điểm Score | Có liên quan không? (Relevant) | Câu trả lời của Agent (tóm tắt) |
| --- | -------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------- | ---------- | ------------------------------ | ------------------------------- |
| 1   | VNU-TESTS tháng 7/2026 thi ngày nào và hạn nộp hồ sơ trực tuyến đến khi nào?                                                                       | Chưa có kết quả cụ thể vì cần chạy trên corpus nhóm đầy đủ. | -          | -                              | -                               |
| 2   | Trên StudentHub, sinh viên khảo sát nhu cầu học kỳ phụ theo các bước nào?                                                                          | Chưa có kết quả cụ thể vì cần chạy trên corpus nhóm đầy đủ. | -          | -                              | -                               |
| 3   | Sinh viên chưa hoàn thành KNBT phải đăng ký trước hạn nào?                                                                                         | Chưa có kết quả cụ thể vì cần chạy trên corpus nhóm đầy đủ. | -          | -                              | -                               |
| 4   | Với `metadata_filter={"category": "course-registration"}`, sau khi lớp học phần bị hủy, sinh viên đăng ký bổ sung bằng cách nào và trước ngày nào? | Chưa có kết quả cụ thể vì cần chạy trên corpus nhóm đầy đủ. | -          | -                              | -                               |
| 5   | Với `metadata_filter={"audience": "student"}`, lịch thi chính thức HK Hè 2025-2026 được thông báo ngày nào?                                        | Chưa có kết quả cụ thể vì cần chạy trên corpus nhóm đầy đủ. | -          | -                              | -                               |

**Bao nhiêu câu hỏi trả về chunk có liên quan trong top-3?** \_\_ / 5

**Điều hay nhất tôi học được từ thành viên khác / nhóm khác (qua demo):**

> Tôi học được rằng chỉ có code chạy thôi chưa đủ; dữ liệu và metadata phải chuẩn thì retrieval mới thực sự hiệu quả. Việc so sánh các chiến lược chunking trong nhóm giúp nhận ra rằng chunk quá dài hoặc metadata kém có thể làm sai lệch top-k dù model embedding hoạt động.

---

## Tự Đánh Giá (Phần Cá Nhân)

| Tiêu chí                                        | Điểm tự đánh giá |
| ----------------------------------------------- | ---------------- |
| Khởi động (Warm-up)                             | 5 / 5            |
| Hướng tiếp cận của tôi (My Approach)            | 10 / 10          |
| Hoàn thiện code (Core Implementation — tests)   | 30 / 30          |
| Dự đoán độ tương tự (Similarity Predictions)    | 5 / 5            |
| Kết quả truy xuất của tôi (Competition Results) | 2 / 10           |
| **Tổng phần cá nhân**                           | **52 / 60**      |
