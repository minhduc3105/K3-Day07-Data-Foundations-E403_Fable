# Báo Cáo Nhóm — Lab 7: Embedding & Vector Store

**Nhóm:** Fable

**Thành viên:** Lã Minh Đức — 2A02601261; Lâm Việt Hoàng — 2A202601067; Trần Huy Hoàng — 2A202601709; Hoàng Tuấn Trung — 2A202601807
**Ngày:** 03/08/2026

> **Nộp 1 bản / nhóm.** Phần cá nhân (hướng tiếp cận, kết quả riêng, dự đoán…) mỗi thành viên nộp riêng trong báo cáo cá nhân. Chi tiết thang điểm: `docs/SCORING.md`.

**Tổng điểm phần nhóm: 40** = Lựa chọn tài liệu (10) + Thiết kế chiến lược (15) + Chất lượng truy xuất (10) + Thuyết trình (5).

---

## 1. Lựa chọn tài liệu (Document Set Quality) — Nhóm (10 điểm)

### Phạm vi bộ tài liệu (Scope)

**Chủ đề (cố định theo lớp K3):** Dịch vụ / quy định đại học (đăng ký môn, học phí, học bổng, thư viện, ký túc xá…).

**Phạm vi cụ thể nhóm tập trung:**

> Thông báo học vụ cho sinh viên VNU/UET: khảo sát và đăng ký học kỳ phụ, học phần điều kiện, lịch thi học kỳ Hè 2025–2026, cùng thông báo VNU-TESTS.

### Danh sách tài liệu (Data Inventory)

| #   | Tên tài liệu                                       | Nguồn (Source URL)                                       | Ngày lấy / Phiên bản                 | Số ký tự | Metadata đã gán                                                                             |
| --- | -------------------------------------------------- | -------------------------------------------------------- | ------------------------------------ | -------: | ------------------------------------------------------------------------------------------- |
| 1   | Kế hoạch thi VNU-TESTS tháng 7/2026                | `https://student.ulis.vnu.edu.vn/chuyenmuc/vnu-tests/`   | 03/08/2026; 1135/TB-ĐHNN, 02/07/2026 |    1.499 | `doc_id`, `audience=all`, `department=ulis`, `category=language-assessment`                 |
| 2   | Dự kiến lịch thi kết thúc học phần HK Hè 2025–2026 | `https://uet.vnu.edu.vn/category/tin-tuc/tin-sinh-vien/` | 03/08/2026; 1720/ĐT, 23/07/2026      |    1.051 | `doc_id`, `audience=student`, `department=academic-affairs`, `category=summer-exam`         |
| 3   | Khảo sát nhu cầu học học kỳ phụ 2025–2026          | `https://uet.vnu.edu.vn/category/tin-tuc/tin-sinh-vien/` | 03/08/2026; 973/ĐHCN-ĐT, 14/05/2026  |    1.144 | `doc_id`, `audience=student`, `department=academic-affairs`, `category=course-registration` |
| 4   | Hoàn thiện các học phần điều kiện HK phụ 2025–2026 | `https://uet.vnu.edu.vn/category/tin-tuc/tin-sinh-vien/` | 03/08/2026; 1182/ĐHCN-ĐT, 29/05/2026 |    1.316 | `doc_id`, `audience=student`, `department=academic-affairs`, `category=conditional-courses` |
| 5   | Kiểm tra kết quả đăng ký học HK phụ 2025–2026      | `https://uet.vnu.edu.vn/category/tin-tuc/tin-sinh-vien/` | 03/08/2026; 1557/ĐHCN-ĐT, 02/07/2026 |    1.126 | `doc_id`, `audience=student`, `department=academic-affairs`, `category=course-registration` |

**Danh sách kiểm tra quản trị dữ liệu (Data governance checklist):**

- [x] Tập tài liệu (corpus) chỉ chứa nguồn công khai/được phép dùng và không chứa dữ liệu cá nhân, thông tin đăng nhập hoặc tài liệu nội bộ.
- [x] Mỗi tài liệu có `source_url`, `retrieved_at`, `document_version` (hoặc ngày hiệu lực) trong metadata.
- [x] `data/vnu/sources.csv` ánh xạ một-một file Markdown với URL nguồn, ngày lấy và phiên bản.

### Cấu trúc Metadata (Metadata Schema)

