# Reflection Questions - Trao đổi & Phân tích Kiến trúc Human-in-the-Loop

> **Họ và tên:** Nguyễn Bùi Anh Tuấn  
> **Mã học viên:** 2A202601208  

---


## 📌 Câu 1: Sử dụng `interrupt_before` hay `interrupt_after` để rewrite Retention Email?

### **Trả lời:**
Nên sử dụng **`interrupt_after=["generate_retention_email"]`** (hoặc `interrupt_before=["routing_node"]`).

### **Giải thích chi tiết:**
1. **Lý do chọn `interrupt_after` đối với node sinh email (`generate_retention_email`):**
   - Muốn con người **rewrite (chỉnh sửa)** một email đã được sinh ra, thì email đó bắt buộc phải **tồn tại trong State** trước.
   - Node `generate_retention_email` cần phải thực thi xong thì kết quả (nội dung email) mới được ghi vào `state["generated_email"]`.
   - Sử dụng `interrupt_after=["generate_retention_email"]` giúp luồng paused ngay **sau khi** email vừa được tạo ra. Người vận hành (human operator) sẽ nhìn thấy nội dung email trên UI, chỉnh sửa nội dung trong `state`, và khi bấm Resume (`graph.invoke(None, config)`), `routing_node` tiếp theo sẽ nhận được phiên bản email đã được người dùng rewrite chuẩn chỉnh để gửi đi.

2. **So sánh với `interrupt_before`:**
   - Nếu dùng `interrupt_before=["generate_retention_email"]`, graph sẽ dừng lại **trước khi** email được sinh ra ➔ Con người chưa có nội dung email để rewrite.
   - Dùng `interrupt_before=["routing_node"]` cũng đạt kết quả tương tự `interrupt_after=["generate_retention_email"]`, nhưng `interrupt_after` trực diện và thể hiện đúng mục đích kiểm duyệt ngay sau đầu ra (output) của node sinh nội dung.

---

## 📌 Câu 2: Giải pháp chống Alert Fatigue khi ép Human Review 500 actions/ngày (Confidence = 0.82)

### **Đặt vấn đề:**
Confidence của agent kẹt ở `0.82` (dưới ngưỡng `0.85`), làm phát sinh **500 cảnh báo `send_email` mỗi ngày**, gây nên hội chứng **Alert Fatigue** (Mệt mỏi vì cảnh báo), làm giảm sự tập trung và dễ dẫn đến phê duyệt sai lầm.

### **Giải pháp cụ thể:**

#### **1. Cải tiến UI/UX (User Interface / Experience):**
- **Batch Approval (Duyệt theo lô):**
  - Cung cấp giao diện bảng tổng hợp cho phép operator chọn nhiều email hành động rủi ro thấp (`send_email`) có confidence gần ngưỡng (ví dụ 0.80 - 0.84) và bấm **"Approve All"** thay vì click thủ công 500 lần.
- **Smart Clustering / Categorization (Gom nhóm thông minh):**
  - Gom các email có cùng phân khúc khách hàng hoặc cùng khung lý do vào 1 nhóm. Operator chỉ cần review 1 email đại diện đại trà.
- **Diff / Highlight View:**
  - Chỉ hiển thị những biến số khác biệt giữa các email (như Tên KH, Ưu đãi) thay vì bắt operator đọc toàn bộ 500 văn bản email.
- **Async Queue / Low-priority Inbox:**
  - Tách riêng danh sách duyệt email (low-risk) ra khỏi danh sách duyệt hạn mức tín dụng (high-risk). Email gửi đi không cần ngắt luồng bằng modal khẩn cấp mà đưa vào hàng đợi duyệt theo ca.

#### **2. Cải tiến Kiến trúc (Architecture & System Logic):**
- **Dynamic Risk-based Thresholds (Phân cấp ngưỡng theo rủi ro):**
  - Không dùng chung 1 ngưỡng `0.85` cho tất cả hành động.
  - Với hành động rủi ro cao (`increase_credit_limit`): Đặt threshold = `0.90`.
  - Với hành động rủi ro thấp (`send_email`): Hạ threshold xuống `0.80`. Lúc này các email với score `0.82` sẽ tự động đi vào nhánh `execute_low_risk_action` mà không làm phiền human.
