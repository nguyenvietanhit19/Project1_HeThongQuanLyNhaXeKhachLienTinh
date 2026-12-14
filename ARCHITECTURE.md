# Chiến lược kiến trúc — Hệ thống Quản lý Nhà xe Khách

Tài liệu này mô tả toàn bộ chiến lược kỹ thuật cho bản viết lại của dự án, để bất kỳ thành viên nào trong nhóm đọc cũng nắm được: dùng công nghệ gì, tổ chức thư mục ra sao, vì sao chọn như vậy, và cách chạy dự án ở máy local lẫn khi deploy thật. Đọc cùng `NGHIEP_VU.md` (nghiệp vụ chi tiết) — file này chỉ nói về **kỹ thuật**, không lặp lại nghiệp vụ.

> Đổi đề tài từ "Báo cáo sự cố giao thông cộng đồng" sang **quản lý nhà xe khách liên tỉnh** (xem `NGHIEP_VU.md`). Bản v1 (thư mục `GiaoThongAnToan_API/`) dùng Flask + SQL Server + raw SQL không tách lớp — bản viết lại đổi framework, đổi DB, tổ chức lại kiến trúc theo hướng tách lớp rõ ràng, nhưng **giữ nguyên gần như 100% cơ chế đăng ký/đăng nhập bằng email + OTP** của bản v1 (`routes/auth.py` + `routes/quen_mat_khau.py`) vì đã chạy ổn định — xem `NGHIEP_VU.md` mục 2.1.

---

## 1. Công nghệ sử dụng

| Thành phần | Công nghệ | Lý do chọn |
|---|---|---|
| Backend framework | **FastAPI** | Validate input/output có sẵn (Pydantic), tự sinh API docs (Swagger), WebSocket có sẵn trong core — không cần vá thêm như Flask-SocketIO |
| Truy vấn database | **Raw SQL** qua `psycopg2` (connection pool trong `db.py`) | Đội đã quen SQL, không tốn thời gian học ORM giữa lúc viết lại toàn bộ; SQL injection không phải rủi ro nếu luôn dùng parameterized query (`%s`, không nối chuỗi) — **đặc biệt quan trọng với cơ chế giữ ghế (mục 5)**, vốn cần transaction + khóa dòng tường minh mà ORM thường che giấu |
| Database | **PostgreSQL** (host: Supabase free tier) | Free tier tốt, driver thuần Python (không cần cài ODBC driver như SQL Server) → dễ Docker hóa; hỗ trợ `SELECT ... FOR UPDATE` cần cho cơ chế chống trùng ghế |
| Gửi email (OTP đăng ký/quên mật khẩu) | **Brevo API** qua HTTPS (`email_service.py`) | Ban đầu giữ nguyên Gmail SMTP từ bản v1, nhưng SMTP thô bị chặn/timeout khi deploy lên Render free tier (không hỗ trợ egress IPv6 + Google chặn kết nối SMTP trực tiếp từ IP cloud/hosting) — đổi sang gọi API qua HTTPS (cổng 443, không bị chặn vì chính app cũng chạy HTTPS), free tier 300 email/ngày đủ dùng BTL — xem `NGHIEP_VU.md` mục 2.1 |
| Thanh toán online | **VNPay**, 2 chế độ theo biến `VNPAY_CHE_DO`: `gia_lap` (cổng giả lập ngay trong backend — `cong_thanh_toan_gia_service.py`, trang `khach-hang/cong-thanh-toan-gia.html`) và `sandbox` (VNPay sandbox thật) | Có sẵn merchant sandbox miễn phí, không cần mã số thuế/doanh nghiệp thật, luồng kỹ thuật giống hệt production (chỉ khác `vnp_TmnCode`/`vnp_HashSecret`/domain) — dùng chung cho cả thanh toán online lẫn quét QR tại quầy (`NGHIEP_VU.md` mục 6) |
| Vé / biên nhận / phiếu in | Trang HTML dựng từ dữ liệu `ve`/`don_hang` lấy qua API mỗi lần in rồi in bằng trình duyệt (`window.print()`) — **không dùng thư viện PDF, không lưu file** | Không phải hóa đơn điện tử hợp lệ thuế (ngoài phạm vi BTL — đòi hỏi MST doanh nghiệp + tích hợp nhà cung cấp hóa đơn điện tử được công nhận), chỉ là biên nhận nội bộ; sinh lại mỗi lần tải tránh phát sinh thêm dịch vụ lưu file |
| File/ảnh | **Cloudinary**, cho ảnh hồ sơ nhân sự vận hành (ảnh chân dung, bằng lái, giấy khám sức khỏe — `quan_ly_nhan_su`, `services/luu_tru_anh_service.py`) và ảnh thẻ **Tuyến phổ biến** trên trang chủ khách hàng (quản lý tải lên — ảnh **công khai**, delivery `upload`, thư mục `nha_xe/<APP_ENV>/giao_dien/tuyen_pho_bien`, URL cắt 640×420 + tự nén; xóa / đổi ảnh thì xóa ảnh cũ, chốt 15/12/2026) | Khách không upload ảnh; vé và biên nhận gửi hàng vẫn in trực tiếp tại quầy. Ảnh nhân sự cần lưu ngoài ổ đĩa backend (Render free tier mất dữ liệu khi redeploy); DB chỉ lưu `public_id`, ảnh phát bằng URL có chữ ký (delivery `authenticated`) vì là giấy tờ nhạy cảm. **Cấu hình:** biến `CLOUDINARY_URL` (dạng `cloudinary://<api_key>:<api_secret>@<cloud_name>`) chỉ để trong `backend/.env`, không đưa vào git; mỗi người dùng tài khoản miễn phí riêng khi phát triển, bản triển khai dùng tài khoản của nhóm. **Thư mục theo môi trường:** `nha_xe/<APP_ENV>/nhan_su/ho_so` và `.../giay_to`, để ảnh thử không lẫn ảnh thật. **Giới hạn tải lên:** tối đa 5MB, chỉ JPEG / PNG / WebP, kiểm tra theo nội dung thật (`utils/kiem_tra_anh.py`). **Vòng đời ảnh:** đổi ảnh thì tải ảnh mới → lưu DB → mới xóa ảnh cũ (kèm xóa bản lưu tạm của CDN); đọc ảnh cũ và ghi ảnh mới trong một câu lệnh có khóa dòng nên hai người cùng đổi không để sót ảnh rác; gia hạn giấy tờ không xóa ảnh; cho nghỉ việc **giữ** ảnh (hồ sơ giữ lịch sử). **Rủi ro đã chấp nhận (6/11/2026):** chữ ký của link xem ảnh **không tự hết hạn** — ai có link thì xem được lâu dài; chấp nhận ở quy mô bài tập lớn. Nếu cần chặt hơn: cho ảnh đi qua backend (chỉ người có quyền xem được, không có link công khai) hoặc bật Token-based authentication của Cloudinary |
| Real-time | **WebSocket built-in của FastAPI** | Báo khách hàng khi chuyến đổi giờ/đổi xe/gặp sự cố, báo điều độ viên khi phụ xe báo sự cố — không cần polling |
| Tác vụ định kỳ (giữ ghế hết hạn, hoãn chuyến chưa có xe, hàng tồn, nhắc việc — **không** có no-show) | **APScheduler** chạy trong tiến trình backend | Xem mục 5 — cần 1 nơi quét định kỳ các `ve`/`don_hang` quá hạn để chuyển trạng thái, không thể chỉ dựa vào lazy-check như OTP ở bản v1 |
| Containerize | **Docker** (backend), docker-compose cho local dev | Đồng bộ môi trường giữa các thành viên, tránh "chạy được ở máy tôi" |
| Deploy backend | **Render** (free tier, build từ `backend/Dockerfile`) | Cần host giữ kết nối lâu dài cho WebSocket — Vercel (serverless) không phù hợp cho việc này |
| Deploy frontend | **Vercel** (thư mục gốc `frontend/`) | Frontend là HTML/CSS/JS tĩnh (khách hàng) + giao diện di động riêng cho phụ xe (mục `NGHIEP_VU.md` 8.2), tách riêng khỏi backend, deploy free, có CDN |
| Migration DB | File `.sql` + `yoyo-migrations` (production tự chạy lúc container khởi động — mục 8) | Không dùng Alembic vì không có ORM model để tự sinh diff |

