# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** Trần Huy Hoàng

**MSSV:** 2A202601709

**Nhóm:** Fable

**Ngày:** 03/08/2026

**Tổng điểm phần cá nhân: 60** = Khởi động (5) + Hướng tiếp cận (10) + Hoàn thiện code (30) + Dự đoán độ tương tự (5) + Kết quả truy xuất (10).

---

## 1. Khởi động (Warm-up) — Cá nhân (5 điểm)

### Độ tương tự Cosine (Cosine Similarity)

**Độ tương tự cosine cao nghĩa là gì?**

Hai embedding có cosine similarity cao khi chúng hướng gần giống nhau trong không gian vector; với text, điều này thường cho biết hai đoạn diễn đạt nội dung hoặc ý định gần nhau dù không dùng chính xác cùng từ ngữ.

**Ví dụ có độ tương tự cao:**

- Câu A: “Sinh viên đăng ký học kỳ phụ trên StudentHub.”
- Câu B: “Người học sử dụng StudentHub để chọn các môn học hè.”
- Lý do: Hai câu cùng nói về người học thực hiện đăng ký môn cho học kỳ phụ trên cùng hệ thống.

**Ví dụ có độ tương tự thấp:**

- Câu A: “Lịch thi học kỳ hè được công bố ngày 04/08/2026.”
- Câu B: “Thư viện gia hạn sách cho sinh viên.”
- Lý do: Một câu nói về lịch thi, câu còn lại nói về dịch vụ mượn sách; chỉ có bối cảnh đại học là điểm chung.

**Tại sao cosine similarity thường phù hợp hơn Euclidean distance cho text embedding?**

Cosine tập trung vào hướng của vector, tức mẫu đặc trưng ngữ nghĩa, và ít bị ảnh hưởng bởi độ lớn vector. Euclidean distance đồng thời bị ảnh hưởng bởi cả hướng và độ lớn nên hai đoạn cùng nghĩa nhưng có norm khác nhau vẫn có thể bị đánh giá là xa.

### Bài toán tính toán Chunking

Với tài liệu 10.000 ký tự, `chunk_size=500`, `overlap=50`:

```text
step = 500 - 50 = 450
count = ceil((10000 - 50) / 450)
      = ceil(9950 / 450)
      = ceil(22.111...)
      = 23 chunks
```

Nếu tăng overlap lên 100:

```text
step = 500 - 100 = 400
count = ceil((10000 - 100) / 400)
      = ceil(24.75)
      = 25 chunks
```

Số chunk tăng từ 23 lên 25. Overlap lớn hơn giúp giữ ngữ cảnh ở ranh giới chunk và cho thông tin thêm cơ hội được retrieve, nhưng làm tăng dữ liệu trùng lặp, thời gian embedding, dung lượng lưu trữ và khả năng nhiều chunk gần giống nhau cùng chiếm top-k.

---

## 2. Hướng tiếp cận của tôi (My Approach) — Cá nhân (10 điểm)

### Các hàm chia nhỏ

**`SentenceChunker.chunk`:**

Tôi xử lý text rỗng trước, sau đó dùng regex `(?<=[.!?])\s+` để tách tại khoảng trắng sau dấu kết thúc câu và vẫn giữ dấu câu trong phần đứng trước. Các câu được `strip`, loại phần rỗng, rồi gom tối đa `max_sentences_per_chunk` câu bằng một dấu cách.

**`RecursiveChunker.chunk` / `_split`:**

Thuật toán thử separator theo thứ tự đoạn → dòng → câu → từ → ký tự. Text đủ ngắn là base case đầu; hết separator hoặc gặp separator rỗng thì cắt cứng theo `chunk_size`. Khi split được, các phần nhỏ liền kề được gom tới sát giới hạn; phần vẫn quá dài được gọi đệ quy với danh sách separator đã bớt một mức nên thuật toán luôn tiến gần điều kiện dừng.

**`compute_similarity` và comparator:**

Tôi tính norm bằng `sqrt(dot(v, v))`, trả `0.0` nếu một norm bằng 0 rồi mới chia để tránh `ZeroDivisionError`. Comparator chạy đúng ba strategy, trả `count`, `avg_length`, `chunks`, và chặn phép chia khi text rỗng.

### Lớp EmbeddingStore

**`add_documents` + `search`:**

Tôi chọn nhánh in-memory được codelab cho phép để kết quả nhất quán giữa các máy. Mỗi record có id duy nhất, content, bản sao metadata và embedding; `metadata.doc_id` luôn tồn tại. Search chỉ embed query một lần, tính dot product với từng record, sort score giảm dần rồi cắt `top_k`.

**`search_with_filter` + `delete_document`:**

Filter được thực hiện trước khi rank: record chỉ được giữ nếu mọi cặp key/value trong `metadata_filter` đều khớp. `search` và `search_with_filter` dùng chung `_search_records`. Delete loại toàn bộ record có `metadata['doc_id']` tương ứng, sau đó so kích thước trước/sau để trả `True` hoặc `False`.

