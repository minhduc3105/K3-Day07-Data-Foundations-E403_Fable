# Báo cáo nhóm - Lab 7: Embedding & Vector Store

**Nhóm:** Fable
**Thành viên:**

- Lã Minh Đức — 2A202601261
- Lâm Việt Hoàng — 2A202601067
- Trần Huy Hoàng — 2A202601709
- Hoàng Tuấn Trung — 2A202601807

**Ngày:** 2026-08-03

## 1. Lựa chọn tài liệu (Document Set Quality)

### Phạm vi bộ tài liệu

Nhóm xây dựng knowledge base về **thông báo học vụ, đăng ký học kỳ phụ và lịch thi cho sinh viên VNU/UET trong năm học 2025-2026**, kèm một thông báo VNU-TESTS có liên quan tới chuẩn đầu ra ngoại ngữ của sinh viên ĐHQGHN.

### Danh sách tài liệu

| #   | Tên tài liệu                                       | Nguồn                                            | Ngày lấy / phiên bản                  | Số ký tự | Metadata chính                                                    |
| --- | -------------------------------------------------- | ------------------------------------------------ | ------------------------------------- | -------: | ----------------------------------------------------------------- |
| 1   | Kế hoạch thi VNU-TESTS tháng 7/2026                | `student.ulis.vnu.edu.vn/chuyenmuc/vnu-tests/`   | 2026-08-03 / 1135/TB-ĐHNN, 2026-07-02 |    1.168 | `audience=all`, `department=ulis`, `category=language-assessment` |
| 2   | Dự kiến lịch thi kết thúc học phần HK Hè 2025-2026 | `uet.vnu.edu.vn/category/tin-tuc/tin-sinh-vien/` | 2026-08-03 / 1720/ĐT, 2026-07-23      |      676 | `audience=student`, `category=summer-exam`                        |
| 3   | Khảo sát nhu cầu học học kỳ phụ 2025-2026          | `uet.vnu.edu.vn/category/tin-tuc/tin-sinh-vien/` | 2026-08-03 / 973/ĐHCN-ĐT, 2026-05-14  |      749 | `audience=student`, `category=course-registration`                |
| 4   | Hoàn thiện các học phần điều kiện HK phụ 2025-2026 | `uet.vnu.edu.vn/category/tin-tuc/tin-sinh-vien/` | 2026-08-03 / 1182/ĐHCN-ĐT, 2026-05-29 |      910 | `audience=student`, `category=conditional-courses`                |
| 5   | Kiểm tra kết quả đăng ký học HK phụ 2025-2026      | `uet.vnu.edu.vn/category/tin-tuc/tin-sinh-vien/` | 2026-08-03 / 1557/ĐHCN-ĐT, 2026-07-02 |      735 | `audience=student`, `category=course-registration`                |

PDF gốc được giữ trong `data/vnu/`; nội dung đã làm sạch và nạp bởi pipeline nằm trong 5 file `.md` cùng thư mục. `sources.csv` ghi mapping giữa file, nguồn, ngày lấy và phiên bản. Corpus chỉ chứa thông báo công khai của VNU/UET/ULIS, không có dữ liệu đăng nhập hoặc hồ sơ sinh viên.

### Cấu trúc metadata

| Trường             | Kiểu  | Ví dụ                                                    | Tác dụng                                                               |
| ------------------ | ----- | -------------------------------------------------------- | ---------------------------------------------------------------------- |
| `doc_id`           | chuỗi | `summer-exam-schedule-2026`                              | Định danh ổn định; dùng để truy vết và xóa toàn bộ chunk của tài liệu. |
| `source_url`       | URL   | `https://uet.vnu.edu.vn/category/tin-tuc/tin-sinh-vien/` | Cho phép kiểm tra nguồn công khai và đối chiếu văn bản gốc.            |
| `retrieved_at`     | ngày  | `2026-08-03`                                             | Cho biết thời điểm nhóm thu thập.                                      |
| `document_version` | chuỗi | `1720/ĐT, 2026-07-23`                                    | Phân biệt các thông báo theo số văn bản/ngày ban hành.                 |
| `audience`         | chuỗi | `student`, `all`                                         | Lọc các câu hỏi chỉ áp dụng cho sinh viên.                             |
| `department`       | chuỗi | `academic-affairs`, `ulis`                               | Hạn chế nhiễu giữa Phòng Đào tạo UET và ĐHNN.                          |
| `category`         | chuỗi | `summer-exam`, `conditional-courses`                     | Lọc theo loại dịch vụ học vụ.                                          |
| `semester`         | chuỗi | `summer-2025-2026`                                       | Tách thông báo của học kỳ phụ khỏi học kỳ/năm khác.                    |

## 2. Thiết kế chiến lược (Strategy Design)

### Phân tích đường cơ sở

Đã chạy `ChunkingStrategyComparator().compare(..., chunk_size=500)` với ba tài liệu đại diện.