---

## 2. Nguyên tắc kiến trúc: 3 lớp (Layering)

Mọi tính năng backend đi qua đúng 3 lớp theo một chiều duy nhất:

```
Route  →  Service  →  Repository  →  PostgreSQL
```

| Lớp | Biết gì | Không được biết gì | Ví dụ |
|---|---|---|---|
| **Route** | HTTP request/response, gọi đúng Service cần dùng | Không viết SQL, không tự quyết định quy tắc nghiệp vụ | `POST /ve/giu-cho` nhận danh sách ghế, gọi `dat_ve_service.giu_cho(...)` |
| **Service** | Quy tắc nghiệp vụ (khi nào làm gì, điều kiện gì thì chặn), điều phối nhiều Repository, quản lý transaction | Không biết gì về HTTP (không có `Request`, không trả JSON response), không tự viết SQL | "Ghế hợp lệ khi 2 khoảng `[thu_tu(đón), thu_tu(trả))` không giao nhau" (`NGHIEP_VU.md` mục 6) nằm ở đây |
| **Repository** | Cách đọc/ghi **một bảng cụ thể** bằng SQL | Không biết quy tắc nghiệp vụ, không biết gì về HTTP | `ve_lock_repository.giu_ghe(...)` khóa dòng `chuyen_xe` bằng `SELECT ... FOR UPDATE` rồi kiểm tra ghế trùng chặng và ghi vé giữ chỗ trong cùng giao dịch |

**Quy tắc chia Repository: theo bảng dữ liệu, không theo route file.** Nhiều route/service khác nhau dùng chung một Repository nếu chúng đụng cùng bảng — ví dụ `nguoi_dung_repository.py` dùng lại bởi cả luồng đăng nhập, quên mật khẩu, và quản lý tài khoản của `quan_ly`.

**Việc gọi dịch vụ ngoài không thuộc Repository** (Repository chỉ lo DB) — đặt trong `services/` dưới dạng service hạ tầng riêng: `email_service.py` (Brevo), `luu_tru_anh_service.py` (Cloudinary), `vnpay_service.py` (VNPay); Service nghiệp vụ gọi tới khi cần.

---

## 3. Cấu trúc thư mục