- **Active Learning & Human Feedback Loop:**
  - Thu thập lịch sử phê duyệt 500 email này từ `audit_log.json`. Nếu 99% các email `0.82` đều được người duyệt chấp nhận, sử dụng dữ liệu này để **fine-tune prompt / few-shot examples** cho LLM để nâng confidence score thực tế của LLM lên trên `0.85`.
- **Deterministic Guardrails / Auto-Approve Policy Rules:**
  - Kết hợp Rule Engine cứng: Nếu email chỉ chứa nội dung mẫu (template) tiêu chuẩn và không có từ khóa nhạy cảm, hệ thống tự động bypass qua bước Human Review.

---

## 📌 Câu 3: Nguy cơ phụ thuộc Confidence của LLM & Phương pháp Calibration

### **1. Tại sao chỉ phụ thuộc vào tự đánh giá Confidence của LLM lại nguy hiểm?**
- **Sự ảo giác & Tự tin thái quá (Hallucination & Overconfidence Bias):**
  - LLM sinh ra văn bản dựa trên xác suất chuỗi từ ngữ (probabilistic token generation). LLM có xu hướng đưa ra điểm confidence rất cao (0.95 - 0.99) ngay cả khi thông tin ngữ cảnh bị hiểu sai hoặc bị suy đoán vô căn cứ.
- **Thiếu khả năng tự xác thực dữ liệu thực tế (Lack of Ground Truth Verification):**
  - LLM không tự kiểm tra được tính đúng đắn của dữ liệu tài chính (ví dụ: thu nhập thực tế, dư nợ ngân hàng, điểm tín dụng). Nó chỉ dựa vào văn bản đầu vào. Nếu dữ liệu đầu vào thiếu hoặc mập mờ, LLM có thể hallucinate thu nhập của khách hàng nhưng vẫn báo confidence cao.
- **Nguy cơ rủi ro tài chính:**
  - Việc tự động nâng hạn mức tín dụng dựa trên điểm confidence ảo của LLM sẽ dẫn đến rủi ro nợ xấu nghiêm trọng cho tổ chức tài chính/ngân hàng.

### **2. Làm thế nào để Calibrate (Hiệu chỉnh) điểm số này trước bước Routing?**

- **Phương pháp 1: Deterministic Grounding & Verification Node (Xác thực dữ liệu cứng):**
  - Thêm một Node kiểm tra dữ liệu thực tế ngay sau `evaluate_customer` và trước `route_action`.
  - Đặt rule: Gọi API đối soát dữ liệu thu nhập thực tế (từ hệ thống Core Banking / báo cáo thuế / sao kê tài khoản).
  - Nếu thu nhập do LLM trích xuất lệch > 5% so với dữ liệu chuẩn trong DB ➔ **Tự động ép `confidence_score` xuống `< 0.50`**, buộc phải chuyển sang nhánh `execute_high_risk_action` để Human duyệt.

- **Phương pháp 2: Traditional ML Risk Model Calibration (Mô hình học máy kết hợp):**
  - Không dùng LLM để tự chấm điểm rủi ro tài chính. Sử dụng mô hình Machine Learning truyền thống (như XGBoost, LightGBM, Credit Scoring Model) đã được huấn luyện trên dữ liệu lịch sử chuẩn để tính toán `ML_Confidence`.
  - Tính điểm Confidence kết hợp:
    $$\text{Final\_Confidence} = 0.8 \times \text{ML\_Confidence} + 0.2 \times \text{LLM\_Confidence}$$

- **Phương pháp 3: Consistency Sampling / Multi-Self-Consistency Check:**
  - Cho LLM phân tích và đánh giá thông tin khách hàng $N$ lần (ví dụ $N=3$) với `temperature > 0`.
  - Nếu kết quả thu nhập/hạn mức đề xuất giữa 3 lần chạy không đồng nhất, giảm điểm confidence tương ứng với mức độ phân tán (variance) của các câu trả lời.