| Trường metadata    | Kiểu  | Ví dụ giá trị                        | Tại sao hữu ích cho truy xuất (retrieval)?                                       |
| ------------------ | ----- | ------------------------------------ | -------------------------------------------------------------------------------- |
| `doc_id`           | chuỗi | `summer-registration-results-2026`   | Truy vết tài liệu gốc, đối chiếu evidence và xóa toàn bộ chunk của một tài liệu. |
| `source_url`       | URL   | URL trang thông báo UET/ULIS         | Cho phép kiểm chứng provenance của câu trả lời.                                  |
| `retrieved_at`     | ngày  | `2026-08-03`                         | Cho biết thời điểm thu thập nguồn công khai.                                     |
| `document_version` | chuỗi | `1557/ĐHCN-ĐT, 2026-07-02`           | Phân biệt các thông báo/hạn chót theo phiên bản.                                 |
| `audience`         | chuỗi | `student`, `all`                     | Lọc văn bản chỉ áp dụng cho sinh viên.                                           |
| `department`       | chuỗi | `academic-affairs`, `ulis`           | Hạn chế nhiễu giữa đơn vị ban hành.                                              |
| `category`         | chuỗi | `course-registration`, `summer-exam` | Lọc theo loại dịch vụ học vụ trước khi xếp hạng.                                 |
| `semester`         | chuỗi | `summer-2025-2026`                   | Tách thông báo của học kỳ phụ khỏi các học kỳ khác.                              |

---

## 2. Thiết kế chiến lược (Strategy Design) — Nhóm (15 điểm)