```
project-root/
├── backend/
│   ├── app/
│   │   ├── main.py            # khởi tạo FastAPI, CORS, đăng ký router, khởi động APScheduler + luồng LISTEN real-time
│   │   ├── config.py          # đọc biến môi trường (.env), các mốc thời gian nghiệp vụ (giữ ghế, nhắc giờ đón...)
│   │   ├── db.py              # connection pool psycopg2 tới Postgres
│   │   │
│   │   ├── schemas/           # 19 file Pydantic — hình dạng request/response
│   │   │                      #   chuyen_quan_ly, chuyen_xe, dia_diem, dieu_do, don_hang, gia_ve, hoan_tien, khieu_nai,
│   │   │                      #   lich_chay, nguoi_dung, nhan_su, nhat_ky, phan_cong_dieu_do, quay_ve,
│   │   │                      #   tai_khoan_can_bo, tim_kiem_chuyen, tuyen_pho_bien, ve, xe
│   │   │
│   │   ├── repositories/      # 37 file raw SQL, chia theo bảng / nhóm bảng
│   │   │   ├── ve_lock_repository.py          # trung tâm: giữ ghế, khóa chuyến FOR UPDATE, chống trùng chặng, hết hạn (NGHIEP_VU mục 6)
│   │   │   ├── ve_repository.py, ve_thanh_toan_repository.py, ve_lich_su_repository.py, ve_nhac_repository.py
│   │   │   ├── dia_diem_repository.py         # khu vực, điểm đón/trả (văn phòng), tuyến + điểm của tuyến
│   │   │   ├── gia_ve_repository.py, lich_chay_repository.py, chuyen_xe_repository.py, xe_repository.py, bien_che_sql.py
│   │   │   ├── tim_kiem_chuyen_repository.py  # SQL chỉ-đọc cho tra cứu chuyến công khai (UC-04)
│   │   │   ├── dieu_do_repository.py, phan_cong_dieu_do_repository.py, su_co_giua_duong_repository.py,
│   │   │   │   su_kien_chuyen_repository.py, nhat_ky_dieu_do_repository.py
│   │   │   ├── don_hang_repository.py, khieu_nai_repository.py          # gửi hàng (NGHIEP_VU mục 10)
│   │   │   ├── quay_ve_repository.py, thong_ke_quay_repository.py
│   │   │   ├── ke_toan_hoan_tien_repository.py, lich_su_hoan_tien_repository.py
│   │   │   ├── nguoi_dung_repository.py, ho_so_khach_hang_repository.py, tai_khoan_can_bo_repository.py
│   │   │   ├── nhan_su_van_hanh_repository.py, giay_to_nhan_su_repository.py, tong_quan_nhan_su_repository.py
│   │   │   ├── nhat_ky_admin_repository.py, nhat_ky_quan_ly_nhan_su_repository.py, nhat_ky_doc_repository.py
│   │   │   ├── thong_bao_repository.py, thong_ke_quan_ly_repository.py
│   │   │   ├── cau_hinh_repository.py, tuyen_pho_bien_repository.py   # hotline chung, thẻ Tuyến phổ biến
│   │   │   └── ma_repository.py               # số thứ tự cho mã tự sinh
│   │   │
│   │   ├── services/          # 40 file quy tắc nghiệp vụ + service hạ tầng
│   │   │   ├── mat_khau_service.py            # đăng ký / đăng nhập / quên mật khẩu (OTP email)
│   │   │   ├── email_service.py               # gửi mail qua Brevo API (HTTPS) — hạ tầng
│   │   │   ├── luu_tru_anh_service.py         # Cloudinary — hạ tầng
│   │   │   ├── websocket_manager.py           # giữ kết nối, gửi thông báo / tín hiệu theo chủ đề
│   │   │   ├── tim_kiem_chuyen_service.py, dat_ve_service.py, ve_service.py, khong_den_service.py, di_chuyen_service.py
│   │   │   ├── thanh_toan_service.py, vnpay_service.py, cong_thanh_toan_gia_service.py   # IPN / kết quả, ký HMAC, cổng giả lập
│   │   │   ├── quay_ve_service.py, thong_ke_quay_service.py
│   │   │   ├── gui_hang_service.py, khieu_nai_service.py, theo_doi_don_service.py
│   │   │   ├── phu_xe_chi_tiet_service.py, su_co_giua_duong_service.py, xe_ve_goc_service.py
│   │   │   ├── dieu_do_service.py, chuyen_xe_service.py, phan_cong_dieu_do_service.py, nhat_ky_dieu_do_service.py,
│   │   │   │   cap_nhat_truc_tiep_service.py
│   │   │   ├── ke_toan_hoan_tien_service.py, thong_bao_khach_service.py
│   │   │   ├── dia_diem_service.py, gia_ve_service.py, lich_chay_service.py, chuyen_service.py, xe_service.py,
│   │   │   │   bien_che_service.py, thong_ke_quan_ly_service.py, cau_hinh_service.py, tuyen_pho_bien_service.py
│   │   │   └── tai_khoan_can_bo_service.py, ho_so_nhan_su_service.py, tong_quan_nhan_su_service.py, nhat_ky_service.py
│   │   │
│   │   ├── routes/            # 20 file APIRouter, mỏng — chỉ gọi service
│   │   │                      #   auth, chuyen (tra cứu công khai), ve, thanh_toan (IPN + trang kết quả VNPay), quay_ve,
│   │   │                      #   gui_hang, khieu_nai, phu_xe, dieu_do, phan_cong_dieu_do, nhat_ky_dieu_do, ke_toan,
│   │   │                      #   quan_ly, cau_hinh, tuyen_pho_bien, tai_khoan_can_bo, nhan_su, nhat_ky, thong_bao, websocket
│   │   │
│   │   ├── jobs/              # 8 job APScheduler, đăng ký trong main.py (bảng ở mục 5)
│   │   │
│   │   ├── middleware/
│   │   │   └── auth_middleware.py   # xác thực JWT, phân quyền theo vai_tro (kể cả la_tai_khoan_goc, DATABASE.md mục 1.1)
│   │   │
│   │   └── utils/             # bien_che, gia (làm tròn), kiem_tra_anh, loi, ma_tu_sinh, so_dien_thoai, tinh_thanh, trang_thai_don
│   │
│   ├── migrations/            # 0001_init_extensions.sql, sau đó YYYYMMDD_HHMM_mo_ta.sql (file mới từ 12/12 có .rollback.sql)
│   ├── scripts/               # seed dữ liệu demo, kiểm thử đồng thời / giao diện chạy tay
│   ├── tests/
│   │   ├── unit/              # test Service / schema, giả lập Repository — không cần DB
│   │   └── integration/       # hiện chưa có test (xem README trong thư mục)
│   ├── .env.example           # mẫu biến môi trường, KHÔNG chứa giá trị thật
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
│
├── frontend/                  # HTML/CSS/JS tĩnh, không framework
│   ├── index.html             # trang chủ công khai (tìm chuyến, tuyến phổ biến, hotline)
│   ├── khach-hang/            # tìm chuyến, đặt vé, thanh toán, vé của tôi, tra cứu đơn hàng, thông báo
│   ├── nhan-vien/             # đăng nhập cán bộ + 7 thư mục vai trò: phu-xe, quay-ve, gui-hang, dieu-do, ke-toan,
│   │                          #   quan-ly, quan-li-nhan-su
│   └── shared/                # api-client.js, auth-check.js, design-tokens.css, hotline.js, thoi-gian-thuc.js,
│                              #   so-dien-thoai.js, hanh-trinh-don.*
│
├── docker-compose.yml         # dev local: backend + Postgres
├── .github/workflows/
│   └── backend-ci.yml         # chạy unit test mỗi khi mở PR vào main (chưa có workflow deploy)
├── ERD.dbml                   # sơ đồ quan hệ các bảng (dbdiagram.io)
├── NGHIEP_VU.md, NGHIEP_VU_GUI_HANG.md, DATABASE.md, UML_DIAGRAMS.md, USE_CASE.puml, LICH_SU_THAY_DOI.md
└── ARCHITECTURE.md            # chính là file này
```

