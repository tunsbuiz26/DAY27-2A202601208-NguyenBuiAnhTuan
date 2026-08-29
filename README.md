# 🛡️ Human-in-the-Loop AI Agent Approval Dashboard (LangGraph & Streamlit)

> **Họ và tên:** Nguyễn Việt Anh  
> **Mã học viên:** 2A202601144  

Dự án xây dựng quy trình kiểm duyệt có sự tham gia của con người (**Human-in-the-Loop**) cho AI Agent sử dụng **LangGraph** và giao diện **Streamlit Dashboard**.

---


## 🛠️ 1. Cách cài đặt Dependency

Khuyên dùng môi trường ảo Python (`venv`):

```bash
# Tạo môi trường ảo (nếu chưa có)
python -m venv .venv

# Kích hoạt môi trường ảo (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# Cài đặt các thư viện phụ thuộc
pip install -r requirements.txt
```

---

## 🔄 2. Cách chạy LangGraph Workflow

LangGraph workflow được định nghĩa trong file [`graph.py`](file:///d:/AITHUCCHIEN/LAB-ThucHanh/DAY27-2A202601144-NguyenVietAnh/graph.py). 

Để kiểm tra trực tiếp khởi tạo và thực thi workflow qua terminal:

```bash
python -c "from graph import graph; print('Graph compiled successfully:', graph)"
```

Hoặc chạy kịch bản thử nghiệm workflow ngắt luồng (interrupt):

```bash
python -c "
from graph import graph
config = {'configurable': {'thread_id': 'demo-thread'}}
graph.invoke({'customer_id': 'CUST001', 'proposed_action': 'increase_credit_limit = 50,000,000', 'confidence_score': 0.91, 'reasoning': 'High churn risk', 'human_decision': None}, config)
print('Current State Next:', graph.get_state(config).next)
"
```

---

## 🖥️ 3. Cách chạy Streamlit UI Dashboard

Để khởi chạy giao diện điều khiển kiểm duyệt phê duyệt cho Human Operator:

```bash
streamlit run app.py
```

Ứng dụng sẽ tự động mở trên trình duyệt tại địa chỉ mặc định `http://localhost:8501`.

---

## 🎯 4. Confidence Threshold đang sử dụng

- **Ngưỡng Confidence mặc định (`Threshold`)**: **`0.85`**
- **Cơ chế phân luồng (Routing Logic)**:
  - Nếu `confidence_score >= 0.85` (và không vi phạm Hard Policy Rule): Đã đạt ngưỡng tin cậy ➔ Tự động chuyển sang node `execute_low_risk_action` mà không cần ngắt luồng xin duyệt.
  - Nếu `confidence_score < 0.85`: Chưa đạt ngưỡng tin cậy ➔ Chuyển sang node `execute_high_risk_action` và bị ngắt luồng (`interrupt_before`) để Human Operator kiểm duyệt.

---

## 🔒 5. Hard Policy Rule (Quy tắc chính sách cứng)

- **Quy tắc bảo mật & tài chính**: Mọi đề xuất hành động chứa **`increase_credit_limit`** (Tăng hạn mức tín dụng) đều được coi là **hành động rủi ro cao (High Risk Action)**.
- **Thực thi**: Bất kể `confidence_score` của AI Agent cao hay thấp (dù là `0.95` hay `0.99`), hệ thống **BẮT BUỘC** phải chuyển luồng xử lý tới node `execute_high_risk_action` và ngắt luồng tại `interrupt_before=["execute_high_risk_action"]` để chờ người vận hành kiểm duyệt.

---

## 🎛️ 6. Hướng dẫn sử dụng Approve, Reject và Edit trên Streamlit UI

Khi một hành động bị tạm dừng để chờ phê duyệt, giao diện Streamlit hiển thị **Action Card** cùng với 3 lựa chọn:

### **1. ✅ Approve (Phê duyệt)**
- **Thao tác**: Nhấp vào nút **`✅ Approve`**.
- **Luồng xử lý**: 
  1. Cập nhật `human_decision = "approve"` qua `graph.update_state(config, {"human_decision": "approve"})`.
  2. Kích hoạt tiếp tục graph qua `graph.invoke(None, config)`.
  3. Node `execute_high_risk_action` nhận diện quyết định và thực thi action.

### **2. ❌ Reject (Từ chối)**
- **Thao tác**: Nhấp vào nút **`❌ Reject`**.
- **Luồng xử lý**: 
  1. Cập nhật `human_decision = "reject"` qua `graph.update_state(config, {"human_decision": "reject"})`.
  2. Kích hoạt tiếp tục graph qua `graph.invoke(None, config)`.
  3. Node `execute_high_risk_action` nhận diện quyết định từ chối và **hủy bỏ action** (không thực hiện hành động rủi ro).

### **3. ✏️ Edit (Chỉnh sửa đề xuất trước khi duyệt)**
- **Thao tác**: 
  1. Nhấp vào nút **`✏️ Edit`**.
  2. Nhập giá trị hành động mới vào ô text input (ví dụ đổi từ `increase_credit_limit = 50,000,000` thành `increase_credit_limit = 20,000,000`).
  3. Nhấp nút **`💾 Submit Edit & Resume Graph`**.
- **Luồng xử lý**:
  1. Cập nhật `proposed_action` mới và `human_decision = "edited: ..."` vào graph state qua `graph.update_state(...)`.
  2. Kích hoạt tiếp tục graph qua `graph.invoke(None, config)`.
  3. Node `execute_high_risk_action` thực thi với thông số hành động đã được người dùng điều chỉnh.

---

## 📜 7. Vị trí lưu trữ Audit Log

- **File lưu trữ**: [`audit_log.json`] (nằm ở thư mục gốc của dự án).
- **Định dạng dữ liệu**: Danh sách dạng JSON Array lưu vết mọi quyết định quan trọng của người dùng.
- **Cấu trúc một bản ghi (AuditEntry)**:

```json
{
  "timestamp": "2026-08-29T21:58:31",
  "agent_id": "churn-risk-agent",
  "action": "increase_credit_limit = 50,000,000",
  "confidence": 0.94,
  "reviewer_id": "operator_01",
  "decision": "approve"
}
```

- **Hiển thị Real-time**: File `audit_log.json` cũng được hiển thị trực tiếp thành bảng dữ liệu ngay bên dưới Dashboard Streamlit (`app.py`).
