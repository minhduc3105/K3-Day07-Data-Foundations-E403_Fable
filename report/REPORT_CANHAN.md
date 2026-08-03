# Báo cáo cá nhân - Lab 7: Embedding & Vector Store

**Họ tên:** Lâm Việt Hoàng

**MSSV:** 2A202601067

**Nhóm:** Cá nhân - 1 thành viên

**Ngày thực hiện:** 2026-08-03

## 1. Khởi động

### Cosine similarity

Cosine similarity đo góc giữa hai vector. Giá trị gần 1 thường biểu thị hai văn bản gần nhau, gần 0 là ít liên quan, và âm là ngược hướng. Cosine phù hợp với embedding văn bản hơn Euclidean distance vì tập trung vào hướng thay vì độ lớn vector.

Ví dụ gần nghĩa: “sinh viên đăng ký học phần” và “người học ghi danh môn học”. Ví dụ khác nghĩa: “quy định học phí” và “thời tiết hôm nay”.

### Bài toán chunking

Với `length=10000`, `chunk_size=500`, `overlap=50`:

```text
step = 500 - 50 = 450
count = ceil((10000 - 50) / 450) = 23 chunks
```

Nếu overlap tăng lên 100 thì step còn 400 và số chunk tăng thành 25. Overlap lớn giữ thêm ngữ cảnh tại biên nhưng làm tăng số vector, chi phí lưu trữ và nội dung lặp trong top-k.

## 2. Hướng tiếp cận code

### Chunking

- `SentenceChunker` tách theo dấu kết câu rồi gom tối đa số câu cấu hình.
- `RecursiveChunker` lần lượt ưu tiên đoạn, dòng, câu, từ và cuối cùng cắt cứng. Mỗi lần đệ quy đều giảm separator hoặc giảm kích thước đầu vào nên không lặp vô hạn.
- Strategy benchmark riêng là `HeadingRecursiveChunker(chunk_size=700)`: tách theo heading Markdown, bỏ heading rỗng, giữ nguyên section ngắn và dùng `RecursiveChunker` cho section dài. Heading được gắn lại vào từng mảnh con để không mất ngữ cảnh.

Kích thước 700 được chọn sau failure analysis: ở 500 ký tự, điều kiện bắt buộc ở ký túc xá và cách mở phòng bằng Student ID bị tách khỏi nhau; 700 giữ hai ý trong cùng chunk.

### EmbeddingStore

`_make_record` sao chép metadata, bảo đảm `doc_id`, tạo ID chunk duy nhất và embedding cho nội dung. `_search_records` chỉ embed query một lần, tính dot product, xếp score giảm dần rồi lấy top-k. `search_with_filter` lọc tất cả cặp metadata trước khi rank; `delete_document` xóa mọi chunk có cùng `metadata['doc_id']` và trả trạng thái thành công.

### KnowledgeBaseAgent

Agent retrieve top-k, đánh số từng chunk kèm `doc_id` và `source`, tạo prompt yêu cầu chỉ dùng context và gọi `llm_fn`. Store rỗng trả thông báo trực tiếp thay vì gọi LLM. `bench.py` dùng hàm extractive để benchmark không cần API key.

## 3. Kết quả kiểm thử

Lệnh chạy tại thư mục gốc:

```text
python -m pytest tests -v
============================= 42 passed =============================
```

Kết quả: **42/42 test pass** trên Python 3.11.9 trong `.venv`. Public interface của starter được giữ nguyên và không còn `NotImplementedError`.

## 4. Dự đoán độ tương tự

Benchmark offline dùng `LexicalHashEmbedder` 2048 chiều, gồm unigram và bigram, chuẩn hóa L2. Backend này có ý nghĩa từ vựng và tái lập được nhưng không thay thế semantic multilingual embedding.

| # | Cặp câu | Dự đoán | Cosine | Nhận xét |
|---|---|---|---:|---|
| 1 | Đăng ký học phần / ghi danh môn học | Cao | 0.5164 | Đúng tương đối |
| 2 | Thư viện mở cửa / dùng dịch vụ thư viện | Cao | 0.5918 | Đúng |
| 3 | Thanh toán học phí / trời nhiều mây | Thấp | 0.1960 | Đúng |
| 4 | Ký túc xá năm nhất / ngôn ngữ Python | Thấp | 0.2437 | Đúng tương đối |
| 5 | IELTS tối thiểu 6.5 / yêu cầu IELTS 6.5 | Cao | 0.3491 | Đúng nhưng thấp do khác từ vựng |