### Giải thích lý do từng thư mục tồn tại

- **`schemas/`** — nơi khai báo "request này cần field gì, kiểu gì, bắt buộc hay không" bằng Pydantic. FastAPI tự đọc các model này để validate và sinh docs.
- **`repositories/`** — nơi duy nhất được phép viết câu SQL. Nếu sau này cần đổi DB hoặc tối ưu 1 câu query, chỉ cần sửa đúng 1 file ở đây, không đụng gì tới `services/` hay `routes/`. `ve_lock_repository.py` là file quan trọng nhất hệ thống — chứa các câu `SELECT ... FOR UPDATE` cho cơ chế chống trùng ghế.
- **`services/`** — nơi chứa "luật chơi" của hệ thống. Đọc thư mục này là hiểu được toàn bộ nghiệp vụ của app mà không cần biết SQL hay HTTP là gì. `dat_ve_service.py` là service phức tạp nhất, đối chiếu trực tiếp với `NGHIEP_VU.md` mục 3.4 + 6.
- **`routes/`** — chỉ là lớp giao tiếp HTTP, cực mỏng, hầu như chỉ có 3-5 dòng mỗi endpoint. Tách riêng `phu_xe.py` khỏi `quay_ve.py`/`dieu_do.py` vì phụ xe dùng giao diện di động riêng (`NGHIEP_VU.md` mục 8.2), không phải dashboard desktop như các vai trò cán bộ khác.
- **`jobs/`** — khác hẳn `routes/`: không được HTTP request gọi tới, mà chạy tự động theo lịch (APScheduler). Cần vì `NGHIEP_VU.md` mục 5/9 yêu cầu **ghi nhận vĩnh viễn** trạng thái `het_han` (còn `khong_den` — dùng để đếm vi phạm no-show — được ghi theo thao tác của phụ xe, không phải job, mục 5) — không thể chỉ tính toán "ảo" mỗi lần có người hỏi, phải có thời điểm thực sự ghi vào DB.
- **`migrations/`** — lịch sử thay đổi cấu trúc database, thay cho việc chỉnh tay trực tiếp trên Postgres. Một số quy tắc dữ liệu đặt ở **trigger DB** thay vì Service để mọi đường ghi đều bị ràng buộc: **mã hiển thị không sửa được** (`ma` của khu vực/điểm/tuyến/loại xe, `ma_ve` — `DATABASE.md` mục 10) và **chặn đổi khu vực của điểm đón/trả**. Việc **sinh** các mã đó do hàm Python làm (`utils/ma_tu_sinh.py` + `repositories/ma_repository.py`).
- **`tests/unit/` vs `tests/integration/`** — unit test kiểm tra logic nghiệp vụ (Service) bằng cách giả lập Repository, chạy cực nhanh, không cần DB. Integration test (kiểm tra Repository trên Postgres thật) **hiện chưa có** — phần khóa dòng / chống trùng được kiểm chứng bằng script chạy tay trên DB thử (`backend/scripts/kiem_thu_dong_thoi_gui_hang.py` và các lần kiểm thử ghi trong `LICH_SU_THAY_DOI.md`).
- **`frontend/`** tách khỏi `backend/` hoàn toàn, và tách thư mục khách hàng / cán bộ vì 2 nhóm người dùng có nhu cầu giao diện khác hẳn nhau (khách hàng dùng trình duyệt thường; phụ xe dùng điện thoại di động, thao tác nhanh trên danh sách khách lên/xuống từng điểm — không quét mã gì cả, chỉ cần màn hình cảm ứng bình thường, xem `NGHIEP_VU.md` mục 8.2).

---

## 4. Chiến lược Database & Migration