| Tài liệu                | Chiến lược | Số chunk | Độ dài TB | Nhận xét mạch lạc                           |
| ----------------------- | ---------- | -------: | --------: | ------------------------------------------- |
| Khảo sát nhu cầu HK phụ | FixedSize  |        2 |     399,5 | Có thể cắt giữa phần hướng dẫn và thời hạn. |
| Khảo sát nhu cầu HK phụ | Sentence   |        4 |     185,8 | Câu trọn vẹn nhưng nhiều chunk ngắn.        |
| Khảo sát nhu cầu HK phụ | Recursive  |        2 |     373,5 | Giữ được khối hướng dẫn và ngữ cảnh.        |
| Học phần điều kiện      | FixedSize  |        2 |     480,0 | Ít chunk nhưng phần dài gần ngưỡng.         |
| Học phần điều kiện      | Sentence   |        2 |     453,0 | Giữ câu, ít tôn trọng tiêu đề/mục.          |
| Học phần điều kiện      | Recursive  |        3 |     302,0 | Tách được mục GDQPAN/GDTC và KNBT.          |
| Kết quả đăng ký HK phụ  | FixedSize  |        2 |     392,5 | Phần lớp bị hủy có thể nằm ở mép chunk.     |
| Kết quả đăng ký HK phụ  | Sentence   |        2 |     366,0 | Dễ đọc nhưng phụ thuộc dấu câu.             |
| Kết quả đăng ký HK phụ  | Recursive  |        2 |     366,5 | Giữ thông báo và phần hướng dẫn gần nhau.   |

### Các cấu hình được so sánh

| Thành viên / cấu hình                  | Tham số                                                      | Lý do                                                                                    |
| -------------------------------------- | ------------------------------------------------------------ | ---------------------------------------------------------------------------------------- |
| **Lâm Việt Hoàng — FixedSize**         | `chunk_size=500`, `overlap=50`                               | Đường cơ sở ổn định, giữ một phần ngữ cảnh ở ranh giới.                                  |
| **Trần Huy Hoàng — Sentence**          | `max_sentences_per_chunk=3`                                  | Ưu tiên câu hoàn chỉnh, phù hợp thông báo ngắn.                                          |
| **Lã Minh Đức — Recursive**            | `separators=["\n\n", "\n", ". ", " ", ""]`, `chunk_size=500` | Ưu tiên đoạn, dòng rồi câu; hợp với Markdown đã làm sạch.                                |
| **Hoàng Tuấn Trung — Heading/section** | Cắt tại `#`, `##`; phần dài dùng `RecursiveChunker(500)`     | Đáp ứng yêu cầu K3 về thử theo heading/section và giữ tiêu đề gắn với quy định bên dưới. |

Script tái lập: `scripts/evaluate_vnu.py`.

| Thành viên       | Chiến lược      | Số chunk toàn corpus | Query có chunk đúng trong top-3 | Điểm retrieval |
| ---------------- | --------------- | -------------------: | ------------------------------: | -------------: |
| Lâm Việt Hoàng   | FixedSize       |                   11 |                           4 / 5 |         8 / 10 |
| Trần Huy Hoàng   | Sentence        |                   14 |                           5 / 5 |        10 / 10 |
| Lã Minh Đức      | Recursive       |                   13 |                           5 / 5 |        10 / 10 |
| Hoàng Tuấn Trung | Heading/section |                   14 |                           5 / 5 |        10 / 10 |

Heading/section và Recursive đồng hạng về recall top-3. Heading/section thường đưa chunk đúng lên cao hơn nhờ tiêu đề đi cùng nội dung, còn Recursive tiết kiệm một chunk và không phụ thuộc hoàn toàn vào Markdown chuẩn. Nhóm chọn Recursive cho báo cáo cá nhân của Lã Minh Đức, đồng thời giữ heading/section làm phương án mở rộng cho corpus có nhiều quy định phân mục.

## 3. Câu hỏi đánh giá & Chất lượng truy xuất

### Bộ 5 benchmark queries và gold answers

