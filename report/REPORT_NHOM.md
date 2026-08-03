# Báo cáo nhóm - Lab 7: Embedding & Vector Store

**Nhóm:** Cá nhân - 1 thành viên

**Thành viên:** Lâm Việt Hoàng - 2A202601067

**Ngày thực hiện:** 2026-08-03

## 1. Phạm vi và corpus

Corpus tập trung vào quy định tài chính, học vụ, tuyển sinh và đời sống sinh viên tại York St John University, North-West University và VinUniversity. Đây là các PDF công khai từ website chính thức; corpus chỉ trích các phần cần cho benchmark, không chứa dữ liệu cá nhân hoặc tài liệu nội bộ.

### Data inventory

| # | Tài liệu Markdown | Nguồn chính thức | Phiên bản | Ký tự | Audience | Chủ đề |
|---|---|---|---|---:|---|---|
| 1 | `ysju-student-financial-regulations.md` | [York St John PDF](https://www.yorksj.ac.uk/media/content-assets/finance/documents/student_financial_regulations_2025-26-(4).pdf) | 2025-26 | 2,622 | student | Học phí, nợ phí, hoàn phí |
| 2 | `nwu-fees-financial-rules.md` | [NWU PDF](https://services.nwu.ac.za/sites/services.nwu.ac.za/files/files/sffs/Fees-Payable-and-Financial-Rules-2026-10.04.2026.pdf) | 2026-04-10 | 2,362 | student | Phí đăng ký và thanh toán |
| 3 | `vinuni-undergraduate-student-guide.md` | [VinUni guide PDF](https://vinuni.edu.vn/wp-content/uploads/2020/07/STUDENT-GUIDE-2024-2025.pdf) | 2024-2025 | 2,149 | student | Thư viện, ký túc xá |
| 4 | `vinuni-undergraduate-academic-regulations.md` | [VinUni regulations PDF](https://policy.vinuni.edu.vn/wp-content/uploads/2024/05/VU_HT03.EN_Academic-Regulations-For-Full-Time-Undergraduate-Programs.pdf) | not-stated | 2,272 | student | Học vụ và vắng học |
| 5 | `vinuni-english-admission-requirements.md` | [VinUni English PDF](https://policy.vinuni.edu.vn/wp-content/uploads/2026/05/GDL-REG-002-V4.1_ENGLISH-LANGUAGE-REQUIREMENTS-FOR-UNDERGRADUATE-ADMISSIONS_4.5.2026.pdf) | GDL-REG-002-V4.1 | 2,212 | student | Chuẩn tiếng Anh đầu vào |
| 6 | `vinuni-faculty-assessment-and-absence.md` | [VinUni regulations PDF](https://policy.vinuni.edu.vn/wp-content/uploads/2024/05/VU_HT03.EN_Academic-Regulations-For-Full-Time-Undergraduate-Programs.pdf) | not-stated | 1,774 | faculty | Trách nhiệm giảng viên và vắng học |

`sources.csv` có đúng sáu dòng, khớp một-một với sáu file `.md`. Mỗi dòng có URL PDF gốc, ngày truy xuất, phiên bản và trạng thái nguồn công khai.

### Data governance checklist

- [x] Chỉ sử dụng nguồn công khai từ website chính thức.
- [x] Không chứa dữ liệu cá nhân, thông tin đăng nhập hoặc tài liệu nội bộ.
- [x] Mỗi tài liệu có `source_url`, `retrieved_at` và `document_version`.
- [x] `sources.csv` khớp một-một với corpus và có trạng thái quyền sử dụng.

### Metadata schema

| Field | Ví dụ | Mục đích |
|---|---|---|
| `doc_id` | `nwu-fees-financial-rules` | Nhận diện file gốc, provenance và delete mọi chunk |
| `source_url` | URL PDF chính thức | Truy vết nguồn |
| `retrieved_at` | `2026-08-03` | Theo dõi thời điểm lấy dữ liệu |
| `document_version` | `GDL-REG-002-V4.1` | Phân biệt phiên bản |
| `audience` | `student`, `faculty` | Filter bắt buộc của K3 |
| `institution` | `vinuniversity` | Không trộn chính sách giữa trường |
| `department` | `finance`, `registrar` | Đơn vị phụ trách |
| `category` | `fees-and-payments` | Nhóm chủ đề |
| `source_pages` | `22-23` | Truy ngược về trang PDF |

Metadata front matter được `ingest.py` trải vào mọi chunk và bổ sung `chunk_index`. `Document.id` nhận dạng chunk, còn `metadata['doc_id']` luôn trỏ về file gốc.

## 2. Thiết kế strategy

Strategy của Lâm Việt Hoàng là `HeadingRecursiveChunker(chunk_size=700)`. Nó tách tài liệu trước mỗi Markdown heading, bỏ section chỉ có heading, giữ nguyên section đủ ngắn và tách đệ quy section quá dài. Khi tách nhỏ, heading được gắn lại vào từng mảnh để giữ nhãn ngữ nghĩa.

Thiết kế này phù hợp với quy định vì mỗi heading thường là một đơn vị nội dung như “Late payment”, “Attendance and absence” hoặc “Minimum test scores”. Ngưỡng 700 giữ điều kiện và hệ quả trong cùng context tốt hơn ngưỡng 500.

### Baseline trên ba tài liệu, bỏ YAML front matter

| Tài liệu | Strategy | Số chunk | Avg length | Nhận xét |
|---|---|---:|---:|---|
| NWU financial | Fixed size | 5 | 423.6 | Đều kích thước nhưng có thể cắt giữa ý |
| NWU financial | Sentence | 6 | 318.0 | Câu trọn vẹn, độ dài biến động |
| NWU financial | Recursive | 6 | 318.0 | Ưu tiên ranh giới tự nhiên |
| VinUni English | Fixed size | 4 | 467.8 | Có nguy cơ cắt bảng điểm |
| VinUni English | Sentence | 6 | 285.0 | Coherent nhưng nhiều chunk |
| VinUni English | Recursive | 4 | 428.8 | Cân bằng ngữ cảnh/kích thước |
| VinUni academic | Fixed size | 4 | 483.5 | Có thể tách điều kiện khỏi ngoại lệ |
| VinUni academic | Sentence | 5 | 355.0 | Giữ câu hoàn chỉnh |
| VinUni academic | Recursive | 6 | 295.7 | Nhiều chunk nhỏ hơn |

Đoạn cấu hình strategy riêng trong `bench.py`:

```python
chunker = HeadingRecursiveChunker(chunk_size=700)
store = build_knowledge_base(DATA_DIR, embedding_fn=embedder, chunker=chunker)
```

### So sánh cùng corpus, query và embedder

| Strategy | Số chunk | Query có evidence trong top-3 | Rank chunk evidence theo 5 query |
|---|---:|---:|---|
| Fixed size 500, overlap 50 | 25 | 5/5 | 1, 1, 1, 1, 2 |
| Sentence, 3 câu/chunk | 30 | 5/5 | 1, 2, 1, 1, 1 |
| Recursive 500 | 30 | 5/5 | 1, 2, 1, 1, 1 |
| **Heading + Recursive 700** | **23** | **5/5** | **1, 1, 1, 1, 1** |

Strategy riêng dùng ít chunk nhất và đưa evidence lên top-1 ở cả năm query trong lần chạy này. Kết quả chỉ kết luận cho corpus và lexical embedder hiện tại, không chứng minh strategy luôn tốt nhất ở domain khác.

Theo rubric 2 điểm khi evidence ở top-1 và 1 điểm khi evidence chỉ ở top-2/3, Fixed, Sentence và Recursive đạt 9/10; Heading + Recursive 700 đạt 10/10. Với nhóm một người, ba baseline đóng vai trò đối chứng thay cho strategy của thành viên khác.

## 3. Năm query và gold answer

| # | Loại câu hỏi | Query | Gold answer | Evidence document |
|---|---|---|---|---|
| 1 | Điều kiện/hệ quả | YSJU xử lý thế nào nếu sinh viên không hợp tác Finance hoặc không theo payment plan? | Hạn chế learning access; đình chỉ/rút học; từ chối tái ghi danh; loại khỏi tốt nghiệp; giữ hồ sơ; chuyển thu hồi nợ | YSJU financial regulations, “Late payment” |
| 2 | Số liệu | Phí đăng ký NWU 2026 là bao nhiêu và có trả góp tháng không? | R2,525; không hoàn lại; không trả góp tháng | NWU financial rules, “Application and registration fees” |
| 3 | Quy định + quy trình | Sinh viên năm nhất VinUni có phải ở ký túc xá và mở phòng thế nào? | Bắt buộc ở; dùng Student ID card | VinUni student guide, “Housing and dorm rooms” |
| 4 | Vai trò/ngoại lệ | Sinh viên VinUni phải làm gì khi biết trước sẽ vắng học? | Báo instructor/TA trước, giải trình đầy đủ và xin phép | VinUni academic regulations, “Attendance and absence” |
| 5 | Số liệu + điều kiện | IELTS Academic để nhập học VinUni là bao nhiêu? | Overall 6.5; không band nào dưới 6.0 | VinUni English requirements, “Minimum test scores” |

Query 4 dùng filter `{"audience": "student", "institution": "vinuniversity"}`. Corpus cố ý có tài liệu cùng chủ đề dành cho `faculty` để kiểm tra filter thực sự có ích.

## 4. Benchmark và phân tích

Benchmark dùng `LexicalHashEmbedder` 2048 chiều để chạy offline, xác định và không cần API key. Nó biểu diễn unigram/bigram và chuẩn hóa L2 nên có ý nghĩa từ vựng, nhưng không hiểu đồng nghĩa tốt như multilingual sentence-transformer.

| # | Top-1 document | Score | Evidence rank | Đánh giá agent |
|---|---|---:|---:|---|
| 1 | YSJU financial regulations | 0.351067 | 1 | Trả đúng chuỗi chế tài |
| 2 | NWU financial rules | 0.386556 | 1 | Trả đúng R2,525 và quy tắc trả góp |
| 3 | VinUni student guide | 0.372500 | 1 | Trả đủ điều kiện ở và Student ID |
| 4 | VinUni academic regulations | 0.235000 | 1 | Trả đúng báo trước, giải trình, xin phép |
| 5 | VinUni English requirements | 0.160299 | 1 | Trả đúng overall và band tối thiểu |

Tổng: **5/5 query có evidence trong top-3; evidence đứng top-1 ở cả 5 query.** Score không được xem là bằng chứng đúng; mỗi kết quả còn được kiểm bằng `doc_id` và một phrase bắt buộc trong chính nội dung chunk.

### A/B metadata filter

Với query vắng học:

| Chế độ | Top-3 `doc_id` | Kết luận |
|---|---|---|
| Không filter | faculty VinUni; YSJU student; VinUni academic student | Nội dung cùng từ vựng nhưng sai vai trò/trường đứng trước |
| Filter student + VinUniversity | ba chunk VinUni academic student | Loại nhiễu trước ranking, evidence lên top-1 |

Filter tăng precision nhưng có thể giảm recall nếu metadata gán sai. Vì vậy schema dùng giá trị chuẩn hóa và `sources.csv`/front matter được kiểm khớp trước benchmark.

### Failure case

Ở strategy heading với `chunk_size=500`, query ký túc xá lấy đúng `doc_id` nhưng section bị chia: chunk đầu có câu bắt buộc ở, chunk sau mới có Student ID. Agent thiếu nửa gold answer dù tài liệu đúng. Đây là lỗi chunk coherence, cho thấy chỉ chấm theo `doc_id` sẽ đánh giá quá cao retrieval.

Sau khi tăng ngưỡng lên 700 và bỏ chunk heading rỗng, hai câu nằm cùng chunk, evidence lên top-1 và agent trả đủ. Đánh đổi là chunk dài hơn có thể chứa thêm nội dung không cần thiết; nhánh recursive vẫn giới hạn section quá dài.

## 5. Demo và kết luận

Luồng demo:

1. Chạy `python -m pytest tests -v` để chứng minh 42/42 test.
2. Chạy `python bench.py` để in backend, strategy, 23 chunk và top-3 của năm query.
3. Trình bày query 4 ở hai chế độ có/không filter.
4. Mở `benchmark_results.json` để kiểm evidence, source URL và agent answer.

Kết luận: chunking theo cấu trúc heading phù hợp corpus quy định; metadata filter giúp phân biệt vai trò và tổ chức; đánh giá retrieval phải ở mức chunk chứa evidence, không chỉ `doc_id` hoặc score.

Nếu làm lại, nhóm sẽ thử multilingual sentence-transformer trên đúng corpus/query hiện tại, đồng thời đo latency và chi phí embedding. Nhóm cũng sẽ bổ sung kiểm tra tự động để phát hiện metadata sai trước ingest, vì filter chính xác phụ thuộc trực tiếp vào chất lượng metadata.

## 6. Tự đánh giá

| Tiêu chí | Điểm tự đánh giá |
|---|---:|
| Lựa chọn tài liệu | 10/10 |
| Thiết kế strategy | 15/15 |
| Chất lượng retrieval | 10/10 |
| Chuẩn bị demo | 5/5 |
| **Tổng phần nhóm** | **40/40** |
