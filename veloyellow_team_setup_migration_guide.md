# VeloYellow — Hướng dẫn cài đặt & bắt đầu code cho thành viên nhóm

Tài liệu này hướng dẫn từng bước từ lúc clone repository về máy đến khi chạy được Backend (FastAPI + SQLAlchemy 2.0 + Supabase PostgreSQL), Frontend (React + Vite + Tailwind CSS) và cách sử dụng **Alembic Migration** an toàn trong nhóm.

---

## 1. Yêu cầu cài đặt sẵn trên máy

Mỗi thành viên cần cài trước các công cụ sau:
* **Git**
* **Python 3.13+** (khi cài trên Windows nhớ tích chọn **Add Python to PATH**)
* **Node.js 20+ (LTS)** (kèm `npm`)
* **Docker Desktop** *(tùy chọn — chỉ cần nếu muốn chạy bằng Docker Compose)*
* **VS Code** (khuyến nghị cài extension: *Python*, *Pylance*, *Tailwind CSS IntelliSense*)

---

## 2. Clone repository về máy

Mở PowerShell / Terminal tại thư mục bạn muốn lưu dự án:

```powershell
git clone <URL_REPO_CUA_NHOM>
cd CNM_XedapVN
```

Cấu trúc thư mục chính:
```text
CNM_XedapVN/
├── backend/              # FastAPI, SQLAlchemy 2.0 (21 models), Alembic, SQL
│   ├── app/
│   │   ├── api/
│   │   ├── core/         # config.py, database.py
│   │   └── models/       # 21 file model tương ứng 21 bảng PostgreSQL
│   ├── alembic/          # Quản lý phiên bản schema DB
│   ├── sql/              # schema_postgres.sql (21 bảng gốc)
│   ├── .env.example
│   └── requirements.txt
├── frontend/             # React + Vite + Tailwind CSS
│   └── .env.example
├── docker-compose.yml
└── README.md
```

---

## 3. Khởi tạo môi trường ảo Python (`.venv`) cho Backend

Mỗi máy tự tạo thư mục `.venv` riêng (thư mục này đã có trong `.gitignore`, **không push lên Git**).

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

> **Lưu ý trên Windows PowerShell:**
> * Nếu lệnh `Activate.ps1` bị chặn quyền chạy script, chạy 1 lần lệnh:
>   ```powershell
>   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
>   ```
> * Sau khi kích hoạt thành công, đầu dòng lệnh sẽ hiện chữ **`(.venv)`**.
> * **Chọn trình thông dịch trong VS Code:** Nhấn `Ctrl + Shift + P` → chọn `Python: Select Interpreter` → trỏ tới `backend\.venv\Scripts\python.exe` để Pylance nhận diện đúng thư viện.

Cài đặt toàn bộ thư viện cho Backend:

```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 4. Cấu hình biến môi trường (`.env`)

### 4.1. Backend (`backend/.env`)
Tạo file `.env` từ file mẫu:

```powershell
Copy-Item .env.example .env
```

Mở `backend/.env` và điền **`DATABASE_URL`** do **Thương (DB Lead)** cấp (lấy từ **Supabase → Connect → URI → Session pooler cổng `5432`**):

```env
APP_NAME=VeloYellow API
DEBUG=true

# Phải dùng tiền tố postgresql+psycopg:// và Session pooler (cổng 5432)
DATABASE_URL=postgresql+psycopg://postgres.<PROJECT_REF>:<MAT_KHAU>@<POOLER_HOST>:5432/postgres?sslmode=require

CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

JWT_SECRET_KEY=doi_chuoi_bi_mat_rieng
STRIPE_SECRET_KEY=
STRIPE_WEBHOOK_SECRET=
MAILTRAP_HOST=sandbox.smtp.mailtrap.io
MAILTRAP_PORT=2525
MAILTRAP_USER=
MAILTRAP_PASSWORD=
```

> **Quy tắc quan trọng:**
> * **Tuyệt đối không commit file `.env`** lên Git.
> * Nếu mật khẩu DB có ký tự đặc biệt (`@`, `#`, `%`, `!`, `:`, `/`, `?`), phải URL-encode (ví dụ `@` → `%40`). Ký tự `_` và `-` dùng trực tiếp bình thường.
> * **Không dùng** *Direct connection* (`db.<project-ref>.supabase.co`) vì mặc định là IPv6, rất dễ lỗi `Network is unreachable` trên mạng Việt Nam và Docker WSL2.

### 4.2. Kiểm tra kết nối Supabase từ `.venv`
Đứng tại `backend/` (đã có `(.venv)`):

```powershell
.\.venv\Scripts\python.exe -c "from sqlalchemy import text; from app.core.database import engine; conn = engine.connect(); print(conn.execute(text('SELECT current_database(), version()')).fetchone()); conn.close()"
```

Nếu in ra `('postgres', 'PostgreSQL ...')` là kết nối thành công.

### 4.3. Frontend (`frontend/.env`)
Quay về thư mục gốc và tạo file `.env` cho Frontend:

```powershell
cd ..\frontend
Copy-Item .env.example .env
npm install
cd ..
```

---

## 5. Cách chạy dự án để bắt đầu code

Bạn có thể chọn **1 trong 2 chế độ**:

### Chế độ A: Chạy Local (khuyến nghị khi code hàng ngày — nhẹ RAM, reload nhanh)
* **Terminal 1 (Backend):**
  ```powershell
  cd backend
  .\.venv\Scripts\Activate.ps1
  uvicorn app.main:app --reload
  ```
