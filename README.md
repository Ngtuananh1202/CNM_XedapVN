# CNM_XedapVN
Đồ án cuối kì Công nghệ mới

## Quản trị danh mục, sản phẩm và kho

Backend: FastAPI + SQLAlchemy/MySQL. Frontend: React/Vite. Khu vực quản trị có đăng nhập JWT; thông tin khởi tạo được cấu hình bằng `ADMIN_EMAIL`, `ADMIN_PASSWORD` và `SECRET_KEY` trong `.env`. Hãy thay các giá trị mẫu trong `.env.example` trước khi chạy.

Các API quản trị bắt đầu bằng `/api/v1/admin` và yêu cầu `Authorization: Bearer <token>`, ngoại trừ `POST /api/v1/admin/auth/login`. API bao gồm CRUD danh mục, sản phẩm/biến thể, tải ảnh sản phẩm, điều chỉnh và cảnh báo tồn kho, quản lý voucher.

Schema MySQL được khởi tạo từ `DB/init/01_schema.sql` khi tạo database volume mới. Nếu volume đã tồn tại, chạy file SQL này trên database `xedap_vn` trước khi dùng các API. Ảnh được lưu trong `BE/uploads` (có thể cấu hình bằng `UPLOAD_DIR`).

Chạy bằng Docker Compose: sao chép `.env.example` thành `.env`, thay các mật khẩu mẫu, rồi chạy `docker compose up --build`. Frontend mặc định ở `http://localhost:5173`; API ở `http://localhost:8000`. Nếu chạy riêng, cài `BE/requirements.txt`, cấu hình biến môi trường kết nối database/secret, chạy `uvicorn app.main:app --reload` trong `BE`; chạy `npm install` và `npm run dev` trong `FE`.