| #   | Câu hỏi                                                                                                                                            | Gold answer                                                                                                   | Tài liệu/chunk liên quan                                        |
| --- | -------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| 1   | VNU-TESTS tháng 7/2026 thi ngày nào và hạn nộp hồ sơ trực tuyến đến khi nào?                                                                       | Thi ngày **25/07/2026**; nộp hồ sơ/lệ phí từ **02/07 đến 07/07/2026**.                                        | `vnu-tests-july-2026`, mục “Thời gian và đăng ký”.              |
| 2   | Trên StudentHub, sinh viên khảo sát nhu cầu học kỳ phụ theo các bước nào?                                                                          | Đăng nhập StudentHub → **Thông tin đào tạo → Tư vấn học vụ** → kéo/thả học phần vào mục học kỳ phụ 2025-2026. | `summer-semester-demand-survey-2026`, mục “Các bước thực hiện”. |
| 3   | Sinh viên chưa hoàn thành KNBT phải đăng ký trước hạn nào?                                                                                         | Đăng ký biểu mẫu trước khi hết ngày **06/06/2026**.                                                           | `conditional-courses-summer-2026`, đoạn về KNBT.                |
| 4   | Với `metadata_filter={"category": "course-registration"}`, sau khi lớp học phần bị hủy, sinh viên đăng ký bổ sung bằng cách nào và trước ngày nào? | Đăng ký bổ sung vào lớp còn sĩ số bằng cách gửi email cho Phòng Đào tạo, trước **06/07/2026**.                | `summer-registration-results-2026`, đoạn “lớp học phần bị hủy”. |
| 5   | Với `metadata_filter={"audience": "student"}`, lịch thi chính thức HK Hè 2025-2026 được thông báo ngày nào?                                        | **04/08/2026**.                                                                                               | `summer-exam-schedule-2026`, đoạn phản hồi/lịch thi chính thức. |

### Kết quả retrieval

Các lượt chạy dùng `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, top-k = 3. Agent được kiểm tra theo nguyên tắc grounding: gold answer chỉ được tóm tắt khi chunk liên quan hiện trong context top-3.

| #   | Chiến lược có thứ hạng tốt                      | Chunk liên quan trong top-3? | Ghi chú                                                                            |
| --- | ----------------------------------------------- | ---------------------------- | ---------------------------------------------------------------------------------- |
| 1   | Cả 4 chiến lược (rank 1)                        | Có                           | Thời gian và hạn nộp nằm cùng một mục.                                             |
| 2   | Recursive/Sentence/Heading (rank 1)             | Có                           | Recursive giữ mục hướng dẫn đầy đủ.                                                |
| 3   | FixedSize/Heading/Recursive (rank 2)            | Có                           | Cụm “KNBT” là từ viết tắt, nên không luôn ở top-1.                                 |
| 4   | Recursive/Heading (rank 1, có filter)           | Có                           | Lọc `category=course-registration` đưa chunk chứa hành động “gửi email” lên top-1. |
| 5   | FixedSize/Recursive/Heading (rank 1, có filter) | Có                           | Metadata loại nhiễu VNU-TESTS có `audience=all`.                                   |

Lọc metadata giúp ích cho query 5: không lọc, top-3 có một chunk VNU-TESTS (`audience=all`) ở vị trí 3; khi lọc `audience=student`, chunk này được loại và thay bằng thông báo học vụ cho sinh viên. Filter không đổi top-1 trong lượt chạy này, nhưng giảm nhiễu và minh họa đúng phạm vi áp dụng của văn bản.

### Failure analysis

Ở lượt chạy ban đầu không lọc với Recursive, câu 4 từng không đưa chunk “lớp học phần bị hủy” vào top-3 vì query dùng từ “lớp bị hủy” ngắn, trong khi chunk có cả thông tin cổng tra cứu và thời khóa biểu. Đây là rủi ro của chunk dài và truy vấn ngắn. Lọc `category=course-registration` đưa đúng document lên top-1; cải thiện tiếp theo là tách riêng phần “lớp bị hủy” theo heading/section hoặc thêm metadata `topic=cancelled-class`.

## 4. Demo & bài học nhóm

**Các insight demo:**

- Không chỉ số chunk mà ranh giới chunk quyết định khả năng lấy đúng câu hành động/hạn chót.
- Recursive cân bằng số chunk và ngữ cảnh; heading/section hữu ích khi văn bản có cấu trúc Markdown rõ.
- Metadata `audience` loại được nhiễu giữa thông báo học vụ cho sinh viên và thông báo VNU-TESTS có phạm vi rộng.

**Bài học rút ra:**

Cùng một corpus, các chiến lược đều đạt recall top-3 cao nhưng khác nhau về thứ hạng. Sentence thường tốt với câu hỏi cần một chỉ dẫn ngắn; Recursive/Heading tốt khi câu trả lời nằm trong một mục gồm tiêu đề, hướng dẫn và thời hạn.

**Nếu làm lại:**

Nhóm sẽ lưu URL bài đăng/PDF gốc cho từng văn bản, bổ sung metadata theo chủ đề chi tiết hơn (`deadline`, `action`, `topic`) và chuẩn hóa tiêu đề từ PDF trước khi chunk. Điều này làm các câu về hạn chót hoặc lớp bị hủy ít phụ thuộc vào cách diễn đạt của query.

## Tự đánh giá (Phần nhóm)

| Tiêu chí             | Điểm tự đánh giá |
| -------------------- | ---------------: |
| Lựa chọn tài liệu    |          10 / 10 |
| Thiết kế chiến lược  |          15 / 15 |
| Chất lượng truy xuất |          10 / 10 |
| Thuyết trình         |            5 / 5 |
| **Tổng phần nhóm**   |      **40 / 40** |
