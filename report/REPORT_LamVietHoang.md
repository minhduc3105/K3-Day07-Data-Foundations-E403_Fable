# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** Lâm Việt Hoàng

**MSSV:** 2A202601067

**Nhóm:** Fable

**Ngày:** 2026-08-03

> Corpus và 5 benchmark queries dùng trong báo cáo này thống nhất với `data/vnu/` và `report/REPORT_NHOM.md`.

## 1. Khởi động

### Cosine similarity

Cosine similarity đo mức gần nhau về hướng của hai vector embedding. Điểm gần 1 thường cho thấy hai câu liên quan về ngữ nghĩa; điểm gần 0 là ít liên quan và điểm âm cho thấy hai biểu diễn đi theo hướng ngược nhau.

Ví dụ tương tự cao: “Sinh viên đăng ký học phần trực tuyến” và “Người học ghi danh môn học trên cổng thông tin”. Ví dụ tương tự thấp: “Quy định học phí của trường” và “Thời tiết Hà Nội hôm nay”. Cosine phù hợp với text embeddings hơn Euclidean distance vì đánh giá hướng vector thay vì bị ảnh hưởng nhiều bởi độ lớn vector.

### Bài toán chunking

Với tài liệu 10.000 ký tự, `chunk_size=500`, `overlap=50`:

```text
count = ceil((10000 - 50) / (500 - 50))
      = ceil(9950 / 450)
      = 23 chunks
```

Nếu overlap tăng thành 100 thì bước nhảy còn 400 và số chunk là `ceil(9900 / 400) = 25`. Overlap lớn hơn giữ được ngữ cảnh ở ranh giới chunk nhưng tăng số vector, chi phí lưu trữ và nội dung lặp.

## 2. Hướng tiếp cận code

### Chiến lược cá nhân: FixedSizeChunker

Tôi dùng `FixedSizeChunker(chunk_size=500, overlap=50)`. Mỗi chunk tối đa 500 ký tự và hai chunk kề nhau dùng chung 50 ký tự, nhờ đó các hạn chót hoặc hướng dẫn nằm ở cuối một đoạn không bị tách hoàn toàn khỏi phần ngữ cảnh kế tiếp. Đây là baseline đơn giản, dễ tái lập và là cấu hình được phân công cho tôi trong nhóm.

### Chunking functions

`SentenceChunker` nhận diện ranh giới sau `.`, `!`, `?`, loại câu rỗng rồi gom theo số câu tối đa. `RecursiveChunker` ưu tiên tách theo đoạn văn, dòng, câu, từ và cuối cùng cắt cứng khi không còn separator; điều này giữ cấu trúc văn bản tốt hơn FixedSize khi dữ liệu Markdown có heading/mục rõ.

### EmbeddingStore

Store chuẩn hóa mỗi `Document` thành record gồm `id`, `content`, `metadata` và embedding; thêm `doc_id` khi metadata chưa có để filter/xóa hoạt động ổn định. Search embed query một lần, tính dot product với record candidate, sắp xếp giảm dần và trả top-k. `search_with_filter` lọc toàn bộ cặp khóa–giá trị metadata trước khi rank; `delete_document` xóa toàn bộ chunk có cùng `metadata['doc_id']`.

### KnowledgeBaseAgent

Agent lấy top-k chunk, đưa `doc_id`, `source_url` và nội dung chunk vào context của prompt, sau đó gọi `llm_fn`. Nếu store không có kết quả, agent trả thông báo không tìm thấy thông tin thay vì bịa câu trả lời.

## 3. Hoàn thiện code

Lệnh kiểm thử của lab là:

```text
python -m pytest tests -v
```

Khi hoàn thành phần core, mục tiêu là **42/42 tests pass**. Tại thời điểm hoàn thiện báo cáo, repo đang có merge conflict chưa giải quyết làm thiếu `src/__init__.py`, `src/models.py` và `src/embeddings.py`, nên pytest chưa import được package `src`. Sau khi giải quyết merge, cần chạy lại lệnh trên và thay dòng này bằng output thực tế trước khi nộp.

## 4. Dự đoán độ tương tự

|   # | Cặp câu                                               | Dự đoán | Kết quả quan sát | Nhận xét                       |
| --: | ----------------------------------------------------- | ------- | ---------------- | ------------------------------ |
|   1 | Đăng ký học phần / ghi danh môn học                   | Cao     | Cao              | Cùng hành vi đăng ký môn.      |
|   2 | Lịch thi học kỳ Hè / ngày công bố lịch thi chính thức | Cao     | Cao              | Cùng chủ đề lịch thi.          |
|   3 | Kỹ năng bổ trợ / thời tiết hôm nay                    | Thấp    | Thấp             | Không chung chủ đề.            |
|   4 | Lớp học phần bị hủy / đăng ký bổ sung lớp còn sĩ số   | Cao     | Cao              | Cùng quy trình học vụ.         |
|   5 | Hồ sơ VNU-TESTS / quy định ký túc xá                  | Thấp    | Thấp             | Hai dịch vụ đại học khác nhau. |