* **Terminal 2 (Frontend):**
  ```powershell
  cd frontend
  npm run dev
  ```

### Chế độ B: Chạy bằng Docker Compose (test tích hợp / demo)
Mở **Docker Desktop**, đảm bảo Engine đang ở trạng thái *Running*, sau đó tại thư mục gốc `CNM_XedapVN/`:

```powershell
docker compose up -d --build
docker compose ps
```

*(Thấy cả `veloyellow_backend` và `veloyellow_frontend` ở trạng thái **`Up`** là thành công.)*

### Kiểm chứng sau khi chạy
* **Swagger UI (API Docs):** `http://localhost:8000/docs`
* **Health check DB:** `http://localhost:8000/api/v1/health` → trả về `{"status":"ok","database":"connected","db_name":"postgres"}`
* **Giao diện Web:** `http://localhost:5173`

---

## 6. Hướng dẫn sử dụng Alembic Migration (quản lý thay đổi DB)

Database VeloYellow chạy trên **Supabase dùng chung** cho cả nhóm (gồm **21 bảng** đã được tạo sẵn từ `0001_initial_schema`).

### 6.1. Khi mới clone code về
**Không cần chạy `alembic upgrade head`** nếu Supabase dùng chung đã có sẵn 21 bảng. Chỉ cần kiểm tra xem DB đang ở đúng mốc mới nhất chưa:

```powershell
cd backend
.\.venv\Scripts\alembic.exe current
```
Kết quả mong đợi:
```text
0001_initial_schema (head)
```

> *(Chỉ chạy `.\.venv\Scripts\alembic.exe upgrade head` khi bạn tự dựng một database PostgreSQL local/Supabase mới tinh chưa có bảng nào.)*

### 6.2. Khi cần thêm/sửa bảng hoặc cột (quy trình chuẩn)
1. **Chỉnh sửa hoặc thêm file model** trong `backend/app/models/` (mỗi bảng 1 file riêng; nếu thêm bảng mới nhớ import vào `backend/app/models/__init__.py`).
2. **Tạo file migration tự động:**
   ```powershell
   cd backend
   .\.venv\Scripts\alembic.exe revision --autogenerate -m "mo_ta_ngan_gon_thay_doi"
   ```
3. **Mở file mới sinh trong `backend/alembic/versions/` để rà soát** (kiểm tra tên cột, kiểu dữ liệu, khóa ngoại, `CHECK`, hoặc `ENUM` nếu có).
4. **Áp dụng thay đổi lên DB:**
   ```powershell
   .\.venv\Scripts\alembic.exe upgrade head
   ```
5. **Commit cả file model lẫn file migration mới trong `alembic/versions/` lên Git** rồi nhắn vào nhóm để mọi người `git pull`.

### 6.3. Các lệnh Alembic hay dùng

| Lệnh | Công dụng |
| :--- | :--- |
| `alembic current` | Xem DB hiện đang ở mã phiên bản (revision) nào. |
| `alembic history` | Xem danh sách toàn bộ lịch sử migration. |
| `alembic upgrade head` | Cập nhật DB lên phiên bản mới nhất. |
| `alembic downgrade -1` | Hoàn tác (quay lui) lại 1 phiên bản migration gần nhất. |
| `alembic check` | So sánh 21 file Model Python với schema thật trên DB. |
| `alembic stamp head` | Chỉ đánh dấu mốc DB đã khớp `head` mà **không** chạy lại SQL tạo bảng. |

### 6.4. Nguyên tắc phối hợp để tránh xung đột DB trong nhóm
* **Chỉ 1 người chạy `alembic upgrade head`** cho mỗi thay đổi trên Supabase dùng chung (ưu tiên trao đổi với **Thương** trước khi đổi schema).
* Luôn **`git pull`** trước khi chạy `--autogenerate` để tránh tạo 2 nhánh migration song song (*multiple heads*).
* Khi đã push một file migration lên nhánh chung (`main`/`develop`), **không tự sửa nội dung file đó** — nếu cần chỉnh tiếp hãy tạo file migration mới.

---

## 7. Xử lý nhanh lỗi thường gặp

| Lỗi gặp phải | Nguyên nhân & cách xử lý |
| :--- | :--- |
| `ModuleNotFoundError: No module named 'sqlalchemy'` | Chưa kích hoạt `.venv` ở terminal mới. Chạy `.\.venv\Scripts\Activate.ps1` (hoặc gọi thẳng `.\.venv\Scripts\python.exe`). |
| `failed to resolve host '<POOLER_HOST>'` | Chưa thay chuỗi mẫu trong `backend/.env` bằng URI thật từ Supabase, hoặc quên bấm `Ctrl + S`. |
| `FATAL: password authentication failed` | Sai mật khẩu DB, còn sót dấu `[` `]`, thiếu `postgres.<PROJECT_REF>` ở username, hoặc copy nhầm host vùng khác. |
| `Network is unreachable` / lỗi IPv6 | Đang dùng *Direct connection* của Supabase. Đổi sang **Session pooler (cổng `5432`)**. |
| `relation "users" already exists` | Chạy nhầm `upgrade head` trên DB đã có sẵn 21 bảng. Dùng `alembic stamp head` để chốt mốc. |
| `Target database is not up to date` | DB chưa cập nhật tới revision mới nhất. Chạy `alembic current` rồi `alembic upgrade head` trước khi `--autogenerate`. |
| Build Docker bị lỗi/chậm WSL2 | Kiểm tra `.dockerignore` đã loại `.venv` và `node_modules` chưa; nhớ gõ liền `-d` trong `docker compose up -d --build`. |