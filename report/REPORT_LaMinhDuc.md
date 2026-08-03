# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** Lã Minh Đức
**Mã SV** 2A202601261
**Nhóm:** B4 - 1
**Ngày:** 2026-08-03

> Phần 5 dùng corpus `data/vnu`, 5 benchmark queries chung trong `REPORT_NHOM.md` và local multilingual embedder `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.

## 1. Khởi động — Cá nhân

### Độ tương tự Cosine

**Độ tương tự cosine cao nghĩa là gì?**
Hai embedding có hướng gần nhau, nên hai đoạn văn có xu hướng nói về cùng chủ đề hoặc ý nghĩa tương tự. Điểm cao không khẳng định hai câu giống hệt nhau, mà cho thấy mô hình biểu diễn chúng gần nhau trong không gian vector.

**Ví dụ có độ tương tự CAO:**

- Câu A: “Sinh viên đăng ký học phần trực tuyến.”
- Câu B: “Người học đăng ký môn học trên cổng thông tin.”
- Lý do: Cả hai đều diễn tả việc sinh viên đăng ký môn/học phần qua hệ thống trực tuyến.

**Ví dụ có độ tương tự THẤP:**

- Câu A: “Học phí được thanh toán theo học kỳ.”
- Câu B: “Ký túc xá nằm ở phía đông khuôn viên.”
- Lý do: Một câu nói về tài chính, câu còn lại nói về vị trí cơ sở vật chất.

**Vì sao ưu tiên cosine similarity hơn Euclidean distance cho text embeddings?**
Cosine đo góc giữa hai vector nên tập trung vào hướng/ngữ nghĩa và ít bị ảnh hưởng bởi độ lớn vector. Điều này phù hợp với embeddings vì độ dài văn bản hoặc chuẩn hoá vector có thể làm khoảng cách Euclid thay đổi mà không phản ánh đúng mức độ liên quan.

### Bài toán tính toán Chunking

**Tài liệu 10.000 ký tự, `chunk_size=500`, `overlap=50`:**

`ceil((10.000 - 50) / (500 - 50)) = ceil(9.950 / 450) = ceil(22,11) = 23 chunks`.

**Nếu overlap tăng lên 100:**
`ceil((10.000 - 100) / (500 - 100)) = ceil(9.900 / 400) = 25 chunks`. Overlap lớn hơn tạo thêm hai chunk và giữ nhiều ngữ cảnh ở ranh giới hơn, nhờ đó giảm nguy cơ cắt mất thông tin liên quan giữa hai đoạn; đổi lại số vector, chi phí lưu trữ và thời gian tìm kiếm đều tăng.

## 2. Hướng tiếp cận của tôi

### Chiến lược chunking tôi chọn

Tôi chọn `RecursiveChunker` với cấu hình:

```python
chunker = RecursiveChunker(
    separators=["\n\n", "\n", ". ", " ", ""],
    chunk_size=500,
)
```

Thứ tự này ưu tiên giữ nguyên đoạn văn và dòng trước khi phải cắt nhỏ hơn. Đây là lựa chọn phù hợp với tài liệu quy định đại học vì nội dung trong cùng đoạn thường thuộc cùng một mục; chuỗi rỗng chỉ được dùng làm phương án cuối khi một đoạn đơn lẻ vẫn dài hơn 500 ký tự.

### Các hàm Chunking

**`SentenceChunker.chunk`**
Tôi dùng regex `(?<=[.!?])\s+` để tách sau dấu kết thúc câu và giữ dấu câu ở cuối câu trước. Các câu rỗng/whitespace được loại bỏ, sau đó các câu được gom theo `max_sentences_per_chunk`; câu cuối không có khoảng trắng sau dấu câu vẫn được giữ nguyên.

**`RecursiveChunker.chunk` / `_split`**
Với chiến lược tôi chọn, thuật toán chọn dấu phân cách đầu tiên theo thứ tự ưu tiên có xuất hiện trong đoạn (`\n\n`, `\n`, `. `, khoảng trắng, rồi đến chuỗi rỗng), ghép các phần nhỏ trở lại đến giới hạn 500 ký tự. Phần nào vẫn quá dài được gọi đệ quy với các dấu phân cách ưu tiên thấp hơn. Base case là đoạn đã không vượt `chunk_size`; nếu dùng chuỗi rỗng, thuật toán cắt theo ký tự với kích thước cố định.

### Lớp `EmbeddingStore`

**`add_documents` + `search`**
Mỗi `Document` được chuẩn hoá thành record gồm `id`, `content`, `metadata`, `embedding`; nếu metadata thiếu thì thêm `doc_id` để hỗ trợ xóa/lọc. Store dùng ChromaDB khi khả dụng, nếu không sẽ lưu record trong bộ nhớ. Tìm kiếm nhúng query rồi xếp hạng giảm dần theo dot product với vector của từng record (với Chroma cosine score được quy đổi để điểm lớn hơn là tốt hơn).

**`search_with_filter` + `delete_document`**
Việc lọc diễn ra trước khi xếp hạng: một record chỉ là ứng viên khi mọi cặp khóa–giá trị trong `metadata_filter` khớp metadata của nó. Xóa dựa trên `metadata['doc_id']`, vì một tài liệu sau ingest có thể gồm nhiều chunk; hàm trả về `True` chỉ khi đã có ít nhất một chunk bị xóa.

### Tác tử `KnowledgeBaseAgent`

**`answer`**
Agent lấy `top_k` chunk từ store, gắn từng chunk vào phần “Ngữ cảnh” có đánh số, rồi gửi prompt cùng câu hỏi tới `llm_fn`. Prompt yêu cầu chỉ trả lời dựa trên context và nói rõ khi context không đủ để hạn chế việc suy đoán/hallucination.

## 3. Hoàn thiện code

### Kết quả kiểm thử

```text
$ pytest tests/ -v
============================= 42 passed in 0.48s =============================
```

**Số lượng bài test vượt qua (pass):** 42 / 42

## 4. Dự đoán độ tương tự (Similarity Predictions)

Các kết quả dưới đây dùng `MockEmbedder` mặc định của lab và `compute_similarity()`. Mock embedder được tạo quyết định theo toàn bộ chuỗi, nên chỉ phù hợp để kiểm thử code, không phản ánh chất lượng ngữ nghĩa tiếng Việt như embedding model thật.

| Cặp | Câu A                                   | Câu B                                            | Dự đoán | Điểm thực tế | Đúng?                      |
| --- | --------------------------------------- | ------------------------------------------------ | ------- | -----------: | -------------------------- |
| 1   | Sinh viên đăng ký học phần trực tuyến.  | Người học đăng ký môn học trên cổng thông tin.   | cao     |      -0,1296 | Không                      |
| 2   | Thư viện cho mượn sách trong 14 ngày.   | Thời hạn mượn tài liệu của thư viện là hai tuần. | cao     |       0,1921 | Có (cao nhất trong 5 cặp)  |
| 3   | Học phí được thanh toán theo học kỳ.    | Ký túc xá nằm ở phía đông khuôn viên.            | thấp    |      -0,2740 | Có (thấp nhất trong 5 cặp) |
| 4   | Hồ sơ học bổng cần nộp trước hạn.       | Đơn xin học bổng phải gửi đúng thời hạn.         | cao     |      -0,2196 | Không                      |
| 5   | Giảng viên cập nhật điểm trên hệ thống. | Căn tin phục vụ bữa trưa cho sinh viên.          | thấp    |      -0,0508 | Có                         |

**Kết quả bất ngờ nhất** là cặp 4: hai câu gần như đồng nghĩa nhưng điểm lại âm. Điều này xác nhận cảnh báo của đề bài: mock embedding là vector giả lập xác định theo chuỗi, không mã hoá ý nghĩa. Khi benchmark retrieval của nhóm, cần dùng `EMBEDDING_PROVIDER=local` thay vì dùng các điểm trên để kết luận về chiến lược chunking.

## 5. Kết quả truy xuất của tôi (Competition Results)

Cấu hình chạy: `RecursiveChunker(separators=["\n\n", "\n", ". ", " ", ""], chunk_size=500)`, `top_k=3`, local multilingual embedder. Các câu trả lời dưới đây là tóm tắt có căn cứ từ context top-3 mà `KnowledgeBaseAgent` đưa vào prompt.

| # | Câu hỏi (Query) | Top-1 chunk (tóm tắt) | Score | Liên quan? | Câu trả lời Agent (tóm tắt) |
|---:|---|---|---:|---|---|
| 1 | VNU-TESTS tháng 7/2026 thi ngày nào và hạn nộp hồ sơ đến khi nào? | Kế hoạch VNU-TESTS tháng 7/2026. | 0,6680 | Có, top-1 | Thi 25/07/2026; hồ sơ/lệ phí từ 02/07 đến 07/07/2026. |
| 2 | Khảo sát nhu cầu học kỳ phụ trên StudentHub theo các bước nào? | Thông báo khảo sát StudentHub. | 0,5258 | Có, top-3 | Đăng nhập → Thông tin đào tạo → Tư vấn học vụ → kéo/thả học phần vào mục học kỳ phụ. |
| 3 | Sinh viên chưa hoàn thành KNBT phải đăng ký trước hạn nào? | Dự kiến lịch thi HK Hè; chunk đúng về KNBT ở top-3. | 0,2980 | Có, top-3 | Điền biểu mẫu trước khi hết ngày 06/06/2026. |
| 4 | Với `category=course-registration`, lớp bị hủy đăng ký bổ sung thế nào và trước ngày nào? | Thông báo kết quả đăng ký HK phụ. | 0,2524 | Có, top-1 | Gửi email cho Phòng Đào tạo để vào lớp còn sĩ số, trước 06/07/2026. |
| 5 | Với `audience=student`, lịch thi chính thức HK Hè được thông báo ngày nào? | Thông báo dự kiến lịch thi HK Hè. | 0,5540 | Có, top-2 | Lịch thi chính thức được thông báo ngày 04/08/2026. |

**Bao nhiêu câu hỏi trả về chunk có liên quan trong top-3?** 5 / 5.

**Điều tôi học được từ phần so sánh:**
Chunk theo heading/section đưa chunk đúng lên cao hơn ở các văn bản có tiêu đề rõ, còn Recursive có ít chunk hơn nhưng vẫn đạt 5/5 top-3 trên corpus này. Metadata không thay thế semantic search, nhưng `audience` và `category` loại được tài liệu nhiễu khi câu hỏi có phạm vi cụ thể.

## Tự đánh giá (Phần cá nhân)

| Tiêu chí                                        |        Điểm tự đánh giá |
| ----------------------------------------------- | ----------------------: |
| Khởi động (Warm-up)                             |                   5 / 5 |
| Hướng tiếp cận của tôi (My Approach)            |                 10 / 10 |
| Hoàn thiện code (Core Implementation — tests)   |                 30 / 30 |
| Dự đoán độ tương tự (Similarity Predictions)    |                   5 / 5 |
| Kết quả truy xuất của tôi (Competition Results) | 10 / 10 |
| **Tổng phần cá nhân đã hoàn thành**             | **60 / 60** |