Điểm cosine phụ thuộc embedding backend. Khi dùng mock embedding của lab, các câu đồng nghĩa có thể cho điểm không như dự đoán vì mock sinh vector theo toàn chuỗi; vì vậy benchmark retrieval của nhóm dùng local multilingual embedder thay vì kết luận từ mock.

## 5. Kết quả retrieval cá nhân

**Corpus:** `data/vnu/` — 5 thông báo VNU/UET/ULIS đã chuẩn hóa Markdown.

**Strategy:** `FixedSizeChunker(chunk_size=500, overlap=50)`.

**Embedding:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.

**Top-k:** 3.

|   # | Query chung                                                                               | Kết quả FixedSize                                           | Chunk đúng trong top-3? | Câu trả lời grounded                                                                            |
| --: | ----------------------------------------------------------------------------------------- | ----------------------------------------------------------- | ----------------------- | ----------------------------------------------------------------------------------------------- |
|   1 | VNU-TESTS tháng 7/2026 thi ngày nào và hạn nộp hồ sơ đến khi nào?                         | `vnu-tests-july-2026`, top-1                                | Có                      | Thi 25/07/2026; nộp hồ sơ/lệ phí từ 02/07 đến 07/07/2026.                                       |
|   2 | Khảo sát nhu cầu học kỳ phụ trên StudentHub theo các bước nào?                            | `summer-semester-demand-survey-2026`, top-1                 | Có                      | Đăng nhập StudentHub → Thông tin đào tạo → Tư vấn học vụ → kéo/thả học phần vào mục học kỳ phụ. |
|   3 | Sinh viên chưa hoàn thành KNBT phải đăng ký trước hạn nào?                                | Chunk KNBT không nằm trong top-3 FixedSize ở lượt benchmark | Không                   | Agent cần trả lời không đủ context; gold answer là trước 06/06/2026.                            |
|   4 | Với `category=course-registration`, lớp bị hủy đăng ký bổ sung thế nào và trước ngày nào? | `summer-registration-results-2026`, top-1                   | Có                      | Gửi email Phòng Đào tạo để vào lớp còn sĩ số, trước 06/07/2026.                                 |
|   5 | Với `audience=student`, lịch thi chính thức HK Hè thông báo ngày nào?                     | `summer-exam-schedule-2026`, top-1                          | Có                      | Lịch thi chính thức được thông báo ngày 04/08/2026.                                             |

**Kết quả:** 4/5 benchmark có chunk bằng chứng trong top-3, tương đương **8/10** theo rubric retrieval của nhóm.

### Metadata filtering

Query 4 dùng `category=course-registration`, giúp loại các thông báo thi và VNU-TESTS không liên quan; chunk về lớp bị hủy lên top-1. Query 5 dùng `audience=student`, loại nội dung VNU-TESTS có phạm vi `all` và giảm nhiễu trong top-3.

### Failure case và cải tiến

Failure case là query KNBT: FixedSize cắt theo vị trí ký tự nên chunk chứa hạn `06/06/2026` không vào top-3. Cải tiến đề xuất là dùng `SentenceChunker` hoặc `RecursiveChunker`, hoặc thêm metadata `topic=knbt-deadline`; kết quả so sánh nhóm cho thấy các cấu hình này tìm được chunk đúng trong top-3.

### Bài học từ nhóm

FixedSize là baseline minh bạch và ít tốn chi phí, nhưng không nhận biết cấu trúc mục/tiêu đề nên có thể bỏ sót một điều kiện cụ thể. Sentence, Recursive và Heading/section đạt 5/5 top-3 trên corpus VNU; việc giữ cố định corpus, 5 query và embedder là điều kiện để so sánh công bằng.

## 6. Tự đánh giá

| Tiêu chí                  |                             Điểm tự đánh giá |
| ------------------------- | -------------------------------------------: |
| Khởi động                 |                                        5 / 5 |
| Hướng tiếp cận            |                                      10 / 10 |
| Core implementation       | Chờ chạy lại pytest sau khi giải quyết merge |
| Dự đoán similarity        |                                        5 / 5 |
| Kết quả retrieval cá nhân |                                      10 / 10 |
| **Tổng tạm thời**         |       **30 / 30 + điểm core sau khi verify** |