- Mỗi thay đổi cấu trúc DB (tạo bảng, thêm cột, thêm index) viết thành 1 file `.sql` trong `migrations/`. File đầu là `0001_init_extensions.sql`, các file sau đặt tên theo thời điểm `YYYYMMDD_HHMM_mo_ta.sql` (VD `20261215_1100_cau_hinh_he_thong.sql`) để nhiều người cùng thêm không trùng số. Từ 12/12/2026 mỗi file mới có thêm `<tên>.rollback.sql` (yoyo dùng khi hoàn tác).
- Dùng thư viện `yoyo-migrations` (nhẹ, hoạt động trực tiếp với raw SQL, không cần ORM) để chạy migration tự động và track file nào đã chạy.
- **Tuyệt đối không sửa trực tiếp trên Postgres production** mà không ghi lại thành file migration.
- Không trộn lẫn các câu query thử/debug vào chung file với migration — migration chỉ chứa DDL (CREATE/ALTER TABLE) và seed data cần thiết (VD tài khoản `quan_ly` gốc, danh mục `loai_hang` mặc định).
- **Chống trùng ghế không dựa vào index**: `ve_lock_repository.giu_ghe` khóa đúng **1 dòng `chuyen_xe`** (`SELECT ... FOR UPDATE`) trước khi đọc các vé của chuyến, nên 2 người giữ ghế cùng chuyến luôn xếp hàng lần lượt — đúng dù chưa có index. **Lưu ý (đối chiếu DB 15/12/2026):** hiện **chưa có** index `ve(chuyen_id, ...)`; các truy vấn vé theo chuyến đang quét theo bảng — khi dữ liệu lớn nên thêm index này bằng 1 migration mới. `don_hang` không còn cơ chế khóa dòng tương tự (đã bỏ chống quá tải tự động, `NGHIEP_VU.md` mục 10.2) — chỉ cần index thường `don_hang(tuyen_id) WHERE chuyen_id IS NULL` (`DATABASE.md` mục 5.2).

---

## 5. Chiến lược xử lý "hết hạn" — giữ ghế & no-show

Đây là mảng kỹ thuật mới so với bản v1 (bản v1 chỉ có OTP hết hạn, kiểm tra lazy lúc xác thực là đủ). Domain nhà xe có nhiều mốc thời gian cần **tự chuyển trạng thái dù không ai gọi API** (`NGHIEP_VU.md` mục 5, 8.2, 9):

| Việc cần làm | Khi nào | Cơ chế |
|---|---|---|
| `giu_cho` → `da_thanh_toan` (thanh toán ngay) | VNPay báo giao dịch thành công | **Webhook/IPN**: VNPay gọi ngược endpoint riêng (`GET /thanh-toan/vnpay/ipn`) kèm chữ ký `vnp_SecureHash`, ngay khi có kết quả — xử lý **tức thời**, không đợi job định kỳ. Đây là đường đi chính, nhanh hơn hẳn lazy-check/job. Dùng chung đúng cơ chế này cho cả thanh toán online (khách tự redirect) lẫn QR hiện tại quầy (nhân viên tạo hộ giao dịch) |
| `giu_cho` → `het_han` | Giữ tạm lúc chọn ghế: quá `HAN_GIU_TAM_PHUT` (10 phút). Thanh toán ngay: quá `HAN_THANH_TOAN_NGAY_PHUT` (5 phút) kể từ lúc tới màn thanh toán, cộng `HAN_DE_DUNG_TRE_IPN_PHUT` (2 phút) chờ IPN trễ — **mà không có webhook nào báo về** | **Lazy-check** (mọi truy vấn "ghế còn trống"/"trạng thái vé" so `now() > han_giu_cho_den` ngay trong câu SQL) **+ job định kỳ** (mục dưới) làm lưới an toàn — webhook là đường đi chính, 2 cơ chế này chỉ xử lý trường hợp khách bỏ dở không có tín hiệu gì (đóng tab, mất mạng) |
| `giu_cho` / `da_thanh_toan` → `khong_den` | Phụ xe bấm "Bắt đầu di chuyển" rời điểm đón và tích xác nhận khách không đến (`NGHIEP_VU.md` mục 8.2 điểm 6) | **Theo thao tác, KHÔNG có job** (`services/khong_den_service.py`) — hệ thống không tự suy từ giờ trên lịch vì xe có thể trễ / hoãn, phụ xe linh động đợi khách |
| Gỡ ghi nhận "không đến" (tích nhầm, khách đuổi kịp) | Xe chưa tới điểm kế tiếp | **Theo thao tác** — phụ xe hoàn tác |
| ~~Hoàn 100% cho vé khi `gap_su_co` do lỗi nhà xe kéo dài ≥3 tiếng~~ — **bỏ 07/12/2026** | — | Thay bằng: lỗi nhà xe, xe dừng (`gio_bat_dau_su_co`) **đủ 2 tiếng** → khách không muốn chờ được **hủy vé nhận hoàn 100%** — **theo thao tác** phụ xe tại chỗ (`POST /phu-xe/chuyen/{id}/ve/{ve_id}/huy-hoan-tien`) hoặc quầy (UC-41); khách chờ tiếp không hoàn. Không có job — `services/su_co_giua_duong_service.py` |
| Cảnh báo `dieu_do_vien` khi chuyến sắp chạy mà chưa gán xe (UC-44) | Chuyến `chua_khoi_hanh` chưa có xe còn ≤ 48 tiếng tới `gio_khoi_hanh`, nhắc lại mức **khẩn** khi còn ≤ 6 tiếng (`NGHIEP_VU.md` mục 3.5) | **Job 5 phút** (`jobs/quet_chuyen_chua_co_xe.py`) — gửi cho điều độ viên phụ trách tuyến, mỗi mức 1 lần; **không** tự gán xe |
| Nhắc `quan_ly` sinh thêm chuyến / tạo bộ giá nối tiếp (`jobs/nhac_quan_ly.py`) | Cặp lịch đang áp dụng còn chuyến ≤ 7 ngày (hoặc hết/chưa sinh), bộ giá cuối kết thúc trong ≤ 14 ngày (hoặc hết/chưa có) | **Job định kỳ** (07:00 giờ Việt Nam mỗi ngày, và 1 lần ngay sau khi khởi động vì dịch vụ có thể ngủ/khởi động lại) — chỉ gửi thông báo kèm đường dẫn, mỗi tình trạng một lần, **không** tự sinh chuyến hay tạo giá |
| Tự động chuyển "đang hoãn" khi tới giờ chạy mà chưa gán được xe (UC-44) | Chuyến `chua_khoi_hanh` có `xe_id IS NULL` và `gio_khoi_hanh <= now()` (`NGHIEP_VU.md` mục 3.3) | **Job định kỳ** (`jobs/quet_chuyen_chua_co_xe.py`) — bật `dang_hoan = true` kèm lý do "Chưa có xe" (không dời `gio_khoi_hanh`), báo khách qua WebSocket. Dùng chung đúng cơ chế "đang hoãn" của UC-20 (kể cả quyền hủy nhận hoàn UC-41) — chỉ khác lúc điều độ viên tìm được xe thì gán thẳng `xe_id`, không qua `xe_thuc_te_id` |
| Cảnh báo (7 ngày) rồi chuyển "hàng tồn" (14 ngày) khi hàng chờ quá lâu tại điểm nhận (UC-25) | `don_hang.trang_thai = 'cho_lay'` đã đủ 7 hoặc 14 ngày kể từ `thoi_gian_den_diem_nhan` (`NGHIEP_VU.md` mục 10.3.1) | **Job mỗi giờ** (`jobs/quet_hang_ton.py`, kèm nhắc "chưa gọi báo người nhận" sau 24 giờ) — mốc 7 ngày chỉ bật `co_canh_bao_cho_lau = true` (nhắc nhân viên gửi hàng xử lý, UC-25); mốc 14 ngày chuyển `trang_thai = 'qua_han_luu_kho'`. Cả 2 mốc đều **không tự hủy/thanh lý** gì cả, chỉ nhắc con người xử lý |
| Hỏi VNPay kết quả giao dịch đang chờ | Chỉ khi `VNPAY_CHE_DO=sandbox`: lượt thanh toán đang chờ mà IPN chưa tới (khách trả xong rồi đóng trình duyệt) | **Job 60 giây** (`jobs/quet_giao_dich_vnpay.py`, gọi querydr) — bắt các ca đó trước khi vé hết hạn; chế độ giả lập tự gọi IPN nên không cần |
| Nhắc khách sắp đến giờ đón | Vé chắc chắn đi, còn ≤ `NHAC_TRUOC_GIO_DON_PHUT` (120 phút) tới giờ đón tại điểm đón của vé | **Job 5 phút** (`jobs/quet_nhac_sap_di.py`) — 1 thông báo cho mỗi lượt đặt rồi đánh dấu đã nhắc |
| Nhắc quầy vé gọi khách "trả tại quầy" | Lượt đặt chỗ trả tiền tại quầy sắp tới giờ chạy mà chưa trả | **Job 1 phút** (`jobs/nhac_khach_quay_ve.py`) — nhắc nhân viên quầy vé, mỗi nhân viên + lượt đặt 1 lần, tự gỡ nhắc khi đã xử lý |
| Cảnh báo giấy tờ nhân sự sắp / đã hết hạn (UC-49) | Bằng lái, giấy khám sức khỏe sắp hết hạn hoặc đã hết | **Job 24 giờ** (`jobs/canh_bao_giay_to.py`) — chỉ nhắc, không khóa tài khoản / gỡ biên chế |