> Mỗi thành viên thử **một chiến lược khác nhau** trên cùng bộ tài liệu; nhóm tổng hợp và so sánh ở đây. Cấu hình đánh giá chung: `top_k=3`, embedding `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, corpus `data/vnu/`.

### Phân tích đường cơ sở (Baseline Analysis)

Chạy `ChunkingStrategyComparator().compare()` trên ba tài liệu đại diện, sau khi bỏ YAML front matter:

| Tài liệu                | Chiến lược (Strategy)            | Số lượng Chunk | Độ dài trung bình | Giữ được ngữ cảnh không?                                |
| ----------------------- | -------------------------------- | -------------: | ----------------: | ------------------------------------------------------- |
| Khảo sát nhu cầu HK phụ | FixedSizeChunker (`fixed_size`)  |              2 |             399,5 | Có overlap nhưng có thể cắt giữa hướng dẫn và hạn chót. |
| Khảo sát nhu cầu HK phụ | SentenceChunker (`by_sentences`) |              4 |             185,8 | Giữ câu trọn vẹn, nhưng nhiều chunk ngắn.               |
| Khảo sát nhu cầu HK phụ | RecursiveChunker (`recursive`)   |              2 |             373,5 | Giữ được khối hướng dẫn cùng ngữ cảnh.                  |
| Học phần điều kiện      | FixedSizeChunker (`fixed_size`)  |              2 |             480,0 | Có nguy cơ tách điều kiện khỏi thời hạn.                |
| Học phần điều kiện      | SentenceChunker (`by_sentences`) |              2 |             453,0 | Giữ câu, ít phản ánh cấu trúc mục.                      |
| Học phần điều kiện      | RecursiveChunker (`recursive`)   |              3 |             302,0 | Tách được các mục GDQPAN/GDTC và KNBT.                  |
| Kết quả đăng ký HK phụ  | FixedSizeChunker (`fixed_size`)  |              2 |             392,5 | Phần lớp bị hủy có thể rơi ở mép chunk.                 |
| Kết quả đăng ký HK phụ  | SentenceChunker (`by_sentences`) |              2 |             366,0 | Dễ đọc, phụ thuộc vào dấu câu.                          |
| Kết quả đăng ký HK phụ  | RecursiveChunker (`recursive`)   |              2 |             366,5 | Giữ thông báo và hướng dẫn gần nhau.                    |

### Chiến lược của từng thành viên

**Thành viên 1 — Lâm Việt Hoàng**

- **Loại chiến lược:** FixedSize.
- **Mô tả & lý do chọn cho chủ đề này:** Dùng `FixedSizeChunker(chunk_size=500, overlap=50)` làm baseline. Cấu hình đơn giản, dễ tái lập và overlap 50 ký tự giúp giảm nguy cơ mất hạn chót hoặc hành động ở ranh giới hai chunk; đổi lại nó không nhận biết đoạn/mục của văn bản.

**Thành viên 2 — Hoàng Tuấn Trung**

- **Loại chiến lược:** Sentence.
- **Mô tả & lý do chọn:** Dùng `SentenceChunker(max_sentences_per_chunk=3)` để giữ trọn câu chỉ dẫn như các bước StudentHub và câu chứa hạn chót. Đây là đối chứng cho việc xem ranh giới câu có giúp hơn cách cắt theo ký tự hay không.

**Thành viên 3 — Lã Minh Đức**

- **Loại chiến lược:** Recursive.
- **Mô tả & lý do chọn:** Ưu tiên đoạn văn, dòng, câu rồi từ; phù hợp với Markdown học vụ có đoạn hướng dẫn và danh sách điều kiện. Chỉ cắt cứng khi không còn separator phù hợp, nên tăng khả năng một chunk chứa đủ điều kiện và thời hạn.
- **Code snippet:**

```python
chunker = RecursiveChunker(
    separators=["\n\n", "\n", ". ", " ", ""],
    chunk_size=500,
)
```

**Thành viên 4 — Trần Huy Hoàng**

- **Loại chiến lược:** Custom Heading/section + Recursive fallback.
- **Mô tả & lý do chọn:** Tách trước tại heading Markdown, sau đó dùng Recursive cho section dài và gắn heading vào từng mảnh. Cách này hữu ích khi tiêu đề mang ý nghĩa như “Đăng ký”, “Lịch thi” hoặc “Lớp bị hủy”; section chỉ có tiêu đề được loại để tránh chiếm top-k mà không có evidence.
- **Code snippet (nếu custom):**

```python
chunker = HeadingSectionChunker(chunk_size=500)
# Section dài được tách tiếp bằng RecursiveChunker.
```

### So Sánh Giữa Các Thành Viên

| Thành viên       | Chiến lược (Strategy)       | Điểm truy xuất (/10) | Điểm mạnh                                          | Điểm yếu                                                |
| ---------------- | --------------------------- | -------------------: | -------------------------------------------------- | ------------------------------------------------------- |
| Lâm Việt Hoàng   | FixedSize 500, overlap 50   |              10 / 10 | Baseline rõ ràng, ổn định, có ngữ cảnh chồng lấp.  | Không nhận biết ranh giới ý nghĩa; bỏ lỡ evidence KNBT. |
| Hoàng Tuấn Trung | Sentence, 3 câu/chunk       |              10 / 10 | Giữ nguyên câu hướng dẫn và hạn chót.              | Chunk có thể quá ngắn hoặc lệ thuộc dấu câu.            |
| Lã Minh Đức      | Recursive 500               |              10 / 10 | Cân bằng ngữ cảnh, kích thước và số chunk.         | Cần chọn separator phù hợp với định dạng văn bản.       |
| Trần Huy Hoàng   | Heading/section + Recursive |              10 / 10 | Giữ tiêu đề đi với nội dung; dễ truy vết theo mục. | Cần làm sạch heading không có ngữ nghĩa/section rỗng.   |

**Chiến lược nào tốt nhất cho chủ đề này? Tại sao?**

> Recursive là lựa chọn cân bằng nhất cho corpus VNU: đạt 5/5 evidence trong top-3 nhưng chỉ tạo 13 chunk, ít hơn Heading/section. Heading/section đồng hạng về retrieval khi Markdown có heading tốt; tuy nhiên các thông báo chuyển từ PDF có thể có heading theo số trang hoặc mục rỗng, vì vậy Recursive ổn định hơn để dùng làm strategy mặc định.

---

## 3. Câu hỏi đánh giá & Chất lượng truy xuất (Retrieval Quality) — Nhóm (10 điểm)

### Câu hỏi đánh giá & Câu trả lời chuẩn (nhóm thống nhất)

> **Đúng 5 câu hỏi**, đa dạng, có thể kiểm chứng; **ít nhất 1 câu** cần lọc metadata mới trả lời tốt. Đây là bộ câu hỏi chung cho mọi thành viên chạy.

|   # | Câu hỏi (Query)                                                                                                                              | Câu trả lời chuẩn (Gold Answer)                                                                               | Chunk nào chứa thông tin?                                      |
| --: | -------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
|   1 | VNU-TESTS tháng 7/2026 thi ngày nào và hạn nộp hồ sơ trực tuyến đến khi nào?                                                                 | Thi **25/07/2026**; nộp hồ sơ/lệ phí từ **02/07 đến 07/07/2026**.                                             | `vnu-tests-july-2026` — mục thời gian và đăng ký.              |
|   2 | Trên StudentHub, sinh viên khảo sát nhu cầu học kỳ phụ theo các bước nào?                                                                    | Đăng nhập StudentHub → **Thông tin đào tạo** → **Tư vấn học vụ** → kéo/thả học phần vào học kỳ phụ 2025–2026. | `summer-semester-demand-survey-2026` — mục các bước thực hiện. |
|   3 | Sinh viên chưa hoàn thành KNBT phải đăng ký trước hạn nào?                                                                                   | Điền biểu mẫu trước khi hết ngày **06/06/2026**.                                                              | `conditional-courses-summer-2026` — đoạn về KNBT.              |
|   4 | Với `metadata_filter={"category": "course-registration"}`, sau khi lớp học phần bị hủy, sinh viên đăng ký bổ sung thế nào và trước ngày nào? | Gửi email cho Phòng Đào tạo để vào lớp còn sĩ số, trước **06/07/2026**.                                       | `summer-registration-results-2026` — đoạn lớp học phần bị hủy. |
|   5 | Với `metadata_filter={"audience": "student"}`, lịch thi chính thức HK Hè 2025–2026 được thông báo ngày nào?                                  | **04/08/2026**.                                                                                               | `summer-exam-schedule-2026` — đoạn lịch thi chính thức.        |

### Tổng hợp chất lượng truy xuất của nhóm

> Cách chấm (theo `docs/SCORING.md`): **2 điểm/câu** — top-3 chứa chunk liên quan + agent trả lời đúng (2), có liên quan nhưng thiếu/không ở top-1 (1), không có trong top-3 (0).

|   # | Câu hỏi                                     | Chiến lược tốt nhất cho câu này      | Có chunk liên quan trong top-3? | Ghi chú                                                                              |
| --: | ------------------------------------------- | ------------------------------------ | ------------------------------- | ------------------------------------------------------------------------------------ |
|   1 | Ngày thi và hạn nộp VNU-TESTS               | Cả 4 (rank 1)                        | Có                              | Hai mốc thời gian nằm trong cùng một mục.                                            |
|   2 | Các bước StudentHub                         | Sentence/Recursive/Heading (rank 1)  | Có                              | Recursive giữ đủ chuỗi thao tác; FixedSize cũng có evidence top-1.                   |
|   3 | Hạn KNBT                                    | Sentence/Recursive/Heading           | Có                              | FixedSize không đưa evidence vào top-3; các strategy còn lại có evidence ở rank 2–3. |
|   4 | Lớp bị hủy với filter `category`            | Recursive/Heading (rank 1)           | Có                              | Filter thu hẹp candidate set vào đúng loại đăng ký học phần.                         |
|   5 | Ngày công bố lịch thi với filter `audience` | FixedSize/Recursive/Heading (rank 1) | Có                              | Filter loại thông báo VNU-TESTS có `audience=all`.                                   |

**Lọc bằng metadata có giúp ích không? Ở câu hỏi nào?**

> Có. Ở câu 4, `category=course-registration` loại tài liệu lịch thi/VNU-TESTS trước khi rank, giúp chunk có hành động “gửi email cho Phòng Đào tạo” đứng top-1. Ở câu 5, `audience=student` loại nội dung phạm vi `all`; dù có thể không đổi top-1 trong mọi lượt chạy, filter giảm nhiễu và bảo đảm câu trả lời chỉ áp dụng cho sinh viên.

---

## 4. Thuyết trình (Demo) & Bài học nhóm — Nhóm (5 điểm)

**Những phân tích (insights) hay nhất nhóm sẽ trình bày:**

- Cùng một corpus, ranh giới chunk làm thay đổi việc hạn KNBT 06/06/2026 có xuất hiện trong top-3 hay không.
- Metadata filter hoạt động trước vector ranking: filter đúng làm giảm candidate sai phạm vi, không chỉ “cộng điểm” cho kết quả đúng.
- Đúng `doc_id` chưa đủ; cần kiểm tra chính chunk chứa bằng chứng để agent có thể trả lời grounded.

**Bài học rút ra khi so sánh trong nhóm:**

> FixedSize là baseline cần có vì dễ tái lập, nhưng cắt theo ký tự dễ làm tách điều kiện khỏi hạn chót. Sentence cải thiện tính trọn vẹn của câu; Recursive và Heading/section tốt hơn khi câu trả lời trải trên một đoạn/mục. Heading hữu ích nhất khi tiêu đề có ý nghĩa, còn Recursive ít phụ thuộc vào chất lượng định dạng đầu vào hơn.

**Nếu làm lại, nhóm sẽ thay đổi gì trong chiến lược dữ liệu (data strategy)?**

> Nhóm sẽ lưu URL bài đăng/PDF chính xác cho từng thông báo, làm sạch heading từ PDF trước khi chunk và thêm metadata chi tiết như `topic`, `deadline`, `action`. Ngoài ra, nhóm sẽ tạo thêm tài liệu có chủ đề tương tự nhưng `audience` khác để đo định lượng lợi ích của metadata filter.

---

## Tự Đánh Giá (Phần Nhóm)

| Tiêu chí                                 | Điểm tự đánh giá |
| ---------------------------------------- | ---------------: |
| Lựa chọn tài liệu (Document Set Quality) |          10 / 10 |
| Thiết kế chiến lược (Strategy Design)    |          15 / 15 |
| Chất lượng truy xuất (Retrieval Quality) |          10 / 10 |
| Thuyết trình (Demo)                      |            5 / 5 |
| **Tổng phần nhóm**                       |      **40 / 40** |