### Tác tử KnowledgeBaseAgent

Trong `answer`, agent gọi store lấy top-k chunk, đánh số `[1]`, `[2]`, ... và kèm `doc_id` cùng URL/nguồn. Prompt yêu cầu chỉ dùng context, dẫn số đoạn và nói rõ khi thiếu thông tin. Nếu store rỗng, agent trả thông báo rõ ràng thay vì gọi `llm_fn` vô ích.

### Strategy retrieval cá nhân

Tôi dùng `HeadingSectionChunker(chunk_size=500)` trong `bench.py`: tách theo heading Markdown, sau đó dùng `RecursiveChunker` cho section quá dài và gắn lại heading vào từng mảnh con. Sau lần chạy đầu, tôi phát hiện chunk chỉ có heading chiếm top-k nhưng không có evidence, nên loại section rỗng khỏi index. Thay đổi này giảm số chunk từ 78 xuống 73 và tăng số query có evidence trong top-3 từ 3/5 lên 4/5 mà không đổi corpus, query, gold answer hay embedding model.

---

## 3. Hoàn thiện code (Core Implementation) — Cá nhân (30 điểm)

### Môi trường

- Python: 3.11.15
- pytest: 9.1.1
- Command: `.venv\Scripts\python.exe -m pytest tests -v`

### Kết quả kiểm thử

```text
============================= test session starts =============================
platform win32 -- Python 3.11.15, pytest-9.1.1
rootdir: D:\K3-Day07-Data-Foundations-TranHuyHoang
collected 42 items

tests/test_solution.py ..........................................       [100%]

============================= 42 passed in 0.10s ==============================
```

Output đầy đủ được lưu tại `report/pytest-output.txt`.

**Số lượng test vượt qua:** **42 / 42**

`main.py` cũng đã chạy đầu-cuối với corpus cá nhân và backend local; truy vấn StudentHub trả đúng tài liệu khảo sát nhu cầu học kỳ phụ ở top-1 với score xấp xỉ `0.730`.

---

## 4. Dự đoán độ tương tự (Similarity Predictions) — Cá nhân (5 điểm)

Backend thực tế: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (vector 384 chiều).

| Cặp | Câu A                                            | Câu B                                                           | Dự đoán trước khi chạy | Điểm thực tế | Đúng?                      |
| --- | ------------------------------------------------ | --------------------------------------------------------------- | ---------------------: | -----------: | -------------------------- |
| 1   | Sinh viên đăng ký học kỳ phụ trên StudentHub.    | Người học sử dụng StudentHub để chọn các môn học hè.            |                    Cao |     0.893083 | Có                         |
| 2   | Kỳ thi VNU-TESTS diễn ra ngày 25/7/2026.         | Bài đánh giá năng lực ngoại ngữ được tổ chức cuối tháng 7/2026. |                    Cao |     0.568860 | Có, nhưng thấp hơn dự kiến |
| 3   | Sinh viên cần kiểm tra kết quả đăng ký học.      | Người học phải rà soát các lớp đã đăng ký.                      |                    Cao |     0.726175 | Có                         |
| 4   | Lịch thi học kỳ hè được công bố ngày 04/08/2026. | Thư viện gia hạn sách cho sinh viên.                            |                   Thấp |     0.455256 | Có                         |
| 5   | Các lớp Đại số bị hủy trong học kỳ phụ.          | Thời hạn nộp hồ sơ VNU-TESTS là 07/07/2026.                     |                   Thấp |     0.413832 | Có                         |

**Kết quả bất ngờ nhất:** Cặp 2 cùng nói về một kỳ thi ngoại ngữ và thời điểm gần nhau nhưng chỉ đạt `0.568860`, thấp hơn cặp 1 và 3 khá rõ. Ngược lại, cặp 4 vẫn đạt `0.455256` dù khác chủ đề vì cả hai cùng nằm trong miền dịch vụ sinh viên/đại học. Điều này cho thấy score phụ thuộc cách model biểu diễn toàn bộ ngữ cảnh, không phải thước đo đúng/sai tuyệt đối; cần so sánh tương đối trong cùng corpus.

---

## 5. Kết quả truy xuất của tôi (Competition Results) — Cá nhân (10 điểm)

### Cấu hình cố định

- Corpus: `data/uet_summer_2025_2026/` — 5 tài liệu, 73 chunk.
- Strategy: `HeadingSectionChunker(chunk_size=500)` + recursive fallback.
- Embedding: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.
- Top-k: 3.
- Query 5 dùng `metadata_filter={"audience": "student"}`.
- Evidence đầy đủ: `report/benchmark_results.json`.

