# Hệ thống Quản lý Nhà xe Khách Liên Tỉnh

Đồ án BTL — hệ thống quản lý vận hành cho 1 doanh nghiệp xe khách liên tỉnh duy nhất (kiểu Phương Trang/FUTA, Hà Sơn): quản lý tuyến, chuyến, đặt vé online, bán vé tại quầy, gửi hàng, vận hành đội xe, xử lý sự cố và hoàn tiền.

## Tài liệu — đọc trước khi code

1. [`NGHIEP_VU.md`](./NGHIEP_VU.md) — nghiệp vụ đầy đủ. Mục 11 (ma trận use case) + mục 12 (đặc tả use case) là **nguồn duy nhất** cho use case, mọi thay đổi phải khớp theo đây.
2. [`NGHIEP_VU_GUI_HANG.md`](./NGHIEP_VU_GUI_HANG.md) — nghiệp vụ gửi hàng chi tiết phía văn phòng (nhận, giao, hàng tồn, hủy đơn UC-54, khiếu nại).
3. [`ARCHITECTURE.md`](./ARCHITECTURE.md) — chiến lược kỹ thuật, công nghệ, cấu trúc thư mục, job chạy nền.
4. [`DATABASE.md`](./DATABASE.md) — thiết kế schema PostgreSQL chi tiết; [`ERD.dbml`](./ERD.dbml) — sơ đồ ERD (dán vào [dbdiagram.io](https://dbdiagram.io) để xem), khớp với DB thật.
5. [`UML_DIAGRAMS.md`](./UML_DIAGRAMS.md) — sơ đồ use case theo từng tác nhân + activity diagram + class diagram (PlantUML), viết bằng văn nói thường.
6. [`USE_CASE.puml`](./USE_CASE.puml) — sơ đồ use case toàn hệ thống.
7. [`LICH_SU_THAY_DOI.md`](./LICH_SU_THAY_DOI.md) — nhật ký các thay đổi nghiệp vụ / thiết kế theo ngày, ai chốt.
8. [`KIEN_THUC_DB_PHUC_TAP.md`](./KIEN_THUC_DB_PHUC_TAP.md) — sổ tay xử lý đồng thời trong DB (khóa ghế, MVCC, mức cô lập).
9. [`CI_CD_VA_DEPLOY.md`](./CI_CD_VA_DEPLOY.md) — giải thích CI/CD và cách hệ thống đang được deploy.
10. [`CONTRIBUTING.md`](./CONTRIBUTING.md) — cách nhóm 5 người chia việc code (theo domain), quy ước Git/migration/PR.
11. [`HUONG_DAN_LAM_VIEC.md`](./HUONG_DAN_LAM_VIEC.md) — hướng dẫn thao tác cụ thể (Git/PR/Docker/migration/xem database), dành cho người mới chưa quen quy trình.
12. [`THIET_KE_UI.md`](./THIET_KE_UI.md) — phong cách thiết kế UI + [`frontend/shared/design-tokens.css`](./frontend/shared/design-tokens.css) chứa biến/class dùng chung cho mọi trang.
13. [`QUY_TRINH_TEST_GUI_HANG.md`](./QUY_TRINH_TEST_GUI_HANG.md) — kịch bản kiểm thử tay phần gửi hàng.

## Công nghệ

FastAPI + raw SQL (`psycopg2`) + PostgreSQL + WebSocket + APScheduler, kiến trúc 3 lớp **Route → Service → Repository**. Frontend HTML/CSS/JavaScript thuần (không framework). Chi tiết xem `ARCHITECTURE.md`.

Bản đang chạy:

| Phần | Nơi chạy |
|---|---|
| Frontend | Vercel — `https://project1-he-thong-quan-ly-nha-xe-kh.vercel.app` (thư mục gốc `frontend/`) |
| Backend | Render (Docker, thư mục `backend/`) — `https://nha-xe-khach-backend.onrender.com` |
| Database | Supabase PostgreSQL (kết nối qua Session pooler) |
| Email | Brevo (API gửi mail) |
| Ảnh | Cloudinary (ảnh hồ sơ nhân sự, ảnh tuyến phổ biến) |
| Thanh toán | VNPay — chế độ giả lập hoặc sandbox (`VNPAY_CHE_DO`) |

## Bắt đầu (dev local)

```bash
git clone https://github.com/nguyenvietanhit19/Project1_HeThongQuanLyNhaXeKhachLienTinh.git
cd Project1_HeThongQuanLyNhaXeKhachLienTinh
cp backend/.env.example backend/.env   # điền giá trị thật, xin trưởng nhóm — không tự bịa
docker compose up -d
docker compose exec backend sh -c 'yoyo apply --database "$DATABASE_URL" ./migrations'   # chạy migration — cú pháp này chạy đúng trên cả PowerShell lẫn Bash
```

- Backend: `http://localhost:8000/docs` (Swagger UI tự sinh). Ở dev, `docker-compose.yml` chỉ chạy uvicorn `--reload`, **không tự chạy migration** — có migration mới thì chạy lại lệnh `yoyo apply` ở trên.
- Database dev: Postgres 16 trong container `db`, mở ra máy ở cổng `5433` (user `postgres`, database `nha_xe`).
- Frontend: mở thư mục `frontend/` bằng Live Server (VSCode) tại `http://127.0.0.1:5500`. `frontend/shared/api-client.js` tự gọi `http://localhost:8000` khi chạy ở localhost / 127.0.0.1 / IP LAN, còn lại gọi backend trên Render.
- Test: `docker compose exec backend python -m pytest tests/unit -q`.

## Cấu trúc thư mục

Xem đầy đủ ở `ARCHITECTURE.md` mục 3. Tóm tắt:

```
backend/app/
  ├── schemas/        # Pydantic models (request/response)
  ├── repositories/   # raw SQL, 1 file = 1 bảng/entity
  ├── services/       # quy tắc nghiệp vụ
  ├── routes/         # APIRouter, mỏng, chỉ gọi service
  ├── jobs/           # tác vụ chạy định kỳ (APScheduler, đăng ký trong main.py)
  ├── middleware/     # xác thực JWT, phân quyền
  └── utils/
backend/migrations/    # file .sql (0001_init_extensions.sql rồi đặt tên theo thời điểm), chạy qua yoyo-migrations
backend/scripts/       # seed dữ liệu demo + script kiểm thử đồng thời / giao diện chạy tay
backend/tests/unit/    # unit test (CI chạy thư mục này)
frontend/index.html    # trang chủ công khai
frontend/khach-hang/   # giao diện khách hàng
frontend/nhan-vien/    # giao diện 7 vai trò cán bộ (mỗi vai trò 1 thư mục)
frontend/shared/       # code và style dùng chung
```

## Quy ước đặt tên

`snake_case` không dấu cho tên bảng/cột/biến Python (dữ liệu bên trong vẫn lưu tiếng Việt có dấu). Repository/Service đặt theo entity số ít (`ve_repository.py`, `dat_ve_service.py`).