- **Vì sao `khong_den` không dùng job hay lazy-check**: chỉ người trên xe biết khách có tới hay không; mốc giờ trên lịch sai khi xe trễ hoặc chuyến đang hoãn và từng làm khách bị phạt oan.
- **Webhook không thay thế được job/lazy-check hoàn toàn**: cổng thanh toán có thể không gọi được (mất mạng phía khách, khách đóng tab giữa chừng) — luôn cần 1 "lưới an toàn" cuối cùng để không giữ ghế vô thời hạn.
- **`jobs/quet_ve_het_han.py`** chạy bằng APScheduler ngay trong tiến trình FastAPI (không cần service riêng, không cần Celery/Redis — quy mô BTL không cần hàng đợi phức tạp): mỗi 1 phút, chuyển `het_han` các vé giữ tạm đã quá `han_giu_cho_den` và báo khách.
- **Toàn bộ 8 job** đăng ký trong `main.py`: `quet_ve_het_han` (1 phút), `quet_chuyen_chua_co_xe` (5 phút), `quet_giao_dich_vnpay` (60 giây, chỉ sandbox), `quet_hang_ton` (1 giờ), `quet_nhac_sap_di` (5 phút), `nhac_khach_quay_ve` (1 phút), `canh_bao_giay_to` (24 giờ), `nhac_quan_ly` (07:00 giờ VN + 1 lần sau khi khởi động).
- Chu kỳ quét 1 phút là đủ chính xác cho mốc 5 phút của "thanh toán ngay" — trường hợp cần phản hồi tức thời (thanh toán thành công) đã có webhook lo, job chỉ là lưới an toàn.

---

## 6. Chiến lược Real-time

Dùng WebSocket có sẵn trong FastAPI, không polling:

- Khách hàng mở kết nối WebSocket tới `/ws` kèm token xác thực khi đang xem lịch sử vé/theo dõi chuyến sắp đi.
- Phụ xe (giao diện di động) mở kết nối riêng để nhận cập nhật khi điều độ viên đổi xe/hủy chuyến sự cố.
- Khi 1 Service hoàn tất hành động cần thông báo, gọi tới `websocket_manager` để **broadcast** tới đúng client liên quan:
  - Đổi xe trước giờ khởi hành / đổi ghế (`NGHIEP_VU.md` mục 3.3) → báo khách có vé trên chuyến đó.
  - Chuyến chuyển `gap_su_co` → báo điều độ viên phụ trách tuyến của chuyến ngay lập tức (tuyến chưa có ai thì báo mọi điều độ viên đang hoạt động, không có thì báo quản lý).
  - Phụ xe xác nhận đến từng điểm trung gian → cập nhật ETA cho khách đang chờ đón ở điểm phía sau (`NGHIEP_VU.md` mục 8.2 điểm 5).