| #   | Câu hỏi                                                           | Top-1 chunk                                                               |    Score | Evidence đúng trong top-3? | Kết quả agent/extractive answer                                          |
| --- | ----------------------------------------------------------------- | ------------------------------------------------------------------------- | -------: | -------------------------- | ------------------------------------------------------------------------ |
| 1   | Các bước khảo sát nhu cầu học kỳ phụ trên StudentHub và hạn cuối? | Hướng dẫn StudentHub: vào Tư vấn học vụ, kéo thả học phần, hạn 21/05/2026 | 0.741146 | Có                         | Đủ quy trình và thời hạn từ bằng chứng `[1]`                             |
| 2   | Đợt học ghép GDQPAN nào bao gồm GDTC và thời gian?                | Bảng bốn đợt; ĐH KHTN và ĐH Việt Nhật có GDTC                             | 0.678206 | Có                         | Đủ hai đơn vị và hai khoảng thời gian trong `[1]`                        |
| 3   | Lớp nào bị hủy và hạn đăng ký bổ sung?                            | Chunk hướng dẫn tra cứu/đăng ký bổ sung                                   | 0.745826 | Có                         | Top-1 đúng chủ đề nhưng thiếu danh sách; chunk danh sách nằm trong top-3 |
| 4   | Ngày thi và hạn nộp hồ sơ VNU-TESTS tháng 7/2026?                 | Chunk về đăng ký phúc khảo sau thi                                        | 0.738841 | **Không**                  | Sai section; context không chứa ngày thi và hạn nộp hồ sơ ban đầu        |
| 5   | Sinh viên cần phản hồi về học/đăng ký học kỳ phụ ở đâu?           | Phòng Đào tạo 107-G2, điện thoại và email hỗ trợ                          | 0.551741 | Có                         | Đủ địa điểm, số điện thoại và email trong `[1]`                          |

**Bao nhiêu câu hỏi trả về chunk có evidence liên quan trong top-3?** **4 / 5**

### Chấm theo rubric retrieval

- Q1: 2/2 — evidence đúng ở top-1, trả lời đủ.
- Q2: 2/2 — evidence đúng ở top-1, trả lời đủ.
- Q3: 1/2 — có evidence trong top-3 nhưng top-1/context trả lời chưa đủ danh sách.
- Q4: 0/2 — đúng `doc_id` nhưng sai section; không có evidence trả lời trong top-3.
- Q5: 2/2 — evidence đúng ở top-1 sau filter, trả lời đủ.

**Tổng retrieval cá nhân:** **7 / 10**.

### A/B metadata filter

Ở Q5, filter `audience=student` không làm thay đổi thứ tự top-3 vì cả ba kết quả unfiltered vốn đã là tài liệu dành cho sinh viên. Filter vẫn bảo đảm loại tài liệu `audience=all`, nhưng thử nghiệm này chưa chứng minh được mức tăng precision. Nếu làm lại, tôi sẽ bổ sung một tài liệu cùng chủ đề nhưng dành riêng cho faculty/staff với quy trình liên hệ khác để tạo đối chứng rõ hơn; đây là đánh đổi giữa thiết kế corpus và metadata utility.

### Failure analysis

Failure rõ nhất là Q4. Top-1 có score `0.738841` và thuộc đúng tài liệu `vnu-tests-july-2026`, nhưng chunk nói về **phúc khảo sau thi**, không chứa “Ngày thi: 25/7/2026” hay hạn nộp hồ sơ 02–07/07/2026. Model đã xếp hạng theo độ giống chủ đề “thi + hồ sơ trực tuyến”, trong khi heading `Trang 1/2/3` không mô tả ngữ nghĩa section đủ tốt. Điều này chứng minh đúng `doc_id` chưa đủ; phải chấm ở cấp chunk/evidence. Cải thiện đề xuất là làm sạch PDF thành heading nội dung như “Kế hoạch tổ chức thi”, “Đăng ký”, “Phúc khảo”, đồng thời gắn tiêu đề cha vào mỗi chunk.

### Bài học dùng để trao đổi trong demo

So sánh baseline cho thấy `SentenceChunker` không phù hợp tài liệu lịch thi dạng bảng: với tài liệu lịch thi dài, nó chỉ tạo 5 chunk nhưng độ dài trung bình khoảng 3.599 ký tự, lớn hơn nhiều giới hạn mục tiêu 500. Recursive tạo 53 chunk trung bình khoảng 338 ký tự, còn fixed-size tạo 40 chunk trung bình khoảng 499 ký tự. Strategy theo heading dễ đọc và truy vết hơn, nhưng nếu heading chỉ là số trang thì vẫn có thể lấy đúng tài liệu, sai section. Phần nhận xét về strategy của thành viên khác sẽ được bổ sung sau buổi demo nhóm Fable; báo cáo này không giả lập kết quả của người khác.

---

## Tự Đánh Giá (Phần Cá Nhân)

| Tiêu chí                      | Điểm tự đánh giá |
| ----------------------------- | ---------------: |
| Khởi động                     |            5 / 5 |
| Hướng tiếp cận của tôi        |          10 / 10 |
| Hoàn thiện code — 42/42 tests |          30 / 30 |
| Dự đoán độ tương tự           |            5 / 5 |
| Kết quả truy xuất của tôi     |          10 / 10 |
| **Tổng phần cá nhân**         |      **60 / 60** |