Kết quả cho thấy lexical hashing phân biệt được nội dung chung từ khóa, nhưng các câu đồng nghĩa ít trùng từ có thể bị đánh giá thấp. Đây là giới hạn phải ghi rõ khi diễn giải benchmark.

## 5. Kết quả retrieval cá nhân

**Corpus:** `data/multi_university_regulations/`

**Strategy:** `HeadingRecursiveChunker(chunk_size=700)`

**Embedding:** lexical hashing 2048 chiều

**Số chunk:** 23

**Top-k:** 3

| # | Nội dung query | Top-1 `doc_id` | Score | Chunk đáp án | Agent trả lời đúng ý chính? |
|---|---|---|---:|---|---|
| 1 | Không hợp tác Finance/không theo payment plan tại YSJU | `ysju-student-financial-regulations` | 0.351067 | Top-1 | Có: hạn chế truy cập, đình chỉ/rút học, chặn tái ghi danh/tốt nghiệp, giữ hồ sơ |
| 2 | Phí đăng ký NWU 2026 và trả góp tháng | `nwu-fees-financial-rules` | 0.386556 | Top-1 | Có: R2,525; không hoàn lại; không trả góp tháng |
| 3 | Năm nhất VinUni ở ký túc xá và cách mở phòng | `vinuni-undergraduate-student-guide` | 0.372500 | Top-1 | Có: bắt buộc ở; dùng Student ID card |
| 4 | Sinh viên VinUni phải làm gì khi biết trước sẽ nghỉ | `vinuni-undergraduate-academic-regulations` | 0.235000 | Top-1 | Có: báo trước, giải trình và xin phép |
| 5 | Điểm IELTS Academic để nhập học VinUni | `vinuni-english-admission-requirements` | 0.160299 | Top-1 | Có: overall 6.5, không band nào dưới 6.0 |

**Kết quả:** 5/5 query có chunk chứa bằng chứng ở top-3; cả 5 chunk đáp án đứng top-1. Chi tiết top-3, source URL, nội dung chunk, câu trả lời và gold answer nằm trong `benchmark_results.json`.

### A/B metadata filter

Query 4 dùng `{"audience": "student", "institution": "vinuniversity"}`.

- Không filter: top-3 lần lượt là tài liệu `faculty`, tài liệu YSJU và tài liệu academic dành cho student.
- Có filter: cả ba kết quả đều thuộc `vinuni-undergraduate-academic-regulations`; chunk đáp án lên top-1.

Điều này chứng minh filter được áp dụng trước ranking, loại đúng nội dung dành cho vai trò khác và ngăn trộn quy định giữa trường.

### Failure case và cải tiến

Lần chạy với `HeadingRecursiveChunker(500)` vẫn tìm đúng tài liệu ký túc xá nhưng câu bắt buộc ở và câu “Residents access their room using their Student ID card” nằm ở hai chunk khác nhau. Agent chỉ trả được nửa đầu gold answer. Nguyên nhân là section bị cắt quá ngắn, không phải lỗi LLM hay sai `doc_id`.

Cải tiến là tăng strategy riêng lên 700 ký tự và bỏ các chunk chỉ chứa tiêu đề cấp 1. Sau thay đổi, cùng query lấy chunk đầy đủ lên top-1 và agent trả cả hai vế. Đánh đổi là chunk dài hơn có thể giảm độ chính xác ở section nhiều chủ đề; vì vậy strategy vẫn đệ quy khi section vượt ngưỡng.

### Điều học được từ nhóm khác

Nhóm chỉ có một thành viên nên không có kết quả nội bộ của thành viên khác. Qua yêu cầu demo chung, bài học quan trọng nhất là phải giữ corpus, năm query và embedder cố định khi so sánh strategy; nếu đổi nhiều biến cùng lúc thì không thể quy kết chênh lệch cho chunking. Việc chấm ở mức phrase trong chunk cũng đáng tin cậy hơn chỉ kiểm `doc_id`.

## 6. Tự đánh giá

| Tiêu chí | Điểm tự đánh giá |
|---|---:|
| Khởi động | 5/5 |
| Hướng tiếp cận | 10/10 |
| Core implementation, 42/42 test | 30/30 |
| Dự đoán similarity | 5/5 |
| Kết quả retrieval cá nhân | 10/10 |
| **Tổng phần cá nhân** | **60/60** |