- **2 loại tin trên cùng 1 đường dây** (từ 12/12/2026 mỗi người giữ được **nhiều kết nối** — nhiều tab cùng nhận; trước đó tab sau ghi đè tab trước):
  - **Thông báo** `{"noi_dung": ...}` (`broadcast_sync`): đã lưu `thong_bao` trước, hiện ở chuông.
  - **Tín hiệu** `{"loai": ..., ...}` (`gui_su_kien_sync`): KHÔNG lưu, không hiện ở chuông — chỉ báo trang đang mở tải lại. Chuông thông báo (`quan-ly/thong-bao.js`) nhận và phát lại thành sự kiện trang `nv-tin-hieu`. Hiện có `chuyen_cap_nhat` (chốt 07/12/2026): sau **mọi thao tác ghi thành công của phụ xe trên 1 chuyến** (dependency chung của router `/phu-xe`, `services/cap_nhat_truc_tiep_service.py`) → điều độ viên phụ trách tuyến nhận tín hiệu, trang Điều hành / Tổng quan tải lại ngay (không đợi lượt tự làm mới), hộp chi tiết đang mở đúng chuyến đó cũng làm mới.
- Route `routes/websocket.py` chỉ lo việc nhận/giữ kết nối, xác thực token lúc connect — không chứa nghiệp vụ.

### 6.1. Real-time theo chủ đề (chốt 12/12/2026)

- **Nguồn tín hiệu ở DB:** trigger trên `ve`, `chuyen_xe`, `don_hang` (migration `20261212_1100`) gọi `pg_notify('thay_doi', {"chu_de": [...]})` mỗi khi có dòng đổi — bắt được **mọi** thay đổi, kể cả job nền, không phải sửa từng chỗ trong service. Postgres tự gộp các NOTIFY trùng trong 1 giao dịch.
- **Chủ đề:** `chuyen:<id>` (vé / chuyến / đơn trên chuyến), `tuyen:<id>` (chuyến của tuyến), `van_phong:<id>` (vé theo điểm đón, đơn theo văn phòng gửi / nhận).
- **Backend:** 1 luồng nền giữ 1 kết nối Postgres riêng `LISTEN thay_doi` (tự nối lại, giữ sống qua pooler — Supabase **Session pooler** hỗ trợ LISTEN), chuyển tín hiệu về vòng lặp chính; `websocket_manager` gộp tín hiệu 0,4 giây rồi gửi `{"loai": "thay_doi", "chu_de": [...]}` **chỉ tới kết nối đang theo dõi đúng chủ đề**. Chỉ báo "có thay đổi", **không gửi dữ liệu** — trang tự gọi API (có kiểm tra quyền), nên không lộ dữ liệu giữa văn phòng / tuyến.
- **Kết nối không đăng nhập** được phép (khách xem sơ đồ ghế) — chỉ nhận tín hiệu theo chủ đề, không nhận thông báo. Token sai / hết hạn vẫn bị từ chối.
- **Gửi từ code đồng bộ** (route sync chạy trong threadpool): `broadcast_sync` / `gui_su_kien_sync` đưa coroutine về đúng vòng lặp chính (`run_coroutine_threadsafe`), lỗi ghi log (trước đây `asyncio.run` + bỏ qua lỗi im lặng). Kết nối chết tự gỡ khi gửi lỗi.
- **Giao diện:** `frontend/shared/thoi-gian-thuc.js` (`ThoiGianThuc.theoDoi(khoa, chuDe, fn, {ban})`) — kết nối riêng, đăng ký chủ đề, gộp 600 ms, **hoãn khi người dùng đang thao tác** (hộp hỏi đang mở, đang gõ, hoặc `ban()` của trang), tự nối lại (chờ tăng dần) và tải lại 1 lần sau khi nối lại.
- **Màn hình đang dùng:** sơ đồ ghế khách đặt vé + quầy bán vé (`chuyen:`; ghế đang chọn bị người khác lấy thì bỏ và báo), trang Gán xe (`tuyen:` các tuyến phụ trách), màn chuyến đang chạy của phụ xe (`chuyen:`), danh sách lượt vé ở quầy (`van_phong:` văn phòng mình), tab Hàng đến / Hàng chờ lâu / Đơn gửi đi của gửi hàng (`van_phong:` văn phòng đang xem). Không dùng cho thống kê, danh mục, báo cáo.
- **Nhiều tiến trình:** mỗi tiến trình tự LISTEN nên vẫn đúng khi chạy nhiều tiến trình; riêng thông báo cá nhân (`broadcast_sync`) vẫn chỉ tới kết nối nằm cùng tiến trình — khi cần chạy nhiều tiến trình thì chuyển thông báo sang cùng cơ chế NOTIFY.

---

## 7. Docker

**`backend/Dockerfile`** — ý chính:
- Base image `python:3.12-slim`.
- Copy `requirements.txt` và cài dependency **trước** khi copy code — tận dụng cache của Docker.
- Dùng `psycopg2-binary` (không cần compiler trong image).
- Lệnh khởi động: `yoyo apply --batch --no-config-file --database "$DATABASE_URL" ./migrations && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}` — migration lỗi thì server không khởi động.

**`.dockerignore`** — loại `__pycache__/`, `*.pyc`, `.env`, `.env.*`, `venv/`, `.git/`, `tests/` ra khỏi image.

