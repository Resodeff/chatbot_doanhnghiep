# Hướng dẫn chạy chatbot bằng Docker (Django + FastAPI + Ollama)

Bản này chạy kiểu **dev/demo** (Django dùng `runserver`), đủ để anh chạy trên máy mình hoặc thầy/Resodeff chạy thử. Chưa phải cấu hình production (chưa có gunicorn, nginx, collectstatic).

## File nào để đâu

Copy 5 file này vào **thư mục gốc của project** (`D:\Don't touch it\Project\Chatbot\chatbot_doanhnghiep`, chỗ có 2 thư mục `BanLinhKienMay` và `chatbot_api`):

- `Dockerfile.django` — đóng gói Django
- `Dockerfile.fastapi` — đóng gói FastAPI (`chatbot_api`)
- `docker-compose.yml` — chạy cả 3 service: `django` (cổng 8000), `fastapi` (cổng 8001), `ollama` (cổng 11434)
- `.dockerignore` — chặn `.env`, `db.sqlite3`, `chroma_db`, `.venv`, file zip/log lọt vào image
- `DOCKER-HD.md` — file này

## Chuẩn bị trước khi chạy

1. **Cài Docker Desktop** trên Windows (bật WSL2 backend), mở Docker Desktop cho nó chạy hẳn.
2. **Tắt 3 terminal đang chạy** (Django 8000, FastAPI 8001, Ollama 11434 trên máy) — không tắt thì Docker không chiếm được cổng.
3. **Token phải khớp nhau:** mở `BanLinhKienMay/.env` và `chatbot_api/.env`, kiểm tra `DJANGO_EXPORT_TOKEN` ở 2 file giống nhau (hiện giờ trên máy anh đã khớp, chỉ kiểm tra lại cho chắc).
4. **`ALLOWED_HOSTS`:** mở `BanLinhKienMay/BanLinhKienMay/settings.py`, tìm `ALLOWED_HOSTS`, thêm `'django'` vào danh sách (ví dụ thành `['127.0.0.1', 'localhost', 'django']`). Không thêm thì FastAPI gọi sang Django export sẽ bị lỗi 400.
5. **`CHATBOT_API_URL`:** trong `settings.py`, giá trị này phải đọc từ biến môi trường (ví dụ `os.environ.get('CHATBOT_API_URL', 'http://127.0.0.1:8001')`). File compose đã ghi đè thành `http://fastapi:8001` nên chỉ cần nó đọc từ môi trường là được. Nếu `settings.py` đang ghi cứng `http://127.0.0.1:8001` thì sửa lại thành đọc từ môi trường.
6. **Vị trí `db.sqlite3`:** file compose đang mount `./BanLinhKienMay/db.sqlite3`. Tìm thử file này trên máy anh — nếu nó nằm chỗ khác thì sửa đường dẫn bên trái trong `docker-compose.yml` cho đúng.

## Bước 1 — Build

Mở PowerShell, cd tới thư mục gốc project rồi chạy:

```powershell
cd "D:\Don't touch it\Project\Chatbot\chatbot_doanhnghiep"
docker compose build
```

Lần đầu tải image Python và cài thư viện nên hơi lâu, cứ đợi.

## Bước 2 — Chạy

```powershell
docker compose up -d
docker compose ps
```

Cả 3 container phải ở trạng thái `Up`. Xem log nếu có container nào tắt:

```powershell
docker compose logs -f fastapi
```

## Bước 3 — Đưa model vào Ollama

Container Ollama lúc đầu **chưa có model nào**. Làm 2 việc:

**a) Model embed (công khai, tải trực tiếp):**

```powershell
docker compose exec ollama ollama pull nomic-embed-text
```

**b) Model chat `qwen3-sale` (model tự tạo, không tải được từ mạng):**

Cách 1 — copy thư mục model từ máy anh vào container (khuyên dùng):

```powershell
docker compose exec ollama ollama list
docker cp "$env:USERPROFILE\.ollama\models" chatbot-ollama:/root/.ollama
docker compose restart ollama
docker compose exec ollama ollama list
```

Lệnh `ollama list` cuối phải thấy cả `qwen3-sale:latest` và `nomic-embed-text:latest`. (Cần tắt Ollama trên máy host trước khi copy cho chắc.)

Cách 2 — tạo lại từ file `.gguf` (nếu anh còn giữ thư mục đã giải nén hôm 26/11, trong đó có file `.gguf` và `Modelfile`):

```powershell
docker cp "D:\Downloads\<thu-muc-chua-gguf>" chatbot-ollama:/tmp/model
docker compose exec -w /tmp/model ollama ollama create qwen3-sale -f Modelfile
docker compose exec ollama ollama list
```

## Bước 4 — Kiểm tra

- Web bán hàng: http://localhost:8000
- FastAPI khỏe không: http://localhost:8001/health (phải trả `ok: true` và `chroma_documents` lớn hơn 0)
- Thử hỏi chatbot 1 câu build PC trên web.

Nếu `/health` báo `chroma_documents` bằng 0 (Chroma rỗng, thường do mount `chroma_db` chưa đúng), chạy lại reindex như cũ:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8001/reindex
```

(Lưu ý: reindex cần model embed đã có trong Ollama, nên làm Bước 3 trước.)

## Lỗi thường gặp

| Triệu chứng | Cách xử lý |
|---|---|
| `port is already allocated` khi `up` | Còn service cũ trên máy đang chiếm cổng — tắt 3 terminal (Django, FastAPI, Ollama) rồi `up` lại |
| `/reindex` lỗi 400 | Thiếu `'django'` trong `ALLOWED_HOSTS` (xem mục Chuẩn bị số 4) |
| Chatbot báo lỗi, log FastAPI `Connection refused` tới Django | Kiểm tra `docker compose ps` xem container `django` có đang `Up` không; kiểm tra token khớp nhau ở 2 file `.env` |
| `ollama list` không thấy `qwen3-sale` | Làm lại Bước 3b (copy model hoặc tạo lại từ `.gguf`), rồi `restart ollama` |
| Trả lời chậm hơn trước | Ollama trong Docker mặc định chạy CPU. Muốn dùng GPU thì cần NVIDIA Container Toolkit trong WSL2, rồi bỏ comment khối `deploy` trong `docker-compose.yml` (mục `ollama`) |
| Sửa code xong chạy vẫn bản cũ | Code được COPY vào image lúc build, nên sau khi sửa code phải build lại: `docker compose up -d --build` |

## Lệnh hữu ích

```powershell
docker compose ps              # xem 3 container
docker compose logs -f          # xem log tất cả (Ctrl+C để thoát)
docker compose logs -f fastapi  # xem log riêng FastAPI
docker compose down             # tắt hết (giữ nguyên model + dữ liệu)
docker compose up -d --build    # build lại sau khi sửa code
docker compose exec ollama ollama list   # xem model trong Ollama
```

**Đừng chạy `docker compose down -v`** trừ khi anh muốn xóa sạch: nó xóa luôn volume `ollama_data` (mất model đã tải/chuyển vào, phải làm lại Bước 3).

## Lưu ý

- `.env`, `db.sqlite3`, `chroma_db`, `data` không nằm trong image (đã chặn bằng `.dockerignore` + mount volume), nên đừng commit hay gửi image lung tung mà lộ token.
- Sau khi chạy ổn bằng Docker, 3 terminal cũ (runserver, uvicorn, ollama serve) không cần nữa — Docker thay luôn cả 3.
