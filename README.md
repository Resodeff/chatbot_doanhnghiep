# Chatbot AI tư vấn linh kiện máy tính cho doanh nghiệp

Website bán linh kiện PC tích hợp chatbot AI tư vấn cấu hình máy tính theo ngân sách và nhu cầu sử dụng, kèm kiểm tra tương thích linh kiện. Đây là đồ án môn học, tập trung vào việc ứng dụng LLM chạy local kết hợp RAG trên dữ liệu sản phẩm thật.

## Tính năng chính

- **Tư vấn build PC theo ngân sách**: người dùng nhập ngân sách và nhu cầu (gaming, văn phòng, đồ họa/render), hệ thống đề xuất cấu hình đầy đủ kèm tổng giá. Việc chọn linh kiện và tính tiền do code xử lý trên dữ liệu thật, LLM chỉ viết phần giải thích — tránh tình trạng mô hình bịa sản phẩm hoặc giá.
- **Kiểm tra tương thích**: socket CPU – mainboard, chuẩn RAM (DDR4/DDR5), kích thước case, và đảm bảo cấu hình văn phòng không VGA rời vẫn có iGPU xuất hình.
- **RAG trên dữ liệu thật**: 3.211 sản phẩm thuộc 9 loại linh kiện (CPU, mainboard, RAM, VGA, SSD, HDD, PSU, case, tản nhiệt) được lập chỉ mục trong ChromaDB để chatbot truy xuất khi tư vấn.
- **LLM chạy local**: mô hình ngôn ngữ chạy qua Ollama ngay trên máy chủ, không phụ thuộc API trả phí.
- **Tài khoản và quản trị**: đăng ký/đăng nhập cho khách hàng; trang quản lý sản phẩm dành cho admin, dữ liệu thay đổi được đồng bộ sang vector DB.
- **Triển khai bằng Docker**: toàn bộ hệ thống (Django + FastAPI + Ollama) chạy bằng Docker Compose.

## Kiến trúc và công nghệ

| Thành phần | Công nghệ | Vai trò |
|---|---|---|
| Web bán hàng | Django | Giao diện cửa hàng, tài khoản, quản trị sản phẩm |
| API chatbot | FastAPI | Endpoint `/chat`, `/compatibility`, `/reindex` |
| Vector DB | ChromaDB | Lưu embedding dữ liệu sản phẩm phục vụ RAG |
| LLM local | Ollama | Sinh câu trả lời tư vấn |
| Cơ sở dữ liệu | SQLite | Sản phẩm, người dùng, lịch sử hội thoại |
| Triển khai | Docker Compose | Đóng gói 3 service: `django:8000`, `fastapi:8001`, `ollama:11434` |

## Dữ liệu

Dữ liệu linh kiện được thu thập từ GearVN và Phong Vũ, chuẩn hóa thành 9 file CSV theo loại linh kiện rồi nạp vào cơ sở dữ liệu (3.211 sản phẩm). Dữ liệu chỉ phục vụ mục đích học tập và demo.

## Cài đặt và chạy

Yêu cầu: Docker và Docker Compose.

1. Clone repo và chuyển sang branch `final_v2`.
2. Tạo file `.env` cho hai service Django và FastAPI (token xác thực giữa hai service phải khớp nhau; không commit `.env` lên Git).
3. Tạo model Ollama tùy chỉnh từ file `.gguf` kèm Modelfile của nhóm (model này không tải trực tiếp được từ Ollama registry).
4. Chạy hệ thống:

   ```bash
   docker compose up --build