**`docker-compose.yml`** — dựng backend + Postgres cho dev local:
```yaml
services:
  backend:
    build: ./backend
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload   # ghi đè CMD: dev KHÔNG tự chạy migration
    ports: ["8000:8000"]
    env_file: ./backend/.env
    depends_on:
      db:
        condition: service_healthy
    volumes: ["./backend:/app"]
  db:
    image: postgres:16
    environment:
      POSTGRES_DB: nha_xe
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres_dev_only   # chỉ dùng cho máy dev
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
    volumes: ["pgdata:/var/lib/postgresql/data"]
    ports: ["5433:5432"]   # 5433 ở máy để không đụng Postgres cài sẵn
volumes:
  pgdata:
```
Thành viên mới chỉ cần `docker compose up -d` rồi chạy migration (mục 10) là có đủ backend + database local, không cần cài Postgres tay.

**Frontend không cần Docker** — Vercel build/serve trực tiếp từ source.

---

## 8. Chiến lược Deploy Production (Free)

| Thành phần | Nơi deploy | Lưu ý |
|---|---|---|
| Frontend (khách hàng + nhân viên) | Vercel, thư mục gốc `frontend/` | Tự deploy khi push `main`. `frontend/shared/api-client.js` gọi backend Render khi không chạy ở localhost / IP LAN |
| Backend | Render (Free Web Service, Docker) | Tự build lại từ `backend/Dockerfile` khi push `main`. Free **ngủ sau ~15 phút không có traffic** — job định kỳ (mục 5) không chạy trong lúc ngủ; `nhac_quan_ly` chạy bù 1 lần sau khi thức dậy |
| Database | Supabase Postgres, kết nối qua **Session pooler** | Session pooler giữ được `LISTEN` cho real-time (mục 6.1). Connection string đặt ở biến `DATABASE_URL` trên Render |
| Migration khi deploy | **Tự chạy lúc container khởi động** (CMD của Dockerfile, mục 7) | Không cần bước riêng trong CI và không ai phải chạy tay trên Supabase; migration lỗi thì bản mới không lên |
| Email / ảnh / thanh toán | Brevo API, Cloudinary, VNPay | Khóa API đặt ở biến môi trường của Render |

Biến môi trường (JWT secret, DB connection string, khóa Brevo / Cloudinary / VNPay) cấu hình trực tiếp trên dashboard của Render — **không commit vào git dưới bất kỳ hình thức nào**, kể cả file tên lạ như `.env.py` (bài học từ bản v1: file này đã bị lộ vì `.gitignore` chỉ có pattern `*.env`, không khớp `.env.py`).

---

## 9. Checklist bảo mật (rút kinh nghiệm từ bản v1)

Trạng thái đối chiếu code ngày 15/12/2026:

- [x] `.gitignore` chặn đúng mọi biến thể file env: `.env`, `.env.*`, `*.env` (giữ lại `*.env.example`), cùng `yoyo.ini`.
- [x] Không có secret nào trong code — chỉ đọc từ biến môi trường (`config.py`).
- [x] CORS chỉ cho phép các domain liệt kê trong biến `CORS_ORIGINS` (không dùng `"*"`).
- [x] Không bật chế độ debug của FastAPI.
- [x] JWT secret đọc từ biến môi trường (đặt chuỗi dài, ngẫu nhiên trên Render).
- [ ] **Rate limiting — chưa có** cho đăng nhập, gửi/xác nhận OTP, giữ ghế. Rủi ro đã biết: spam giữ ghế làm nghẽn ghế thật trong thời hạn giữ tạm.
- [x] Mọi câu SQL dùng parameterized query (`%s`), không nối chuỗi giá trị người dùng nhập.
- [x] Quên mật khẩu không tiết lộ email có tồn tại hay không (`NGHIEP_VU.md` mục 2.1).
- [x] API sơ đồ ghế / tra cứu chuyến chỉ trả trạng thái ghế, không trả tên / SĐT người giữ; tra cứu đơn hàng công khai không trả tên / SĐT / cước.
- [x] `routes/thanh_toan.py` (IPN, trang kết quả) kiểm tra **chữ ký HMAC-SHA512** (`vnpay_service.py`) và số tiền trước khi ghi nhận — request không có chữ ký đúng bị từ chối.
- [x] Thông tin tài khoản nhận hoàn tiền chỉ trả qua các route `ke_toan.py` (yêu cầu vai trò `ke_toan`), không lộ qua tra cứu của quầy vé (`NGHIEP_VU.md` mục 8.4).

---

## 10. Hướng dẫn bắt đầu cho thành viên mới

```bash
git clone https://github.com/nguyenvietanhit19/Project1_HeThongQuanLyNhaXeKhachLienTinh.git
cd Project1_HeThongQuanLyNhaXeKhachLienTinh
cp backend/.env.example backend/.env   # điền giá trị thật (xin từ trưởng nhóm, không tự bịa)
docker compose up -d                   # dựng backend + Postgres local
docker compose exec backend sh -c 'yoyo apply --database "$DATABASE_URL" ./migrations'   # chạy migration (lần đầu và mỗi khi có file mới)
docker compose exec backend python -m pytest tests/unit -q                               # chạy unit test
```
Sau đó backend chạy tại `http://localhost:8000/docs` (Swagger UI tự sinh — dùng luôn để test API).

Frontend: mở thư mục `frontend/` bằng Live Server (VSCode) tại `http://127.0.0.1:5500`; `shared/api-client.js` tự trỏ về `http://localhost:8000`. Nhớ test cả trang khách hàng lẫn trang cán bộ.

---

## 11. Quy ước đặt tên

- Tên bảng, cột, biến trong Python: `snake_case` không dấu tiếng Việt trong tên (dữ liệu bên trong vẫn lưu tiếng Việt có dấu bình thường).
- Tên file/thư mục: nhất quán `snake_case`.
- Mỗi Repository/Service là 1 module đặt tên theo entity số ít + hậu tố: `ve_repository.py`, `dat_ve_service.py`.
