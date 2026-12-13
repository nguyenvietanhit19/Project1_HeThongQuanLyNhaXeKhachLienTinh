# Thiết kế cơ sở dữ liệu — Hệ thống Quản lý Nhà xe Khách

Tài liệu này mô tả đầy đủ cấu trúc bảng của cơ sở dữ liệu (PostgreSQL), bám sát đúng nghiệp vụ đã chốt trong `NGHIEP_VU.md`. Đọc cùng `NGHIEP_VU.md` để hiểu vì sao mỗi bảng/cột tồn tại — file này chỉ tập trung vào **cấu trúc dữ liệu**.

---

## 0. Quy ước chung

- **Khóa chính**: dùng `UUID` (sinh bằng `gen_random_uuid()`) thay vì số tự tăng — tránh lộ tổng số bản ghi (VD tổng số vé đã bán) và tránh đoán ID liên tiếp để dò dữ liệu.
- **Thời gian**: dùng `TIMESTAMPTZ` (có timezone), không dùng `TIMESTAMP` thường.
- **Enum trạng thái**: triển khai bằng `TEXT` kèm ràng buộc `CHECK`, không dùng kiểu `ENUM` gốc của Postgres — vì hệ thống migrate bằng file `.sql` thuần (không có ORM), thêm 1 giá trị enum mới vào kiểu `ENUM` gốc đòi hỏi `ALTER TYPE` chạy tách rời transaction, bất tiện khi viết migration; dùng `CHECK` thì chỉ cần `ALTER TABLE ... DROP/ADD CONSTRAINT` như mọi thay đổi khác.
- **Mật khẩu**: cột `mat_khau` luôn lưu giá trị đã băm (bcrypt, giữ nguyên thư viện từ bản v1), không bao giờ lưu plaintext.
- **Xóa dữ liệu**: hệ thống không xóa cứng (`DELETE`) tài khoản/vé/đơn hàng — khóa/vô hiệu hóa bằng cờ boolean hoặc chuyển trạng thái, giữ lại lịch sử (`NGHIEP_VU.md` mục 8.7 điểm 5: "không xóa vĩnh viễn, giữ lịch sử").
- **Class Table Inheritance cho `nguoi_dung`**: bảng `nguoi_dung` là bảng cha chung cho mọi vai trò **có tài khoản đăng nhập**; mỗi vai trò có bảng con riêng chứa cột chỉ áp dụng cho vai trò đó — tránh một bảng khổng lồ với hàng loạt cột `NULL` tùy vai trò. **Tài xế không có bảng con trong `nguoi_dung`** vì không có tài khoản (`NGHIEP_VU.md` mục 3.2/8.3) — xem mục 1.3.
- **Mã hiển thị `ma` (mục 10)**: `khu_vuc`, `diem_don_tra`, `tuyen`, `loai_xe`, `chuyen_xe` (và `ve.ma_ve`) có thêm cột mã (TEXT NOT NULL UNIQUE) do **hàm Python tự sinh lúc `INSERT`** (`app/utils/ma_tu_sinh.py`, số thứ tự lấy từ sequence) — chỉ để người đọc/tra cứu (`NGHIEP_VU.md` mục 3.6), **không thay `id`**: mọi khóa ngoại vẫn trỏ về `id` UUID. Mã không sửa được (trigger BEFORE UPDATE giữ nguyên, trừ mã chuyến) và số thứ tự không tái sử dụng.
- **Mã nhân viên `ma` (mục 10.2)**: `nguoi_dung.ma` (cán bộ) và `nhan_su_van_hanh.ma` (tài xế) — tiền tố theo vai trò + số tự tăng 4 chữ số (`PX0001`...), sinh lúc tạo và **không đổi**. Khác các mã ở trên: cột **cho phép trống** (khách hàng và hồ sơ phụ xe không có mã riêng).
- **Không có bảng gán nhân sự theo từng chuyến** (`phan_cong_chuyen`) — quyết định có chủ đích của `NGHIEP_VU.md` mục 3.2: tài xế/phụ xe của 1 chuyến luôn suy ra từ `xe_nhan_su` tại thời điểm truy vấn, không lưu tĩnh.
- **Không có ràng buộc `UNIQUE(chuyen_id, so_ghe)` trên bảng `ve`** — cố ý: 1 ghế hợp lệ có nhiều vé cùng lúc nếu chặng không giao nhau (`NGHIEP_VU.md` mục 6). Chống trùng ghế thực hiện bằng khóa dòng (`SELECT ... FOR UPDATE`) + kiểm tra overlap ở tầng Service, không phải constraint của DB.

---

## 1. Tài khoản & nhân sự

### 1.1. `nguoi_dung` (bảng cha — mọi vai trò **có** tài khoản)

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `email` | TEXT NOT NULL UNIQUE | Định danh đăng nhập — kế thừa nguyên cơ chế từ bản v1 (`GiaoThongAnToan_API/routes/auth.py`), `NGHIEP_VU.md` mục 2.1 |
| `mat_khau` | TEXT NULLABLE | Hash bcrypt; **NULL** chỉ với tài khoản `quan_ly` gốc mới seed (tự đặt qua Quên mật khẩu); cán bộ khác được tạo kèm mật khẩu ban đầu mặc định (UC-36) |
| `ho_ten` | TEXT NOT NULL | |
| `so_dien_thoai` | TEXT NOT NULL | Bắt buộc với mọi vai trò từ bản viết lại này (khác bản v1) — dùng để nhân viên quầy vé tra cứu (mục 8.4), liên hệ khi cần; **không dùng để đăng nhập/xác thực** (mục 2.1). Lưu ở **dạng chuẩn hóa bắt đầu bằng `0`** (bỏ khoảng trắng/dấu, `+84`/`84` đổi thành `0`); hợp lệ khi khớp `0[35789]\d{8}` (di động) hoặc `02\d{9}` (số bàn) — kiểm tra ở backend (`utils/so_dien_thoai.py`) và giao diện (`frontend/shared/so-dien-thoai.js`), 2 nơi phải khớp nhau |
| `vai_tro` | TEXT NOT NULL, CHECK IN (`khach_hang`, `phu_xe`, `nhan_vien_quay_ve`, `nhan_vien_gui_hang`, `dieu_do_vien`, `ke_toan`, `quan_ly_nhan_su`, `quan_ly`) | Quyết định bảng con nào áp dụng. `phu_xe` là 1 trong 2 `chuc_danh` của `nhan_vien_van_hanh` — chỉ `chuc_danh = phu_xe` có tài khoản (mục 3.2). `ke_toan` phụ trách hoàn tiền, phạm vi toàn hệ thống (mục 2 `NGHIEP_VU.md`). `quan_ly_nhan_su` chỉ quản lý tài khoản/nhân sự cấp vận hành (không `ke_toan`/`quan_ly`), cũng phạm vi toàn hệ thống (mục 8.9 `NGHIEP_VU.md`) |
| `dang_hoat_dong` | BOOLEAN NOT NULL DEFAULT true | `false` = tài khoản bị khóa (mục 8.7 điểm 5) |
| `la_tai_khoan_goc` | BOOLEAN NOT NULL DEFAULT false | Chỉ có ý nghĩa khi `vai_tro = 'quan_ly'` — đánh dấu tài khoản `quan_ly` gốc, seed lúc khởi tạo hệ thống (`NGHIEP_VU.md` mục 2). Tài khoản này **không thể bị khóa** (UC-37) và là `quan_ly` **duy nhất** tạo thêm được `quan_ly`/`quan_ly_nhan_su` khác (UC-36) — kiểm tra quyền ở Service. Ràng buộc "tối đa 1 dòng `true`" thực hiện bằng partial unique index: `CREATE UNIQUE INDEX ... ON nguoi_dung ((true)) WHERE la_tai_khoan_goc = true` |
| `da_xac_nhan` | BOOLEAN NOT NULL DEFAULT false | `true` sau khi `khach_hang` xác thực OTP; cán bộ do UC-36 tạo thì `true` ngay lúc tạo (email do công ty cấp) |
| `ma_xac_nhan` | TEXT NULLABLE | Mã OTP 6 số — tên cột giữ nguyên như bản v1 để tái dùng thẳng `email_service.py`/`mat_khau_service.py` |
| `ma_het_han` | TIMESTAMPTZ NULLABLE | Hạn hiệu lực của `ma_xac_nhan` — mặc định 1 phút (mục 2.1) |
| `ma` | TEXT NULLABLE, `UNIQUE` khi khác `NULL` | **Mã nhân viên** (không liên quan `ma_xac_nhan` ở trên, đó là OTP): tự sinh lúc tạo tài khoản cán bộ (UC-36), dạng `PX0001` / `QV0001` / `GH0001` / `DDV0001` / `KT0001` / `NS0001` / `QL0001`; tài khoản `quan_ly` gốc là `QL0000`. **`khach_hang` luôn `NULL`.** Không đổi sau khi cấp. Tiền tố phải đúng `vai_tro`. Cho phép trống kể cả với cán bộ (script seed demo chèn thẳng) — xem mục 10.2 |
| `ngay_tao` | TIMESTAMPTZ NOT NULL DEFAULT now() | |

### 1.2. `ho_so_khach_hang` (con — vai_tro = `khach_hang`)

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `nguoi_dung_id` | UUID PK, FK → `nguoi_dung(id)` ON DELETE CASCADE | |
| `khoa_thanh_toan_tai_quay` | BOOLEAN NOT NULL DEFAULT false | Đủ N lần vi phạm no-show (mục 9) → tự động `true`, chỉ còn đặt được vé kiểu "thanh toán ngay". Phụ xe hoàn tác đúng lần vi phạm làm khóa thì tự gỡ về `false` |
| `bi_khoa` | BOOLEAN NOT NULL DEFAULT false | Vi phạm nghiêm trọng hơn ngưỡng thứ 2 (mục 9) — **hệ thống tự đặt, không ai mở lại** (khách bị khóa coi như mất tài khoản). Khác `nguoi_dung.dang_hoat_dong`, chỉ do UC-37 khóa/mở **cán bộ** |
| `ly_do_khoa` | TEXT NULLABLE | |

Số lần vi phạm no-show **không lưu thành cột đếm riêng** (mục 7) — tính động bằng đếm `ve` của khách có `trang_thai = 'khong_den'`, theo đúng định nghĩa 1 loại vi phạm duy nhất ở mục 9 `NGHIEP_VU.md`.

### 1.3. `ho_so_can_bo_diem` (con dùng chung — `nhan_vien_quay_ve`, `nhan_vien_gui_hang`)

Cả 2 vai trò chỉ cần thêm đúng 1 thông tin giống nhau: văn phòng phụ trách hiện tại (chọn lúc tạo tài khoản, đổi được khi điều chuyển — nhánh kèm theo UC-36 `NGHIEP_VU.md`; mỗi cán bộ đúng 1 dòng nên đổi là `UPDATE`) — gộp chung 1 bảng con, phân biệt qua `nguoi_dung.vai_tro`. **`dieu_do_vien` không còn gắn văn phòng** (phụ trách theo tuyến — nhóm đã duyệt, xem `DIEU_DO_VIEN_THEO_TUYEN_DE_XUAT.md`) nên không có dòng nào ở bảng này; UC-36 chặn việc gán văn phòng cho vai trò này.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `nguoi_dung_id` | UUID PK, FK → `nguoi_dung(id)` ON DELETE CASCADE | |
| `van_phong_id` | UUID NOT NULL, FK → `diem_don_tra(id)` | Bắt buộc `loai = 'van_phong'` — phạm vi thao tác được xác thực ở BE |

Migration triển khai: `20261002_0900_ho_so_va_thanh_toan_gui_hang.sql`. Văn phòng được gán lúc tạo tài khoản cán bộ (UC-36); đổi sau đó qua nhánh "Đổi văn phòng" của UC-36, hoặc `PUT /quan-ly/ho-so-can-bo-diem/{nguoi_dung_id}` (hàm của phần gửi hàng, dự kiến bỏ khi UC-36 thay thế).

`phu_xe`, `dieu_do_vien`, `ke_toan`, `quan_ly_nhan_su`, và `quan_ly` **không có bảng con** — phụ xe gắn với xe qua `xe_nhan_su` (mục 1.5), không gắn 1 văn phòng; điều độ viên phụ trách theo tuyến, không gắn văn phòng; `ke_toan`/`quan_ly_nhan_su`/`quan_ly` phạm vi toàn hệ thống, không cần cột phạm vi nào thêm.

### 1.4. `nhan_su_van_hanh` (hồ sơ tài xế + phụ xe — **không phải** bảng tài khoản)

Tách riêng khỏi `nguoi_dung` vì tài xế không có tài khoản (mục 3.2/8.3) nhưng vẫn cần lưu hồ sơ (họ tên, SĐT) để biên chế xe và liên hệ.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `ho_ten` | TEXT NOT NULL | |
| `so_dien_thoai` | TEXT NOT NULL | |
| `chuc_danh` | TEXT NOT NULL, CHECK IN (`tai_xe`, `phu_xe`) | |
| `nguoi_dung_id` | UUID NULLABLE, FK → `nguoi_dung(id)` | **Chỉ có giá trị khi `chuc_danh = 'phu_xe'`** — tài xế luôn `NULL` (không có tài khoản) |
| `so_cccd` | TEXT NULLABLE | Dữ liệu nhạy cảm — chỉ `quan_ly_nhan_su`/`quan_ly` đọc được, không trả ra API của vai trò khác. `UNIQUE` khi khác `NULL` (partial unique index) |
| `ngay_sinh` | DATE NULLABLE | |
| `anh_ho_so` | TEXT NULLABLE | `public_id` ảnh trên Cloudinary (không lưu URL — URL xem ảnh có chữ ký sinh lúc hiển thị, `ARCHITECTURE.md` mục 1) |
| `ngay_vao_lam` | DATE NOT NULL DEFAULT current_date | |
| `trang_thai` | TEXT NOT NULL DEFAULT `'dang_lam'`, CHECK IN (`dang_lam`, `da_nghi_viec`) | Trạng thái làm việc **của cả hồ sơ** — khác `xe_nhan_su.trang_thai` (mục 1.5). `da_nghi_viec` không được đưa vào biên chế mới (UC-35) và bị job UC-49 bỏ qua |
| `ngay_nghi_viec` | DATE NULLABLE | Chỉ có giá trị khi `trang_thai = 'da_nghi_viec'` (UC-51) |
| `ly_do_nghi_viec` | TEXT NULLABLE | |
| `ma` | TEXT NULLABLE, `UNIQUE` khi khác `NULL` | **Mã tài xế** `TX0001`... cấp lúc tạo hồ sơ (UC-49). **Phụ xe để `NULL`** vì dùng mã của tài khoản (`nguoi_dung.ma`); API hồ sơ lấy `COALESCE(nhan_su_van_hanh.ma, nguoi_dung.ma)`. `CHECK`: chỉ `chuc_danh = 'tai_xe'` mới có mã (mục 10.2) |

Ràng buộc DB: `UNIQUE (nguoi_dung_id)`; `CHECK (chuc_danh = 'phu_xe' OR nguoi_dung_id IS NULL)`; `CHECK ((trang_thai = 'da_nghi_viec') = (ngay_nghi_viec IS NOT NULL))`. Tài khoản gắn cho hồ sơ phụ xe phải có `nguoi_dung.vai_tro = 'phu_xe'` — kiểm tra ở Service.

### 1.5. `xe_nhan_su` (biên chế — gắn `nhan_su_van_hanh` với `xe`)

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `xe_id` | UUID NOT NULL, FK → `xe(id)` | |
| `nhan_su_van_hanh_id` | UUID NOT NULL, FK → `nhan_su_van_hanh(id)` | |
| `loai` | TEXT NOT NULL, CHECK IN (`co_dinh`, `tam_thoi`) | `co_dinh` do `quan_ly` quản lý; `tam_thoi` do `dieu_do_vien` thêm khi có người nghỉ (mục 3.2) |
| `trang_thai` | TEXT NOT NULL DEFAULT `'dang_hoat_dong'`, CHECK IN (`dang_hoat_dong`, `tam_nghi`) | `tam_nghi` khiến hệ thống **ngừng suy ra chuyến** cho phụ xe này (mục 3.2) — chỉ có ý nghĩa vận hành thật với `phu_xe`, với `tai_xe` chỉ mang tính ghi nhận hồ sơ |
| `ngay_bat_dau` | TIMESTAMPTZ NOT NULL DEFAULT now() | |
| `ngay_ket_thuc` | TIMESTAMPTZ NULLABLE | Set khi gỡ dòng `tam_thoi`/chuyển `tam_nghi` về `dang_hoat_dong` |

**"Chuyến của phụ xe X" không lưu thành bảng riêng** — suy ra bằng truy vấn: `chuyen_xe` có `xe_id` khớp 1 dòng `xe_nhan_su(nhan_su_van_hanh_id = X, trang_thai = 'dang_hoat_dong')` tại **thời điểm truy vấn** (mục 3.2). Ràng buộc "mỗi xe đúng 2 tài xế + ≥1 phụ xe `co_dinh`" và "1 nhân sự chỉ thuộc 1 xe tại 1 thời điểm" kiểm tra ở tầng Service, không phải constraint DB (vì phụ thuộc điều kiện lọc theo `loai`/`trang_thai`, CHECK constraint đơn giản không diễn tả được).

### 1.6. `giay_to_nhan_su` (giấy tờ của tài xế/phụ xe — phục vụ UC-49)

Mỗi nhân sự có tối đa **1 dòng cho mỗi loại giấy tờ** — gia hạn thì cập nhật dòng đó, không giữ lịch sử các lần gia hạn cũ.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `nhan_su_van_hanh_id` | UUID NOT NULL, FK → `nhan_su_van_hanh(id)` | |
| `loai` | TEXT NOT NULL, CHECK IN (`bang_lai`, `giay_kham_suc_khoe`) | `UNIQUE (nhan_su_van_hanh_id, loai)`. "Tài xế bắt buộc có `bang_lai`" kiểm tra ở Service, không phải constraint DB |
| `so_giay_to` | TEXT NULLABLE | |
| `hang` | TEXT NULLABLE | Chỉ dùng cho `bang_lai` (VD D, E) — hệ thống chỉ lưu, không kiểm tra hạng có phù hợp `loai_xe` hay không |
| `ngay_cap` | DATE NULLABLE | |
| `ngay_het_han` | DATE NOT NULL | Mốc để job cảnh báo (UC-49) quét |
| `anh_giay_to` | TEXT NULLABLE | `public_id` Cloudinary của ảnh scan bằng lái/giấy khám sức khỏe — cùng cách lưu với `anh_ho_so` (mục 0.2) |
| `da_canh_bao_sap_het_han` | BOOLEAN NOT NULL DEFAULT false | Bật khi job gửi nhắc "còn ≤ N ngày" — tránh nhắc trùng mỗi lần quét |
| `da_canh_bao_het_han` | BOOLEAN NOT NULL DEFAULT false | Bật khi job gửi nhắc "đã hết hạn" |

Gia hạn (đổi `ngay_het_han`) phải đặt lại **cả 2 cờ về `false`** trong cùng câu `UPDATE` để chu kỳ nhắc bắt đầu lại.

**Index nên đánh thêm**: `giay_to_nhan_su(ngay_het_han)` — job quét theo mốc ngày.

---

## 2. Địa điểm & tuyến

### 2.1. `khu_vuc`

Tầng thô, dùng để tìm kiếm (`NGHIEP_VU.md` mục 3.1).

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `ma` | TEXT NOT NULL UNIQUE | Mã tự sinh dạng `KV001` (sequence `seq_ma_khu_vuc`, mục 10) |
| `so_diem_da_cap` | INTEGER NOT NULL DEFAULT 0 | Bộ đếm số thứ tự điểm đã cấp trong khu vực này, dùng sinh `diem_don_tra.ma` (`KV001-DT001`…). Chỉ tăng, không giảm khi xóa điểm — số đã cấp không dùng lại (mục 10) |
| `ten` | TEXT NOT NULL | VD `"Lào Cai (TP Lào Cai, Bến Đền, Xuân Giao, Phố Lu)"` |
| `tinh_thanh` | TEXT NOT NULL | Chỉ để hiển thị/lọc thô — cùng 1 tỉnh có thể có nhiều `khu_vuc` tách biệt (VD Sapa, Bắc Hà cùng tỉnh Lào Cai nhưng khác `khu_vuc`) |

### 2.2. `diem_don_tra`

Tầng chi tiết, nằm trong 1 `khu_vuc` — mọi điểm ở đây đều là địa chỉ **xe thật sự đi qua** (mục 3.1, không còn điểm hẹn trung chuyển).

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `ma` | TEXT NOT NULL UNIQUE | Mã tự sinh dạng `<mã khu vực>-DT<số>` (VD `KV001-DT001`), số **đếm riêng trong từng khu vực** qua `khu_vuc.so_diem_da_cap` (mục 10) |
| `khu_vuc_id` | UUID NOT NULL, FK → `khu_vuc(id)` | **Không đổi được sau khi tạo** (mã điểm gắn với khu vực) — chặn ở Service (`UC-30`) và bằng trigger BEFORE UPDATE ở DB |
| `ten` | TEXT NOT NULL | |
| `dia_chi` | TEXT NOT NULL | |
| `loai` | TEXT NOT NULL, CHECK IN (`van_phong`, `diem_dung`) | `van_phong`: có quầy vé/nhân viên, hợp lệ làm điểm đón lẫn điểm trả, trung bình 1 điểm/`khu_vuc`. `diem_dung`: điểm dừng dọc đường không có nhân viên, **chỉ hợp lệ làm điểm trả** (kiểm tra ở Service, mục 3.1) |

Không có bảng `ben_xe` riêng — `loai = 'van_phong'` chính là "văn phòng/bến xe" (mục 3.1, tránh trùng lặp dữ liệu).

> **Cột bổ sung** `sdt_lien_he` (TEXT NULLABLE, migration `20261004_0900`): SĐT liên hệ văn phòng, in lên biên nhận gửi hàng cho người gửi (`NGHIEP_VU.md` mục 10.3.1 điểm 1 — "thông tin liên hệ điểm nhận"). Quản lý nhập qua màn quản lý điểm đón/trả (UC-30): **bắt buộc với `loai = 'van_phong'`** (8–11 chữ số, lưu dạng chỉ chữ số), luôn `NULL` với `diem_dung` (09/12/2026, kiểm ở schema `DiemDonTraRequest`).

### 2.3. `tuyen`

**Không còn bảng `nhom_tuyen`/`nhom_tuyen_khu_vuc`** (khác thiết kế trước) — mỗi `tuyen` giờ tự thân đại diện **cả 1 hành trình vật lý, chạy được cả 2 chiều** (`NGHIEP_VU.md` mục 3.1), không cần gộp nhóm để biểu diễn 2 chiều nữa. Hệ quả: cũng không còn cơ chế kiểm tra chéo "điểm dừng phải thuộc khu vực đã khai báo cho nhóm" — mỗi `tuyen` độc lập hoàn toàn, không có gì để đối chiếu cùng nữa. 2 biến thể nhanh/chậm trên cùng 1 hành trình vật lý giờ là **2 `tuyen` tách biệt hoàn toàn**, không liên kết gì với nhau.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `ma` | TEXT NOT NULL UNIQUE | Mã tự sinh dạng `T001` (sequence `seq_ma_tuyen`, mục 10) |
| `ten` | TEXT NOT NULL | VD `"Hà Nội – Sapa"` — đặt tên theo hành trình vật lý, không còn theo 1 chiều cụ thể |
| `ngay_tao` | TIMESTAMPTZ NOT NULL DEFAULT now() | |

### 2.4. `tuyen_diem_don_tra`

Chuỗi điểm có thứ tự của 1 tuyến — chứa **mọi** điểm xe thực sự đi qua (`van_phong` lẫn `diem_dung`, mục 3.1), theo đúng **1 chiều quy ước duy nhất gọi là "chiều xuôi"**. Chiều ngược **không lưu danh sách riêng** — suy ra bằng cách đọc chính bảng này theo `thu_tu` giảm dần (mục 3.1 `NGHIEP_VU.md`) — nhờ vậy 2 chiều của cùng 1 tuyến **chắc chắn đi qua đúng cùng 1 tập điểm dừng**, không thể lệch nhau.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `tuyen_id` | UUID NOT NULL, FK → `tuyen(id)` | |
| `diem_don_tra_id` | UUID NOT NULL, FK → `diem_don_tra(id)` | |
| `thu_tu` | INTEGER NOT NULL | Thứ tự theo **chiều xuôi**. Dùng cho cơ chế chống trùng ghế theo khoảng `[thu_tu, thu_tu)` (mục 6) — chuyến `chieu = nguoc` đảo dấu trước khi so sánh (mục 6 file này) |
| `thoi_gian_du_kien_phut` | INTEGER NOT NULL | Số phút lệch so với `chuyen_xe.gio_khoi_hanh`, **tính theo chiều xuôi** kể từ điểm đầu tiên. Chuyến `chieu = nguoc` suy ra thời gian giữa 2 điểm liền kề bằng đúng độ lớn này (giả định thời gian di chuyển giữa 2 điểm là như nhau ở cả 2 chiều — đơn giản hóa có chủ đích, `NGHIEP_VU.md` mục 3.1) |

UNIQUE: (`tuyen_id`, `thu_tu`) và (`tuyen_id`, `diem_don_tra_id`) — 1 điểm không xuất hiện 2 lần trong cùng 1 tuyến. Điểm có `thu_tu` nhỏ nhất và lớn nhất của mỗi tuyến bắt buộc `loai = 'van_phong'` (kiểm tra ở Service). Không còn ràng buộc nào đối chiếu với bảng khác (khác thiết kế trước dùng `nhom_tuyen_khu_vuc`) — quản lý tự nhập đúng thứ tự thực tế xe đi qua.

### 2.5. `bo_gia_ve` và `gia_ve`

Giá vé theo **bộ** (`NGHIEP_VU.md` mục 3.1, UC-33): mỗi tuyến có nhiều bộ giá nối liền nhau (mỗi bộ có ngày bắt đầu và ngày kết thúc), mỗi bộ gồm giá gốc của **mọi** cặp khu vực trên tuyến. **Giá gốc** chỉ phụ thuộc `(tuyến, cặp khu vực điểm đi/điểm đến)`, không phụ thuộc điểm đón/trả cụ thể và **không phụ thuộc loại xe** — nhập tay, không tính tự động theo km. Không có giá theo mùa/dịp lễ.

**`bo_gia_ve`**

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `tuyen_id` | UUID NOT NULL, FK → `tuyen(id)` | |
| `ap_dung_tu` | DATE NOT NULL | Ngày bắt đầu áp dụng |
| `ap_dung_den` | DATE NOT NULL, CHECK ≥ `ap_dung_tu` | Ngày kết thúc (bắt buộc). Các bộ của 1 tuyến **nối liền**: bộ sau có `ap_dung_tu` = `ap_dung_den` của bộ trước + 1 ngày (Service đảm bảo, không ép ở DB) — nên không chồng, không hở |
| `ngay_tao` | TIMESTAMPTZ NOT NULL DEFAULT now() | |

UNIQUE (`tuyen_id`, `ap_dung_tu`). Chuyến khởi hành ngày D (giờ Việt Nam) dùng bộ có `ap_dung_tu` ≤ D ≤ `ap_dung_den`; D ngoài khoảng của mọi bộ thì chuyến không có giá (khách không thấy) — nên **sinh chuyến chỉ được trong khoảng các bộ** (`NGHIEP_VU.md` UC-47). Chỉ **bộ cuối cùng** của tuyến được đổi `ap_dung_den` hoặc xóa; chỉ **bộ đầu tiên** được đổi `ap_dung_tu`.

**`gia_ve`** (giá của 1 chặng trong 1 bộ)

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `bo_gia_id` | UUID NOT NULL, FK → `bo_gia_ve(id)` ON DELETE CASCADE | Xóa bộ thì xóa luôn giá các chặng |
| `diem_di_id` | UUID NOT NULL, FK → `khu_vuc(id)` | Điểm đi đứng trước điểm đến theo chiều đi của tuyến |
| `diem_den_id` | UUID NOT NULL, FK → `khu_vuc(id)` | |
| `gia_goc` | NUMERIC(12,0) NOT NULL | Giá ứng với hệ số giá = 1 — giá thực tế bán ra = `gia_goc × chuyen_xe.he_so_gia` làm tròn tới bội số của 10.000đ (hệ số nhập ở lịch chạy, chốt vào chuyến lúc sinh chuyến; mục 7) |

UNIQUE (`bo_gia_id`, `diem_di_id`, `diem_den_id`). **Bộ phải đủ mọi chặng** của tuyến (Service kiểm tra lúc tạo/sửa; không ép ở DB vì tuyến có thể đổi khu vực sau đó).

**Khóa bộ đã dùng để sinh chuyến**: bộ bị khóa (không sửa giá/`ap_dung_tu`, không xóa) khi tuyến có `chuyen_xe` với ngày khởi hành (giờ Việt Nam) nằm trong [`ap_dung_tu`, `ap_dung_den`] của bộ đó, bất kể chuyến đã có vé hay chưa; riêng bộ cuối vẫn kéo dài/rút ngắn `ap_dung_den` được (không rút ngắn trước ngày chuyến xa nhất đã sinh). Tính theo tuyến chứ không theo từng cặp khu vực vì mọi chuyến của tuyến dùng chung các cặp giá của tuyến.

**Không có cột liên kết `ve` → `gia_ve`**: vé tự lưu giá của mình (`ve.gia`, chốt lúc khách giữ ghế) nên đổi/xóa giá không làm đổi tiền vé đã đặt, thanh toán hay hoàn tiền.

### 2.6. `dieu_do_vien_tuyen` (điều độ viên phụ trách tuyến)

Quan hệ nhiều–nhiều giữa tài khoản `dieu_do_vien` và `tuyen` (`DIEU_DO_VIEN_THEO_TUYEN_DE_XUAT.md`). `quan_ly` phân công ở trang Tuyến; điều độ viên **không** có dòng nào ở `ho_so_can_bo_diem`.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `nguoi_dung_id` | UUID, FK → `nguoi_dung(id)` ON DELETE CASCADE | Phải là `vai_tro = 'dieu_do_vien'` đang hoạt động — Service kiểm tra lúc phân công, không phải constraint DB |
| `tuyen_id` | UUID, FK → `tuyen(id)` ON DELETE CASCADE | Xóa tuyến thì phân công đi theo |
| `ngay_tao` | TIMESTAMPTZ NOT NULL DEFAULT now() | |

PRIMARY KEY (`nguoi_dung_id`, `tuyen_id`); index `(tuyen_id)`. Lưu là **thay cả danh sách** của một tuyến trong 1 giao dịch. Tài khoản bị khóa vẫn còn dòng nhưng bị bỏ qua khi tính người phụ trách (danh sách phân công, người nhận cảnh báo sự cố). Migration: `20261024_0900_dieu_do_vien_tuyen.sql`.

---

## 3. Xe & chuyến xe

### 3.1. `loai_xe`

Danh mục loại xe — **`quan_ly` tự thêm/sửa tùy ý** (VD "Ghế ngồi", "Giường đơn", "Giường cabin đôi", "Limousine phòng đơn"...), không giới hạn số lượng, không hard-code như bản trước (`xe.loai` cũ). **2 xe cùng `loai_xe` phải giống hệt nhau về mọi mặt** — sơ đồ ghế — chỉ khác biển số (mục 3.3 `NGHIEP_VU.md`, phục vụ đổi xe khi hỏng mà không ảnh hưởng gì tới vé đã đặt). Vì vậy sơ đồ ghế đặt ở **`loai_xe`**, không phải ở `xe`. **Không có cột sức chứa khoang hàng** — đã bỏ hẳn cơ chế tính sức chứa tự động (`NGHIEP_VU.md` mục 10.2): việc xe còn chỗ chứa hàng hay không do phụ xe tự đánh giá trực tiếp lúc chất hàng, không thể tính đúng chỉ bằng 1 con số kg (khác ghế, vốn là vị trí rời rạc đếm được).

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `ma` | TEXT NOT NULL UNIQUE | Mã tự sinh dạng `LX001` (sequence `seq_ma_loai_xe`, mục 10) |
| `ten` | TEXT NOT NULL UNIQUE | |
| `he_so_ghe` | JSONB NOT NULL DEFAULT `{}` | Hệ số giá từng ghế `{"A1-1": 1.1}`; ghế vắng mặt = 1. **Luôn sửa được** (kể cả khi `so_do_ghe` đã khóa); mỗi khóa phải là `ma_ghe` có trong sơ đồ (Service kiểm tra), giá trị > 0, tối đa 99,99, 2 chữ số thập phân. Chỉ ảnh hưởng chuyến sinh SAU — chuyến đã sinh giữ bản chốt `chuyen_xe.he_so_ghe` |
| `phien_ban` | INTEGER NOT NULL DEFAULT 1 | Khóa lạc quan: tăng 1 mỗi lần sửa; form gửi kèm phiên bản đang xem, lệch → báo xung đột (HTTP 409). Sửa loại xe còn khóa dòng (`FOR UPDATE`), tạo/sửa `xe` và sinh chuyến lấy `FOR SHARE` trên cùng dòng này |
| `so_do_ghe` | JSONB NOT NULL | Sơ đồ ghế thật (số ghế + cách bố trí) — dùng JSON thay vì bảng `ghe_xe` riêng, đơn giản hơn cho quy mô BTL. Mọi xe cùng `loai_xe` dùng chung đúng 1 sơ đồ này |

### 3.2. `xe`

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `bien_so` | TEXT NOT NULL UNIQUE | |
| `loai_xe_id` | UUID NOT NULL, FK → `loai_xe(id)` | Quyết định sơ đồ ghế (mục 3.1 file này) — **đây là thuộc tính duy nhất phân biệt "loại" của 1 xe** |
| `trang_thai` | TEXT NOT NULL DEFAULT `'hoat_dong'`, CHECK IN (`hoat_dong`, `bao_tri`, `ngung_su_dung`) | Xe `bao_tri`/`ngung_su_dung` không được gán chuyến mới (Service kiểm tra) |
| `diem_goc_id` | UUID NOT NULL, FK → `diem_don_tra(id)` | Phải `loai = 'van_phong'` — vị trí khởi điểm khi chưa chạy chuyến nào (mục 3.3 `NGHIEP_VU.md`) |
| `tuyen_id` | UUID NULLABLE, FK → `tuyen(id)` | `NULL` = xe dự phòng, dùng linh hoạt cho mọi tuyến. Có giá trị = xe cố định đúng tuyến này (**cả 2 chiều**, mục 3.1/3.2 `NGHIEP_VU.md`) |
| `co_mat_o_goc_tu` | TIMESTAMPTZ NULLABLE (migration `20261213_1100`) | Từ lúc này xe có mặt ở văn phòng gốc — ghi khi quản lý chuyển xe từ Bảo trì / Ngừng sang Hoạt động (sửa xong = coi như đã về văn phòng gốc), hoặc khi xe chạy thay được trả về mà không còn chuyến nào được gán (= giờ ước lượng chạy rỗng về tới văn phòng gốc). Chỉ có hiệu lực khi **mới hơn** chuyến gần nhất của xe; chuyến khởi hành trước mốc ⇒ xe đang chạy về, chưa có mặt. Xóa về `NULL` khi xe gốc bị thay (hỏng trước giờ chạy / giữa đường) |

**Vị trí hiện tại của xe không lưu thành cột** — suy ra động từ `diem_goc_id` + chuyến gần nhất đã hoàn thành của xe đó (mục 3.3 `NGHIEP_VU.md`, xem mục 7 file này).

### 3.3. `chuyen_xe`

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `ma` | TEXT NOT NULL UNIQUE | Mã tự sinh dạng `<mã tuyến>-<mã loại xe>-<yymmdd>-<hhmm>-<DI\|VE>` (VD `T001-LX001-260930-0630-DI`), giờ tính theo `Asia/Ho_Chi_Minh`. Tính lúc `INSERT` và **tính lại khi `quan_ly` sửa giờ (UC-48)**; mọi đường khác đổi `gio_khoi_hanh` (điều độ viên dời giờ lúc `dang_hoan`, UC-20/44) **giữ nguyên mã** — cơ chế cờ giao dịch ở mục 10 |
| `tuyen_id` | UUID NOT NULL, FK → `tuyen(id)` | |
| `chieu` | TEXT NOT NULL, CHECK IN (`xuoi`, `nguoc`) | Chiều chạy của đúng lần chạy này — copy từ `lich_chay_dinh_ky.chieu` lúc sinh chuyến (mục 3.5 file này). Quyết định thứ tự điểm dừng hiệu lực (`NGHIEP_VU.md` mục 3.1/3.4/6) |
| `xe_id` | UUID NULLABLE, FK → `xe(id)` | **Xe gốc** — quyết định biên chế tài xế/phụ xe (mục 3.2) và vị trí suy luận cho các chuyến sau (mục 3.3). **Không đổi** khi xe hỏng — xem `xe_thuc_te_id`. **`NULL`** = chuyến đã sinh sẵn từ lịch chạy định kỳ nhưng **chưa được gán xe cụ thể** (mục 3.5 `NGHIEP_VU.md`, UC-44) — vẫn bán vé bình thường dựa vào `loai_xe_id` bên dưới, biên chế tài xế/phụ xe và vị trí suy luận chỉ có ý nghĩa từ lúc gán xe. Nếu còn `NULL` khi tới đúng `gio_khoi_hanh` → job tự động bật `dang_hoan` (UC-44, mục 3.3) — không tự hủy |
| `loai_xe_id` | UUID NOT NULL, FK → `loai_xe(id)` | Loại xe **cam kết** phục vụ chuyến này (copy từ `lich_chay_dinh_ky.loai_xe_id` lúc sinh chuyến) — dùng để hiển thị sơ đồ ghế + tính giá **ngay cả khi chưa gán `xe_id`** (mục 3.5 `NGHIEP_VU.md`). Khi gán `xe_id`, Service bắt buộc `xe.loai_xe_id = chuyen_xe.loai_xe_id` |
| `lich_chay_dinh_ky_id` | UUID NULLABLE, FK → `lich_chay_dinh_ky(id)` | Lịch chạy định kỳ đã sinh ra chuyến này (mục 3.5) — `NULL` nếu chuyến được tạo cách khác (không bắt buộc phải qua lịch định kỳ, dự phòng cho các trường hợp đặc biệt) |
| `chu_trinh_id` | UUID NULLABLE | **Chu trình** = chuyến đi + chuyến về của cùng 1 chu kỳ (cùng cặp lịch, ngày đi D; chuyến về chạy ngày D + `ngay_lech`): hai chuyến mang CHUNG giá trị này để điều độ viên gán xe cho cả chu trình (`DIEU_DO_VIEN_THEO_TUYEN_DE_XUAT.md`). Sinh cùng lúc ở UC-47 (sinh bù một chuyến thì nhận lại id của chuyến còn lại); `NULL` = chuyến không sinh từ lịch định kỳ. Index `(chu_trinh_id)` có điều kiện `IS NOT NULL`. Migration: `20261024_0910_chu_trinh_chuyen_xe.sql` |
| `xe_thuc_te_id` | UUID NULLABLE, FK → `xe(id)` | Phương tiện vật lý thực sự chạy chuyến này, nếu khác `xe_id` (mục 3.3 — đổi xe khi hỏng đột xuất). `NULL` = đúng xe gốc đang chạy. Ưu tiên cùng `loai_xe` với `xe_id` (khác loại chỉ cảnh báo, điều độ viên tự quyết — chốt 30/11/2026; Service trả cảnh báo, không chặn). Sự cố giữa đường: xe thay giữa đường cũng ghi vào đây (UC-19) |
| `gio_khoi_hanh` | TIMESTAMPTZ NOT NULL | |
| `he_so_ghe` | JSONB NOT NULL DEFAULT `{}` | Hệ số từng ghế **chốt lúc sinh chuyến** (copy từ `loai_xe.he_so_ghe`, đọc 1 lần cho cả lô sinh chuyến với `FOR SHARE`) — giá ghế = `gia_goc × he_so_gia × he_so_ghe[ma_ghe]` làm tròn 1 lần ở cuối |
| `he_so_gia` | NUMERIC(4,2) NOT NULL DEFAULT 1.0, CHECK > 0 | Hệ số giá **chốt lúc sinh chuyến** (copy từ `lich_chay_dinh_ky.he_so_gia`) — giá vé = `gia_ve.gia_goc × he_so_gia`; sửa lịch sau đó không đổi giá chuyến đã sinh |
| `trang_thai` | TEXT NOT NULL DEFAULT `'chua_khoi_hanh'`, CHECK IN (`chua_khoi_hanh`, `dang_chay`, `gap_su_co`, `hoan_thanh`, `da_huy`) | Không có trạng thái "hủy vì ít khách" **và không có trạng thái riêng cho "hoãn"** — chuyến luôn chạy (mục 1, mục 4); khi hoãn trước giờ chạy do hết xe thay thế (mục 3.3), chuyến vẫn ở `chua_khoi_hanh`, chỉ đổi `gio_khoi_hanh` + bật cờ `dang_hoan` dưới đây. `da_huy` **không dùng** cho hết xe thay thế trước giờ chạy, và **không dùng** cho `gap_su_co` do `loai_su_co = 'loi_nha_xe'` (luôn tìm được xe thay thế) — chỉ dùng cho (1) `gap_su_co` do `loai_su_co = 'loi_khach_quan'` khi điều độ viên xác nhận thực sự không thể tiếp tục, và (2) **từ 12/12/2026**: chuyến `chua_khoi_hanh` bị điều độ viên hủy trước giờ chạy do bất khả kháng (cột `huy_truoc_gio_chay_luc` bên dưới) |
| `dang_hoan` | BOOLEAN NOT NULL DEFAULT false | `true` khi chuyến đang chờ tìm xe trước giờ khởi hành — 2 nguồn gốc dùng chung cờ này (mục 3.3): (a) xe đã gán (`xe_id` có giá trị) hỏng đột xuất, chưa tìm được xe thay thế kịp (lệch >30 phút, điều độ viên bật thủ công qua UC-20); (b) chưa từng gán được xe (`xe_id` vẫn `NULL`), tới đúng `gio_khoi_hanh` mà vẫn chưa có (job tự động bật qua UC-44 ⏱). Cả 2 đều mở quyền hủy nhận hoàn 100% cho vé `da_thanh_toan` (UC-41, ngoại lệ duy nhất). Tắt lại khi điều độ viên tìm được xe (gán `xe_id` nếu trường hợp (b), hoặc `xe_thuc_te_id` nếu trường hợp (a)) hoặc bấm "Bỏ hoãn". **Không dời `gio_khoi_hanh`** khi hoãn; lý do hoãn ở `ly_do_hoan` |
| `gio_xac_nhan_xuat_phat` | TIMESTAMPTZ NULLABLE | Giờ xe thực sự xuất phát: phụ xe bấm "Xuất phát" ở điểm đầu từ đúng `gio_khoi_hanh` (mục 8.2 điểm 2) |
| `dang_di_chuyen` | BOOLEAN NOT NULL DEFAULT false | Chuyến `dang_chay` có 2 pha: **đang dừng** tại điểm (`false` — cho khách lên/xuống, chất/dỡ hàng) và **đang di chuyển** tới điểm kế tiếp (`true` — không lên/xuống/chất/dỡ được). Bật khi phụ xe bấm "Bắt đầu di chuyển" (kể cả lúc xuất phát), tắt khi xác nhận đến điểm kế tiếp hoặc chuyến `hoan_thanh`. Migration `20261011_0900` |
| `gio_roi_diem` | TIMESTAMPTZ NULLABLE | Giờ xe rời điểm dừng gần nhất (chỉ có giá trị khi `dang_di_chuyen = true`) |
| `gio_hoan_thanh` | TIMESTAMPTZ NULLABLE | |
| `loai_su_co` | TEXT NULLABLE, CHECK IN (`loi_nha_xe`, `loi_khach_quan`) | Set khi chuyển `gap_su_co` (UC-17) — quyết định toàn bộ cách xử lý và quyền hoàn tiền của khách trong lúc chờ (mục 3.3/4/7). `loi_nha_xe` luôn tìm được xe thay thế cuối cùng (không có nhánh hủy); chỉ `loi_khach_quan` mới có thể dẫn tới `da_huy` |
| `ly_do_su_co` | TEXT NULLABLE | Mô tả chi tiết sự cố (VD "nổ lốp", "sạt lở km 45") khi chuyển `gap_su_co`/`da_huy`, hoặc lý do đang `dang_hoan` |
| `ly_do_hoan` | TEXT NULLABLE | Lý do đang hoãn (điều độ viên nhập khi Báo hoãn; gỡ xe chuyến quá giờ = "Nhà xe đang bố trí lại xe"; job hoãn chuyến chưa có xe = "Chưa có xe") — hiện cho phụ xe. Hết hoãn (bỏ hoãn, gán / đổi / cho xe chạy thay / trả xe gốc) thì về `NULL`. Migration `20261129_1000` |
| `bao_xe_hong_luc` | TIMESTAMPTZ NULLABLE | Phụ xe **báo xe hỏng trước giờ chạy** (chuyến `chua_khoi_hanh`) — khác `gap_su_co` (đã chạy). Có giá trị = báo đang mở: chưa cho xuất phát, thẻ chuyến ở cột *Cần xử lý ngay*. Về `NULL` khi phụ xe bấm "Xe đã sửa xong", điều độ viên xác nhận xe chạy được, hoặc gán / đổi / cho xe chạy thay / trả xe gốc / gỡ xe. Migration `20261129_1000` |
| `gio_bat_dau_su_co` | TIMESTAMPTZ NULLABLE | Giờ xe dừng khi phụ xe báo "xe không đi tiếp được" (UC-17; mặc định lúc báo, phụ xe chỉnh lùi được, không sớm hơn `gio_xac_nhan_xuat_phat`). Mốc tính **2 tiếng**: lỗi nhà xe, xe dừng đủ 2 tiếng thì khách được hủy vé nhận hoàn 100% (phụ xe tại chỗ hoặc quầy, UC-41 — chốt 07/12/2026, thay mốc 3 tiếng cũ). Giữ lại sau khi chuyến chạy tiếp (lịch sử). Migration `20261130_1000` |
| `gio_dieu_xe_thay` | TIMESTAMPTZ NULLABLE | Lúc điều độ viên điều xe thay tới chuyến đang gặp sự cố (xe thay "đang tới"). Có giá trị thì **không điều thêm xe khác** cho sự cố này; về `NULL` khi chuyến chạy tiếp hoặc có sự cố mới. Migration `20261130_1100` |
| `quay_ve_tu_luc` | TIMESTAMPTZ NULLABLE | Sự cố khách quan không thể đi tiếp: lúc điều độ viên **hủy chuyến, cho xe quay về** (chuyến `da_huy` ngay; NULL = không quay về). Migration `20261207_1000` |
| `huy_truoc_gio_chay_luc`, `ly_do_huy_truoc_gio_chay` | TIMESTAMPTZ / TEXT NULLABLE | Chuyến **chưa khởi hành** bị điều độ viên hủy do bất khả kháng (VD thiên tai chặn đường). Hai cột cùng có hoặc cùng NULL; có thì `trang_thai = 'da_huy'` (CHECK). Không có quay về. Vé đã trả tiền → `lich_su_hoan_tien` `bat_kha_khang_khong_hoan_thanh`; đơn đã chất → `cho_van_chuyen`. Migration `20261212_1000` |
| `quay_ve_xong_luc` | TIMESTAMPTZ NULLABLE | Lúc phụ xe xác nhận đã quay về xong (trả hết khách về điểm đã lên, trả hết hàng về văn phòng gửi). `trang_thai = 'da_huy'` + `quay_ve_tu_luc` có giá trị + cột này NULL = **xe đang quay về**: vẫn chiếm xe (chuyến khác của xe chưa xuất phát được, không điều làm xe thay), hiện ở cột "Đang chạy" của điều độ viên và "Chuyến của tôi" của phụ xe. Migration `20261207_1000` |
| `bao_xe_hong_mo_ta` | TEXT NULLABLE | Mô tả của báo xe hỏng (≤300 ký tự). CHECK `chuyen_xe_bao_xe_hong_du`: có cùng lúc với `bao_xe_hong_luc` |
| `co_canh_bao_xung_dot_vi_tri` | BOOLEAN NOT NULL DEFAULT false | Set `true` cho mọi chuyến `chua_khoi_hanh` cùng `xe_id` ngay khi 1 chuyến trước đó của xe này chuyển `gap_su_co` giữa đường (mục 3.3) — bất kể sau đó tự khắc phục, delay dài, hay `da_huy`. Điều độ viên xem lại thủ công sau khi sự cố resolve: nếu xe vẫn tới kịp thì chỉ chỉnh giờ rồi gỡ cờ; nếu không tới kịp thì xử lý qua UC-20 (tìm xe thay thế/hoãn) trước khi gỡ cờ. **Không dùng cho trường hợp đổi xe thực tế trước giờ chạy** (đã có `xe_thuc_te_id` xử lý riêng, không làm lệch vị trí suy luận của `xe_id`) |
| `ngay_tao` | TIMESTAMPTZ NOT NULL DEFAULT now() | |

**Sửa/xóa chuyến bởi `quan_ly`** (UC-48) chỉ khi chuyến còn "sạch": `xe_id IS NULL`, `trang_thai = 'chua_khoi_hanh'`, không có `ve` nào `giu_cho`/`da_thanh_toan` — kiểm tra ở Service. Sửa giờ chỉ đổi phần giờ, **giữ nguyên ngày** (tính theo giờ VN), giờ mới phải ở tương lai và không trùng (`loai_xe_id`, ngày, giờ) với chuyến khác.

Ràng buộc "không trùng lịch", "đúng vị trí xe", "đúng tuyến cố định của xe" (mục 3.2/3.3) đều kiểm tra ở Service lúc `INSERT`/`UPDATE xe_id`, không phải constraint DB. Khác `loai_xe` khi gán `xe_id` / `xe_thuc_te_id` **không bị chặn** (khác loại chỉ cảnh báo, điều độ viên tự quyết — chốt 30/11/2026) — Service trả kèm cảnh báo `khac_loai`, giao diện hỏi lại trước khi chọn. **Xe thuê ngoài** (mục 3.3, khi hết xe dự phòng nội bộ) không cần cột/bảng riêng — chỉ là 1 bản ghi `xe` bình thường được điều độ viên thêm tạm vào hệ thống, đủ điều kiện `loai_xe`/vị trí như xe nội bộ.

### 3.4. `lich_su_diem_dung_chuyen`

Ghi nhận giờ thực tế phụ xe xác nhận đến từng điểm trung gian (mục 8.2 điểm 5) — dùng cập nhật ETA cho khách chờ ở các điểm phía sau.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `chuyen_id` | UUID NOT NULL, FK → `chuyen_xe(id)` | |
| `diem_don_tra_id` | UUID NOT NULL, FK → `diem_don_tra(id)` | Phải thuộc đúng tuyến của chuyến (`tuyen_diem_don_tra`) |
| `gio_thuc_te` | TIMESTAMPTZ NOT NULL DEFAULT now() | |

UNIQUE: (`chuyen_id`, `diem_don_tra_id`).

### 3.4b. `su_kien_chuyen` (diễn biến xử lý của chuyến) *(bảng bổ sung — migration `20261129_1000`)*

Ai làm gì lúc nào với 1 chuyến khi có sự cố / hoãn / đổi xe — để phụ xe thấy điều độ viên đã quyết định gì, và điều độ viên xem lại (`NGHIEP_VU.md` mục 8.2 điểm 7c, 8.6 điểm 9). Chỉ ghi thêm, không sửa.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `chuyen_id` | UUID NOT NULL, FK → `chuyen_xe(id)` ON DELETE CASCADE | Thao tác cả chu trình (đổi / gỡ xe...) thì ghi 1 dòng cho mỗi chuyến chưa xuất phát bị ảnh hưởng |
| `loai` | TEXT NOT NULL, CHECK IN (`bao_xe_hong`, `xe_da_sua_xong`, `xac_nhan_xe_chay_duoc`, `bao_su_co`, `bao_hoan`, `bo_hoan`, `gan_xe`, `doi_xe`, `xe_chay_thay`, `tra_xe_goc`, `go_xe`, `cho_chay_tiep`, `doi_nguyen_nhan`, `cap_nhat_tinh_hinh`, `xe_thay_giua_duong`, `huy_phan_con_lai`, `hoan_tien_cho_lau`, `bao_tre`, `phu_xe_bao_tinh_hinh`, `khach_xuong_giua_duong`, `khach_huy_hoan_tien`, `huy_chuyen_quay_ve`, `tra_khach_quay_ve`, `tra_hang_quay_ve`, `quay_ve_xong`, `huy_truoc_gio_chay`) | 7 loại thêm ở migration `20261130_1000` (sự cố giữa đường, UC-19); `phu_xe_bao_tinh_hinh` (phụ xe gửi tin từ hiện trường) thêm ở `20261130_1100`; 6 loại cuối thêm ở `20261207_1000` (khách xuống giữa đường / hủy nhận hoàn tại chỗ, hủy chuyến quay về); `huy_truoc_gio_chay` (điều độ viên hủy chuyến chưa khởi hành do bất khả kháng) thêm ở `20261212_1000`. `huy_phan_con_lai`, `hoan_tien_cho_lau` chỉ còn cho dữ liệu cũ |
| `noi_dung` | TEXT NOT NULL | Câu hiển thị, VD "Cho xe 30B-2 chạy thay xe 29A-1. Lý do: thủng lốp" |
| `nguoi_id` | UUID NULLABLE, FK → `nguoi_dung(id)` | Người làm (phụ xe / điều độ viên); `NULL` = hệ thống |
| `thoi_gian` | TIMESTAMPTZ NOT NULL DEFAULT now() | Index `(chuyen_id, thoi_gian)` |

### 3.5. `lich_chay_dinh_ky`

Do `quan_ly` thiết lập (mục 3.5/8.7 `NGHIEP_VU.md`, UC-18) và chủ động sinh chuyến từ đó (UC-47) — nguồn duy nhất sinh ra `chuyen_xe` mới trong hệ thống. Tách "lên lịch chuyến chạy khi nào, loại xe gì" (kế hoạch dài hạn) khỏi "xe cụ thể (biển số) nào chạy" (vận hành ngắn hạn, `dieu_do_vien` xử lý riêng qua UC-44).

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `tuyen_id` | UUID NOT NULL, FK → `tuyen(id)` | |
| `chieu` | TEXT NOT NULL, CHECK IN (`xuoi`, `nguoc`) | Tuyến giờ chạy được cả 2 chiều (mục 2.3) nên phải chọn rõ dòng lịch này chạy chiều nào — copy sang `chuyen_xe.chieu` mỗi lần sinh chuyến |
| `gio_khoi_hanh` | TIME NOT NULL | Giờ khởi hành trong ngày (không phải ngày cụ thể) — dùng làm mẫu để `quan_ly` sinh `chuyen_xe.gio_khoi_hanh` (kèm ngày cụ thể) khi bấm "Sinh chuyến" (UC-47) |
| `loai_xe_id` | UUID NOT NULL, FK → `loai_xe(id)` | Loại xe dự kiến phục vụ khung giờ này — copy sang `chuyen_xe.loai_xe_id` mỗi lần sinh chuyến |
| `he_so_gia` | NUMERIC(4,2) NOT NULL DEFAULT 1.0, CHECK > 0 | Hệ số nhân với `gia_ve.gia_goc` để ra giá bán; 2 lịch của 1 cặp luôn cùng giá trị. **Luôn sửa được kể cả khi cặp đã sinh chuyến** (khác giờ/loại xe) vì mỗi chuyến đã chốt hệ số riêng lúc sinh — hệ số mới chỉ áp dụng cho chuyến sinh sau |
| `dang_ap_dung` | BOOLEAN NOT NULL DEFAULT true | `false` = ngừng sinh chuyến mới từ lịch này — **không xóa/ảnh hưởng** các `chuyen_xe` đã sinh sẵn trước đó. Luôn đổi cùng lúc cho cả 2 lịch của 1 cặp |
| `cap_id` | UUID NOT NULL | Mã chung của 1 **cặp lịch** (đúng 1 lịch `xuoi` + 1 lịch `nguoc` cùng tuyến) — không có bảng riêng cho cặp. `UNIQUE (cap_id, chieu)` đảm bảo mỗi cặp tối đa 1 lịch mỗi chiều; Service tạo/ngừng/xóa cả cặp trong 1 giao dịch nên không có lịch lẻ |
| `ngay_lech` | SMALLINT NOT NULL DEFAULT 0, CHECK ≥ 0 | Chỉ có ý nghĩa ở lịch `nguoc` (lịch `xuoi` luôn 0, có CHECK): chuyến về của 1 chu kỳ chạy sau chuyến đi bao nhiêu ngày. Tính lúc tạo/sửa cặp = số ngày nhỏ nhất để xe đi xong (giờ đi + thời gian chạy cả tuyến = mốc muộn nhất của `tuyen_diem_don_tra.thoi_gian_du_kien_phut`) và nghỉ ≥ 30 phút trước giờ khởi hành chiều về. **Lưu cố định** để sửa thời gian chạy của tuyến sau này không làm lệch các cặp đã có |
| `ngay_tao` | TIMESTAMPTZ NOT NULL DEFAULT now() | |

**Sinh chuyến thủ công theo cặp** (UC-47, `NGHIEP_VU.md` mục 3.5) — **không còn job nền, không còn tham số "N ngày tới"**: `quan_ly` chọn các cặp `dang_ap_dung = true` của 1 tuyến và 1 khoảng ngày chung (không quá khứ, tối đa 180 ngày/lần); với mỗi ngày D trong khoảng, Service sinh chuyến lịch `xuoi` vào ngày D và chuyến lịch `nguoc` vào ngày D + `ngay_lech`, ghép ngày + `gio_khoi_hanh` thành `TIMESTAMPTZ` **kèm múi giờ `Asia/Ho_Chi_Minh` tường minh** (session Postgres mặc định UTC, thiếu bước này giờ lệch 7 tiếng), **bỏ qua (lịch, ngày) đã có chuyến** (truy vấn `EXISTS chuyen_xe WHERE lich_chay_dinh_ky_id = ? AND ngày(gio_khoi_hanh theo giờ VN) = ?`) — nên bấm lại/khoảng chồng lấn không sinh trùng, và 2 lần sinh liền kề nối khít nhau. Toàn bộ trong 1 giao dịch (lỗi ở đâu thì không chuyến nào được tạo). Không có `UNIQUE` DB cho (lịch, ngày); chống trùng ở Service.

**Cặp đã sinh chuyến thì khóa sửa** (UC-18): nếu có ít nhất 1 `chuyen_xe.lich_chay_dinh_ky_id` trỏ tới 1 trong 2 lịch của cặp thì Service từ chối sửa giờ/`loai_xe_id` của cả 2 lịch (và xóa cặp bị FK chặn) — vì chuyến cũ giữ giá trị lúc sinh, sửa lịch sẽ làm 2 bên lệch nhau và các ngày đã có chuyến không bao giờ được sinh lại theo lịch mới. Muốn đổi: `dang_ap_dung = false` rồi tạo lịch mới. `tuyen_id` của lịch không bao giờ đổi được.

**Index nên đánh thêm**: `chuyen_xe(xe_id) WHERE xe_id IS NULL` — dùng cho danh sách "chuyến cần gán xe" của điều độ viên (UC-44), đặc biệt lọc thêm theo ngưỡng cảnh báo 48 tiếng (mục 3.5 `NGHIEP_VU.md`).

---

## 4. Vé

### `ve`

Bảng trung tâm của toàn hệ thống — chịu trách nhiệm cho cơ chế chống trùng ghế (mục 6) và toàn bộ vòng đời đặt vé (mục 3.4, 5).

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `chuyen_id` | UUID NOT NULL, FK → `chuyen_xe(id)` | |
| `so_ghe` | TEXT NOT NULL | Khớp `loai_xe.so_do_ghe` của xe đang gán cho chuyến — **không** `UNIQUE` cùng `chuyen_id` (mục 0) |
| `diem_don_id` | UUID NOT NULL, FK → `diem_don_tra(id)` | Điểm khách chọn — bắt buộc `loai = 'van_phong'` (mục 3.4 bước 5) |
| `diem_tra_id` | UUID NOT NULL, FK → `diem_don_tra(id)` | `van_phong` hoặc `diem_dung` |
| `khach_hang_id` | UUID NULLABLE, FK → `nguoi_dung(id)` | `NULL` nếu vé vãng lai (mua tại quầy/hotline không tài khoản) |
| `ten_khach_vang_lai` | TEXT NULLABLE | Bắt buộc nếu `khach_hang_id IS NULL` (kiểm tra Service) |
| `sdt_khach_vang_lai` | TEXT NULLABLE | |
| `gia` | NUMERIC(12,0) NOT NULL | Lấy từ `gia_ve` tại thời điểm đặt (không tính lại nếu `gia_ve` đổi sau đó) |
| `ma_ve` | TEXT NOT NULL, UNIQUE | Mã riêng của từng vé (1 ghế trên 1 chặng) để khách đọc/tra cứu, dạng `VE000001` — hàm Python sinh từ sequence `ve_ma_seq` (không tái dùng, trigger giữ không sửa được), khác `ma_dat_cho` là mã chung của cả lượt đặt. Cũng là tiền tố mã giao dịch VNPay khi khách trả riêng 1 vé tại quầy |
| `ma_dat_cho` | TEXT NOT NULL | Nhóm các vé cùng 1 lần đặt (mục 3.4) |
| `la_ve_dat_coc` | BOOLEAN NOT NULL DEFAULT false | `true` với các vé bị bắt buộc "thanh toán ngay" trong lô >600.000đ (mục 3.4) |
| `loai_hinh_thanh_toan` | TEXT NOT NULL, CHECK IN (`thanh_toan_ngay`, `thanh_toan_tai_quay`) | Mô tả **kênh/thời điểm trả tiền**, chọn ngay lúc đặt vé — tách biệt khỏi `phuong_thuc_thanh_toan` bên dưới (trả bằng gì). `thanh_toan_tai_quay` dùng chung cho **cả 3 trường hợp**: khách đặt online chọn trả sau, nhân viên quầy vé bán trực tiếp (UC-09), và bán qua hotline (UC-09) — cả 3 đều không áp dụng hạn giữ chỗ nào (mục 3.4/6 `NGHIEP_VU.md`) |
| `phuong_thuc_thanh_toan` | TEXT NULLABLE, CHECK IN (`tien_mat`, `chuyen_khoan`) | Mô tả **trả bằng gì** — chỉ có giá trị khi vé đã thực sự thu tiền (`gio_thanh_toan` được set). Với `loai_hinh_thanh_toan = 'thanh_toan_ngay'` luôn tự động `= 'chuyen_khoan'` (bản chất qua VNPay); với `'thanh_toan_tai_quay'` do nhân viên quầy chọn lúc thu tiền (tiền mặt hoặc đưa QR VNPay cho khách quét) |
| `ma_giao_dich_cong_thanh_toan` | TEXT NULLABLE | Mã giao dịch phía VNPay, set ngay khi `phuong_thuc_thanh_toan = 'chuyen_khoan'` và thanh toán thành công (webhook trả về) — dùng để gọi API hoàn tiền của VNPay sau này (mục 7), kết hợp với `gio_thanh_toan` làm ngày giao dịch gốc. `NULL` nếu trả tiền mặt |
| `ma_tham_chieu_vnpay` | TEXT NULLABLE | Mã giao dịch (`vnp_TxnRef`) của lần tạo đường dẫn thanh toán VNPay gần nhất cho vé trả ngay — để hệ thống tự hỏi VNPay (truy vấn giao dịch) kết quả của lượt đang chờ khi thông báo IPN không tới. Khác `ma_giao_dich_cong_thanh_toan` (mã do VNPay cấp sau khi trả tiền xong) |
| `van_phong_thu_id` | UUID NULLABLE, FK → `diem_don_tra(id)` | Văn phòng **đã thu tiền** vé tại quầy (tiền mặt / chuyển khoản) — ghi lúc thu, không đổi khi vé đổi điểm đón sau đó; `NULL` nếu chưa thu hoặc khách trả online qua VNPay. Dùng cho thống kê tiền quầy / chốt ca (`NGHIEP_VU.md` mục 8.4 điểm 6). Migration `20261208_1100_ve_van_phong_thu.sql` (điền lại cho vé cũ theo điểm đón lúc thu, dựa vào `lich_su_doi_diem_ve`) |
| `da_nhac_sap_di` | BOOLEAN NOT NULL DEFAULT false | Vé đã được nhắc "sắp đến giờ đi" (thông báo cho khách, job `quet_nhac_sap_di`) — để mỗi vé chỉ nhắc đúng 1 lần |
| `trang_thai` | TEXT NOT NULL DEFAULT `'giu_cho'`, CHECK IN (`giu_cho`, `het_han`, `da_thanh_toan`, `da_len_xe`, `da_xuong_xe`, `khong_den`, `da_huy`) | Đúng vòng đời ở mục 5 |
| `gio_bat_dau_dem_han` | TIMESTAMPTZ NULLABLE | Set khi khách **tới màn thanh toán** (mục 3.4 bước 6) — `NULL` nghĩa là ghế đã khóa nhưng chưa bắt đầu tính giờ |
| `han_giu_cho_den` | TIMESTAMPTZ NULLABLE | Hạn giữ ghế, có 2 giai đoạn: (1) **giữ trước khi chọn cách thanh toán**: từ lúc khách bấm "Tiếp tục" (khóa ghế, mục 3.4 bước 5) — mặc định 10 phút (`HAN_GIU_TAM_PHUT`), lượt đặt nằm trong giỏ hàng và đếm ngược tiếp dù khách đã thoát; (2) với `loai_hinh_thanh_toan = 'thanh_toan_ngay'` đã bấm "Thanh toán" (`gio_bat_dau_dem_han` có giá trị): hạn thanh toán của cổng 5 phút + 2 phút đệm cho IPN (`HAN_DE_DUNG_TRE_IPN_PHUT`), hạn chót an toàn — thực tế thường được webhook xử lý sớm hơn (`ARCHITECTURE.md` mục 5). **`NULL` với `thanh_toan_tai_quay`** đã chốt — không có hạn nào, giữ tới giờ khởi hành (mục 3.4/6 `NGHIEP_VU.md`) |
| `gio_thanh_toan` | TIMESTAMPTZ NULLABLE | |
| `gio_len_xe` | TIMESTAMPTZ NULLABLE | |
| `gio_xuong_xe` | TIMESTAMPTZ NULLABLE | |
| `gio_huy` | TIMESTAMPTZ NULLABLE | |
| `ngay_tao` | TIMESTAMPTZ NOT NULL DEFAULT now() | |

**Index bắt buộc**: `(chuyen_id, so_ghe)` — không unique, chỉ để câu `SELECT ... FOR UPDATE` trong `dat_ve_service` quét nhanh đúng các dòng cần khóa (mục 6, `ARCHITECTURE.md` mục 4).

**Không có cột nào đánh dấu "đã hoàn tiền" trên `ve`** — cố ý: 1 vé có tồn tại dòng `lich_su_hoan_tien` (mục 4.1) hay không chính là câu trả lời, tránh 2 nguồn dữ liệu có thể lệch nhau.

### 4.1. `lich_su_hoan_tien`

Ghi lại **mỗi lần hoàn tiền thực sự xảy ra** — tách khỏi vòng đời `ve` để không làm rối bảng chính, và là nguồn dữ liệu duy nhất cho thống kê hoàn tiền của `quan_ly` (mục 8.7 `NGHIEP_VU.md`), đồng thời đóng vai trò **hàng đợi xử lý của `ke_toan`** cho phần không tự động hoàn được (mục 7/8.8 `NGHIEP_VU.md`).

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `ve_id` | UUID NOT NULL, FK → `ve(id)` | |
| `ly_do` | TEXT NOT NULL, CHECK IN (`bat_kha_khang_khong_hoan_thanh`, `loi_nha_xe_giua_duong`, `hoan_truoc_gio_chay`, `tu_dong_hoan_qua_3_tieng`, `thanh_toan_khong_ghi_nhan`) | `thanh_toan_khong_ghi_nhan` (thêm 14/12/2026, migration `20261214_1000`) = **lưới an toàn của IPN**: VNPay đã trừ tiền (chữ ký đúng, số tiền khớp) nhưng vé không ghi nhận được — vé đã hết hạn giữ chỗ vì kết quả tới trễ quá 2 phút đệm, hoặc vé đã bị hủy vì điều độ viên hủy chuyến lúc khách đang trả; vé giữ nguyên trạng thái (`giu_cho` quá hạn / `da_huy`), khoản hoàn `cho_xu_ly` cho `ke_toan`.  `bat_kha_khang_khong_hoan_thanh` = UC-19 (chuyến `gap_su_co` do `loai_su_co = 'loi_khach_quan'`, điều độ viên **hủy chuyến, cho xe quay về** — hoàn ngay cho mọi vé đã trả chưa tới nơi, kể cả khách còn trên xe chờ được chở về), `loi_nha_xe_giua_duong` = UC-41 (chuyến `gap_su_co` do `loai_su_co = 'loi_nha_xe'`, xe dừng **từ ≥ 2 tiếng**, khách chưa lên xe hoặc đang trên xe không chờ nữa — phụ xe hủy tại chỗ hoặc quầy hủy), `hoan_truoc_gio_chay` = UC-41 (khách tự hủy lúc chuyến đang `dang_hoan` trước giờ chạy), `tu_dong_hoan_qua_3_tieng` = **chỉ còn cho dữ liệu cũ** (hoàn khi chờ quá 3 tiếng mà vẫn chở tiếp — bỏ 07/12/2026, không tạo mới). Mọi trường hợp đang dùng đều kèm vé `da_huy`. Lưu thẳng thay vì suy ra qua join mỗi lần thống kê — dùng để `quan_ly` lọc/gộp nhanh theo lý do (mục 8.7 `NGHIEP_VU.md`) |
| `so_tien` | NUMERIC(12,0) NOT NULL | Luôn bằng `ve.gia` tại thời điểm hoàn — hoàn đúng 100%, không có mức khác (mục 7) |
| `trang_thai` | TEXT NOT NULL DEFAULT `'cho_xu_ly'`, CHECK IN (`cho_xu_ly`, `da_hoan_tu_dong`, `da_hoan_chuyen_khoan_thu_cong`) | `cho_xu_ly` = đã xác định phải hoàn nhưng tiền chưa tới tay khách — hàng đợi cho `ke_toan` xử lý (UC-22). `da_hoan_tu_dong` = hoàn qua API VNPay; `da_hoan_chuyen_khoan_thu_cong` = `ke_toan` tự chuyển khoản thủ công (khách trả tiền mặt ban đầu, hoặc API VNPay thất bại) |
| `ma_giao_dich_hoan_tien` | TEXT NULLABLE | `da_hoan_tu_dong`: mã giao dịch hoàn phía VNPay. `da_hoan_chuyen_khoan_thu_cong` (từ 14/12/2026): mã giao dịch chuyển khoản ngân hàng kế toán nhập — **bắt buộc** khi đánh dấu đã chuyển khoản |
| `nhan_vien_xu_ly_id` | UUID NULLABLE, FK → `nguoi_dung(id)` | `ke_toan` đã thực hiện chuyển khoản thủ công — chỉ có giá trị khi `trang_thai = 'da_hoan_chuyen_khoan_thu_cong'` (UC-22) |
| `so_tai_khoan_nhan` | TEXT NULLABLE | Số tài khoản ngân hàng khách cung cấp qua điện thoại, `ke_toan` **lưu trước** khi chuyển khoản (từ 14/12/2026 có thể có cả khi còn `cho_xu_ly`; khoản hoàn qua VNPay thì để trống). Lưu lại để đối soát nếu phát sinh tranh chấp (khách khiếu nại chưa nhận được tiền, hoặc kế toán cần đối chiếu với sao kê ngân hàng) |
| `ten_ngan_hang_nhan` | TEXT NULLABLE | Tên ngân hàng tương ứng `so_tai_khoan_nhan` |
| `ten_chu_tai_khoan_nhan` | TEXT NULLABLE | Tên chủ tài khoản khách đọc qua điện thoại — không nhất thiết trùng tên khách trên vé (khách có thể nhờ chuyển vào tài khoản người khác), lưu lại để đối chiếu đúng người nhận |
| `ma_tham_chieu_vnpay_da_tru` | TEXT NULLABLE | Chỉ với `ly_do = 'thanh_toan_khong_ghi_nhan'`: `vnp_TxnRef` của giao dịch đã trừ tiền (`DC…` cả lượt đặt / `VE…` 1 vé, cho biết luôn ngày giao dịch) — vé không được ghi nhận nên `ve.ma_giao_dich_cong_thanh_toan` vẫn trống, phải lưu ở đây để kế toán đối soát / hoàn qua VNPay |
| `ma_giao_dich_cong_da_tru` | TEXT NULLABLE | Chỉ với `ly_do = 'thanh_toan_khong_ghi_nhan'`: `vnp_TransactionNo` VNPay của giao dịch đã trừ tiền |
| `tai_khoan_nhap_boi`, `tai_khoan_nhap_luc` | UUID NULLABLE FK → `nguoi_dung`, TIMESTAMPTZ | (migration `20261214_1200`) Kế toán đã lưu / sửa tài khoản nhận gần nhất |
| `dang_chuyen_khoan_boi`, `dang_chuyen_khoan_luc` | UUID NULLABLE FK → `nguoi_dung`, TIMESTAMPTZ | (migration `20261214_1200`) Kế toán đã bấm "Bắt đầu chuyển khoản", chưa xác nhận — chỉ người này xác nhận đã chuyển được; đang có thì không sửa tài khoản, không hoàn qua VNPay. Xóa khi xong hoặc "Thôi, chưa chuyển". CHECK: hai cột cùng có / cùng trống, chỉ khi `cho_xu_ly`, phải đủ 3 cột tài khoản nhận |
| `thoi_gian_xac_dinh` | TIMESTAMPTZ NOT NULL DEFAULT now() | Lúc UC-19/41 xác định vé này phải hoàn |
| `thoi_gian_hoan_xong` | TIMESTAMPTZ NULLABLE | Lúc tiền thực sự tới tay khách — `NULL` khi còn `cho_xu_ly` |

**Có lưu thông tin tài khoản ngân hàng nhận tiền** (khác quyết định ban đầu) — phục vụ đối soát khi có tranh chấp/khiếu nại sau này, đối chiếu được với sao kê ngân hàng thật của công ty. Đây là dữ liệu nhạy cảm — chỉ `ke_toan`/`quan_ly` được xem các cột `so_tai_khoan_nhan`/`ten_ngan_hang_nhan`/`ten_chu_tai_khoan_nhan` (kiểm tra ở tầng Service/phân quyền, không phải ai có quyền đọc bảng này cũng thấy được các cột này).

UNIQUE: (`ve_id`) — 1 vé chỉ hoàn tiền đúng 1 lần (không có cơ chế hoàn nhiều đợt). Ràng buộc này cũng là lưới an toàn khi bấm 2 lần (phụ xe / quầy hủy nhận hoàn, điều độ viên hủy chuyến quay về sau khi vài khách đã tự hủy nhận hoàn — `ON CONFLICT DO NOTHING`, không hoàn trùng).

**Index nên đánh thêm**: `(trang_thai) WHERE trang_thai = 'cho_xu_ly'` — dùng cho màn hình "danh sách hoàn tiền đang chờ xử lý" của `ke_toan`, phạm vi toàn hệ thống (mục 8.8 `NGHIEP_VU.md`).

### 4.1a. `cuoc_goi_hoan_tien` (thêm 14/12/2026, migration `20261214_1100`)

Kế toán ghi lại **từng cuộc gọi** cho khách khi xử lý 1 khoản hoàn (UC-22). **Chỉ được thêm** — trigger chặn sửa / xóa / truncate, để đối soát ai đã gọi, lúc nào, kết quả ra sao.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `hoan_tien_id` | UUID NOT NULL, FK → `lich_su_hoan_tien(id)` | Chỉ ghi được khi khoản còn `cho_xu_ly` (kiểm ở câu INSERT) |
| `nguoi_id` | UUID NOT NULL, FK → `nguoi_dung(id)` | Kế toán đã gọi |
| `ket_qua` | TEXT NOT NULL, CHECK IN (`khong_nghe_may`, `hen_goi_lai`, `da_lay_tai_khoan`) | |
| `hen_goi_lai_luc` | TIMESTAMPTZ NULLABLE | Bắt buộc khi và chỉ khi `ket_qua = 'hen_goi_lai'` (CHECK); phải sau thời điểm ghi (kiểm ở service) |
| `noi_dung` | TEXT NULLABLE | Ghi chú tự do, tối đa 1000 ký tự |
| `thoi_gian` | TIMESTAMPTZ NOT NULL DEFAULT now() | |

Index `(hoan_tien_id, thoi_gian DESC)` — lấy cuộc gọi gần nhất của mỗi khoản. Danh sách chờ xử lý của kế toán xếp: khoản có cuộc gọi gần nhất là hẹn gọi lại **đã tới giờ** lên đầu → khoản cũ nhất → khoản hẹn gọi lại chưa tới giờ xuống cuối.

### 4.2. `lich_su_doi_diem_ve`

Mỗi lần `nhan_vien_quay_ve` đổi điểm đón / điểm trả của **1 vé** ghi 1 dòng (migration `20261208_1000_lich_su_doi_diem_ve.sql`, chốt 08/12/2026 — `NGHIEP_VU.md` mục 8.4 điểm 5). `ve.diem_don_id` / `ve.diem_tra_id` luôn là điểm hiện tại; bảng này giữ điểm cũ để đối soát khi khách phàn nàn.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `ve_id` | UUID NOT NULL, FK → `ve(id)` | |
| `diem_don_cu_id`, `diem_tra_cu_id` | UUID NOT NULL, FK → `diem_don_tra(id)` | Điểm trước khi đổi |
| `diem_don_moi_id`, `diem_tra_moi_id` | UUID NOT NULL, FK → `diem_don_tra(id)` | Điểm sau khi đổi |
| `nhan_vien_id` | UUID NOT NULL, FK → `nguoi_dung(id)` | Nhân viên quầy thực hiện |
| `thoi_diem` | TIMESTAMPTZ NOT NULL DEFAULT now() | |

Index: `(ve_id, thoi_diem)`. Ràng buộc nghiệp vụ kiểm ở tầng repository (cùng transaction khóa chuyến + ghế như bán vé): cùng khu vực với điểm cũ (giá theo cặp khu vực nên không đổi), điểm đón mới là văn phòng, đúng thứ tự lộ trình, ghế trống trên đoạn mới, vé `giu_cho` / `da_thanh_toan`, chuyến `chua_khoi_hanh`.

---

## 5. Gửi hàng

### 5.1. `loai_hang`

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `ten` | TEXT NOT NULL UNIQUE | VD "thường", "dễ vỡ", "hàng lạnh", "tài liệu" |
| `la_hang_cam` | BOOLEAN NOT NULL DEFAULT false | Chặn ngay khi tạo đơn nếu `true` (mục 10.1) |

### 5.2. `don_hang`

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `tuyen_id` | UUID NOT NULL, FK → `tuyen(id)` | Tuyến khách muốn gửi qua — chọn lúc nhận hàng, **không phải** 1 chuyến cụ thể (mục 10.2) |
| `chuyen_id` | UUID NULLABLE, FK → `chuyen_xe(id)` | **`NULL`** = đơn đang chờ, chưa được phụ xe chọn xếp lên chuyến nào. Chỉ có giá trị **sau khi** chuyển `da_len_xe` (UC-26, mục 10.2) — không ràng buộc `loai_xe` hay bất kỳ điều kiện nào khác ngoài đúng `tuyen_id` |
| `diem_gui_id` | UUID NOT NULL, FK → `diem_don_tra(id)` | |
| `diem_nhan_id` | UUID NOT NULL, FK → `diem_don_tra(id)` | |
| `can_nang_kg` | NUMERIC(8,2) NOT NULL | Vẫn cân thực tế lúc nhận hàng, nhưng chỉ để nhân viên tham khảo lúc định giá cước — **không dùng để tính/chặn sức chứa xe** (mục 10.2, đã bỏ `loai_xe.suc_chua_hang_kg`) |
| `dai_cm`, `rong_cm`, `cao_cm` | NUMERIC(8,2) NULLABLE | Tùy chọn, dùng tham khảo khi cân/đo (mục 10.1) |
| `loai_hang_id` | UUID NOT NULL, FK → `loai_hang(id)` | |
| `mo_ta_hang` | TEXT NULLABLE | Chi tiết hàng bên trong (VD "2 thùng quần áo, 1 đôi giày"), **bắt buộc khi tạo đơn mới** (API kiểm 2–200 ký tự); `NULL` ở đơn tạo trước migration `20261209_1000_don_hang_mo_ta_hang.sql`. Sửa được qua `lich_su_chinh_sua_don` |
| `so_kien` | INTEGER NOT NULL DEFAULT 1, CHECK 1–99 | Số kiện (thùng / bao) của đơn — mỗi kiện in 1 nhãn "KIỆN i/N" (migration `20261209_1100_don_hang_so_kien.sql`; đơn cũ = 1). Không sửa sau khi tạo |
| `gia_cuoc` | NUMERIC(12,0) NOT NULL | **Nhân viên gửi hàng tự nhập tay** — không có công thức/bảng giá tự động (mục 10.1) |
| `ten_nguoi_gui`, `sdt_nguoi_gui` | TEXT NOT NULL | Không cần tài khoản, không thu email (mục 10.1) |
| `ten_nguoi_nhan`, `sdt_nguoi_nhan` | TEXT NOT NULL | |
| `phuong_thuc_thanh_toan` | TEXT NOT NULL, CHECK IN (`nguoi_gui_tra_truoc`, `cod_nguoi_nhan_tra`) | |
| `da_thu_tien` | BOOLEAN NOT NULL DEFAULT false | Chỉ cập nhật sau xác nhận thu tại quầy; COD chỉ được đánh dấu khi giao |
| `thoi_gian_thu` | TIMESTAMPTZ NULLABLE | Thời điểm xác nhận thu cước |
| `nhan_vien_thu_id` | UUID NULLABLE, FK → `nguoi_dung(id)` | Nhân viên xác nhận khoản thu |
| `ma_van_don` | TEXT NOT NULL UNIQUE | In trên biên nhận đưa người gửi — không gửi SMS/email tự động (mục 10.3.1) |
| `trang_thai` | TEXT NOT NULL DEFAULT `'cho_van_chuyen'`, CHECK IN (`cho_van_chuyen`, `da_len_xe`, `cho_lay`, `da_giao`, `qua_han_luu_kho`, `da_huy`) | Vòng đời ở mục 10.3. `qua_han_luu_kho` ("hàng tồn") không phải trạng thái tự hủy — chỉ đánh dấu cần xử lý thủ công (UC-25). `da_huy` chỉ do nhân viên văn phòng gửi chuyển thủ công (xem cột hủy bên dưới) |
| `nhan_vien_gui_id` | UUID NOT NULL, FK → `nguoi_dung(id)` | Người tạo đơn (mục 10.4.1) |
| `nhan_vien_nhan_id` | UUID NULLABLE, FK → `nguoi_dung(id)` | Người xác nhận giao (mục 10.4.2), `NULL` cho tới khi `da_giao` |
| `thoi_gian_den_diem_nhan` | TIMESTAMPTZ NULLABLE | Set khi phụ xe xác nhận dỡ hàng, chuyển `cho_lay` (UC-27) — mốc để tính 7/14 ngày cho UC-25 (mục 10.3.1). `NULL` trước đó |
| `da_thong_bao_nguoi_nhan` | BOOLEAN NOT NULL DEFAULT false | Nhân viên gửi hàng tích khi gọi điện báo người nhận **thành công** (mục 10.3.1/10.4.2) — hệ thống chỉ lưu đúng 1 cờ này, không đếm số cuộc gọi. `false` khi tới mốc 7 ngày (UC-25) nghĩa là chưa từng liên lạc được, cần gọi thẳng người gửi thay vì tiếp tục thử người nhận. Về `false` khi **SĐT người nhận bị sửa** (số mới chưa được báo; lịch sử liên hệ cũ vẫn ở `lich_su_lien_he_don_hang`) |
| `co_canh_bao_cho_lau` | BOOLEAN NOT NULL DEFAULT false | Tự động bật bởi job khi `cho_lay` đủ 7 ngày mà chưa `da_giao` (UC-25 ⏱) — nhắc nhân viên gửi hàng xử lý (UC-25). Không liên quan tới việc hủy/thanh lý, chỉ để nhắc. Về `false` khi phụ xe dỡ hàng (mốc `thoi_gian_den_diem_nhan` tính lại từ đầu) |
| `da_nhac_goi_bao` | BOOLEAN NOT NULL DEFAULT false | *(migration `20261021_0900`)* Job bật khi hàng đã `cho_lay` ≥ 24 giờ mà `da_thong_bao_nguoi_nhan` vẫn `false` (trước mốc 7 ngày) và đã gửi 1 lời nhắc cho nhân viên văn phòng nhận — bảo đảm mỗi đơn chỉ được nhắc đúng 1 lần (`NGHIEP_VU_GUI_HANG.md` mục 5.2). Về `false` khi phụ xe dỡ hàng (hoàn tác dỡ rồi dỡ lại thì được nhắc lại theo mốc mới) hoặc khi SĐT người nhận bị sửa |
| `ngay_tao` | TIMESTAMPTZ NOT NULL DEFAULT now() | |
| `ngay_giao` | TIMESTAMPTZ NULLABLE | |

CHECK bổ sung (migration `20261004_0900`): `diem_gui_id <> diem_nhan_id`, `gia_cuoc > 0`.

Cột bổ sung cho **hủy đơn** (migration `20261011_0900`, nghiệp vụ ở `NGHIEP_VU_GUI_HANG.md` mục 5.4, UC-54): hủy = trả lại kiện hàng cho người gửi, chỉ khi đơn `cho_van_chuyen` và `chuyen_id IS NULL`, do nhân viên **văn phòng gửi** thao tác. Không xóa dòng, không dùng lại mã vận đơn; trigger `trg_lich_su_trang_thai_don` tự ghi mốc `cho_van_chuyen → da_huy`.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `ly_do_huy` | TEXT NULLABLE, CHECK IN (`khach_doi_y`, `nhap_sai_thong_tin`, `hang_khong_du_dieu_kien`, `khac`) | `khac` bắt buộc có `ghi_chu_huy` (kiểm ở schema) |
| `ghi_chu_huy` | TEXT NULLABLE | Tối đa 200 ký tự |
| `nhan_vien_huy_id` | UUID NULLABLE, FK → `nguoi_dung(id)` | Người hủy (đồng thời là người chi tiền hoàn) |
| `thoi_gian_huy` | TIMESTAMPTZ NULLABLE | |
| `so_tien_hoan` | NUMERIC(12,0) NULLABLE | = `gia_cuoc` khi đơn trả trước đã thu, hoàn tiền mặt tại quầy; `NULL` = không hoàn (COD / chưa thu). Không đi qua `lich_su_hoan_tien` |

CHECK `don_hang_thong_tin_huy_day_du`: `(trang_thai = 'da_huy') = (ly_do_huy, nhan_vien_huy_id, thoi_gian_huy đều NOT NULL)`. Index `(nhan_vien_huy_id, thoi_gian_huy) WHERE so_tien_hoan IS NOT NULL` cho đối soát. Thống kê (UC-39) và đối soát tiền mặt **trừ** `so_tien_hoan` theo ngày hủy, tính ở văn phòng gửi.

Cột bổ sung `khoa_chong_trung` (TEXT NULLABLE, migration `20261005_0900`): khóa chống tạo trùng đơn do FE sinh cho mỗi lần xác nhận tạo đơn (header `Idempotency-Key`). UNIQUE `(nhan_vien_gui_id, khoa_chong_trung) WHERE khoa_chong_trung IS NOT NULL` — gửi lại cùng khóa (bấm 2 lần, mạng chậm) trả lại đơn đã tạo.

`da_thong_bao_nguoi_nhan` là cờ **một chiều** (chỉ bật `true`, không bao giờ hạ về `false`): 1 lần gọi lại thất bại không được xóa dấu "đã từng báo được", vì UC-25 rẽ nhánh theo đúng cờ này (đã từng báo được → gọi lại người nhận; chưa từng → gọi người gửi).

**Index nên đánh thêm**: `(tuyen_id) WHERE chuyen_id IS NULL` — dùng cho danh sách "đơn hàng đang chờ chất lên chuyến" của phụ xe tại 1 điểm (UC-26), sắp theo `ngay_tao` (thứ tự thời gian, mục 10.2). `(chuyen_id)` — dùng khi tra cứu đơn hàng theo chuyến cụ thể (VD danh sách cần dỡ ở UC-27). `(trang_thai, thoi_gian_den_diem_nhan) WHERE trang_thai = 'cho_lay'` — dùng cho job quét mốc 7/14 ngày (UC-46).

Index bổ sung cho màn hình tại quầy (migration `20261004_0900`): `(diem_gui_id, ngay_tao DESC)` — danh sách "Đơn gửi đi"; `(diem_nhan_id, trang_thai) WHERE trang_thai IN ('da_len_xe','cho_lay','qua_han_luu_kho')` — màn "Hàng đến"; `(sdt_nguoi_nhan)`, `(sdt_nguoi_gui)` — tra cứu khi người nhận quên mã vận đơn (mục 10.3.1 điểm 5).

### 5.2a. `lich_su_lien_he_don_hang` *(bảng bổ sung — migration `20261002_0900`)*

Mỗi lần nhân viên gửi hàng gọi người nhận/người gửi hoặc báo quản lý cho 1 đơn ở văn phòng nhận (mục 10.3.1, UC-25). `NGHIEP_VU.md` 10.3.1 chỉ bắt buộc 1 cờ `da_thong_bao_nguoi_nhan`; bảng này lưu thêm **hướng xử lý đã thỏa thuận** (UC-25: chờ thêm / nhờ lấy hộ / gửi lại...) và ai đã liên hệ — cần khi quản lý thanh lý hàng tồn. *(Cần nhóm thống nhất cập nhật lại câu "không đếm số cuộc gọi" trong NGHIEP_VU 10.3.1.)*

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `don_hang_id` | UUID NOT NULL, FK → `don_hang(id)` ON DELETE CASCADE | |
| `nhan_vien_id` | UUID NOT NULL, FK → `nguoi_dung(id)` | Nhân viên gửi hàng tại văn phòng nhận |
| `doi_tuong` | TEXT NOT NULL, CHECK IN (`nguoi_nhan`, `nguoi_gui`, `quan_ly`) | |
| `ket_qua` | TEXT NOT NULL, CHECK IN (`da_lien_he`, `khong_lien_he_duoc`, `da_bao_quan_ly`) | CHECK thêm: `(doi_tuong = 'quan_ly') = (ket_qua = 'da_bao_quan_ly')` |
| `ghi_chu` | TEXT NULLABLE | Hướng xử lý đã thỏa thuận |
| `ngay_tao` | TIMESTAMPTZ NOT NULL DEFAULT now() | |

Index: `(don_hang_id, ngay_tao DESC)`. "Báo quản lý" chỉ hợp lệ khi đơn đã có cảnh báo 7 ngày hoặc là hàng tồn; ghi lịch sử + bật cờ + tạo `thong_bao` cho quản lý trong cùng 1 transaction.

### 5.2b. `lich_su_trang_thai_don` *(bảng bổ sung — migration `20261005_0900`)*

Mỗi lần `don_hang.trang_thai` đổi (và lúc tạo đơn). **Ghi bằng trigger** `trg_lich_su_trang_thai_don` trên `don_hang` nên mọi đường đổi trạng thái (giao hàng, phụ xe chất/dỡ, job quét 7/14 ngày) đều được ghi mà service không cần nhớ. Người thực hiện lấy từ `set_config('app.nguoi_dung_id', ..., true)` do repository gọi trước khi UPDATE; không có = hệ thống tự chuyển (job UC-46).

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `don_hang_id` | UUID NOT NULL, FK → `don_hang(id)` ON DELETE CASCADE | |
| `tu_trang_thai` | TEXT NULLABLE | NULL = dòng tạo đơn |
| `den_trang_thai` | TEXT NOT NULL | |
| `nguoi_thuc_hien_id` | UUID NULLABLE, FK → `nguoi_dung(id)` ON DELETE SET NULL | NULL = hệ thống |
| `thoi_gian` | TIMESTAMPTZ NOT NULL DEFAULT now() | |

Index: `(don_hang_id, thoi_gian)`. Đơn có từ trước migration chỉ được dựng lại 2 mốc biết chắc (tạo đơn, giao hàng).

### 5.2c. `lich_su_chinh_sua_don` *(bảng bổ sung — migration `20261006_0900`)*

Nhật ký mỗi lần nhân viên sửa **tên / SĐT người gửi, người nhận** của đơn chưa giao (gõ nhầm số là lỗi thường gặp nhất, ảnh hưởng việc gọi báo người nhận — mục 10.3.1). Không sửa tuyến, điểm nhận, loại hàng, cước: các thứ đó ảnh hưởng chuyến xe và đối soát tiền nên phải hủy đơn rồi tạo lại. Bảng **chỉ INSERT** (repository không có hàm sửa/xóa nhật ký). Mỗi trường đổi = 1 dòng; gõ lại đúng giá trị cũ không tạo dòng. `thoi_gian` dùng `clock_timestamp()` (không phải `now()`) để thứ tự khớp thứ tự sửa thật khi nhiều lần sửa xếp hàng chờ khóa dòng đơn.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `don_hang_id` | UUID NOT NULL, FK → `don_hang(id)` ON DELETE CASCADE | |
| `truong` | TEXT NOT NULL, CHECK IN (`ten_nguoi_gui`, `sdt_nguoi_gui`, `ten_nguoi_nhan`, `sdt_nguoi_nhan`, `mo_ta_hang`) | `mo_ta_hang` thêm 09/12/2026 (migration `20261209_1000`) |
| `gia_tri_cu` | TEXT NULLABLE | |
| `gia_tri_moi` | TEXT NOT NULL | |
| `nguoi_thuc_hien_id` | UUID NOT NULL, FK → `nguoi_dung(id)` | Nhân viên gửi hàng tại văn phòng gửi hoặc văn phòng nhận |
| `ly_do` | TEXT NULLABLE | Tối đa 200 ký tự |
| `thoi_gian` | TIMESTAMPTZ NOT NULL DEFAULT now() | |

Index: `(don_hang_id, thoi_gian)`. Chặn sửa khi `trang_thai = 'da_giao'` (kiểm tra sau khi khóa dòng `FOR UPDATE`).

### 5.3. `bao_cao_su_co_hang` *(bảng bổ sung — không có tên tường minh trong `NGHIEP_VU.md`, giống tiền lệ `thong_bao` mục 6.1)*

> **Không dùng nữa từ 12/12/2026:** bỏ UC-28 (phụ xe báo thất lạc / hư hỏng). Bảng và dữ liệu cũ **giữ nguyên** nhưng không còn API, màn hình hay thống kê nào ghi / đọc. Sự cố hàng giờ đi qua biên bản khiếu nại (mục 5.3b).

Lưu vết báo cáo thất lạc/hư hỏng của phụ xe (UC-28) — nếu chỉ đẩy real-time cho nhân viên gửi hàng/`quan_ly` rồi không lưu gì, thông tin sẽ mất nếu người nhận đang offline, và không xem lại được lịch sử báo cáo của 1 đơn hàng.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `don_hang_id` | UUID NOT NULL, FK → `don_hang(id)` | |
| `nguoi_bao_cao_id` | UUID NOT NULL, FK → `nguoi_dung(id)` | Luôn là `phu_xe` (UC-28) |
| `mo_ta` | TEXT NOT NULL | Nội dung thất lạc/hư hỏng phụ xe nhập |
| `ngay_tao` | TIMESTAMPTZ NOT NULL DEFAULT now() | |

Không đổi `don_hang.trang_thai` — chỉ ghi nhận, không chặn UC-26/UC-27 (`NGHIEP_VU.md` mục 12, UC-28).

### 5.3b. `khieu_nai_don_hang` + `lich_su_khieu_nai_don` *(bảng bổ sung — migration `20261209_1200`, đặc tả `KHIEU_NAI_DON_HANG_GUI.md`)*

Biên bản khiếu nại hàng thiếu / hỏng **bên trong** kiện: nhân viên gửi hàng (văn phòng nhận) lập sau khi xem đủ video đóng hàng + mở hàng (trong 72 giờ từ `don_hang.ngay_giao`) **khi quản lý đã đồng ý bên ngoài và nhà xe nhận lỗi** — không có bước quản lý xác nhận trong hệ thống (migration `20261209_1500` bỏ bước này); kế toán chuyển khoản một khoản gộp. Không lưu file video.

| Cột `khieu_nai_don_hang` | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `don_hang_id` | UUID NOT NULL, FK → `don_hang(id)` | Chỉ mục duy nhất `uq_khieu_nai_moi_don_mot_bien_ban`: mỗi đơn tối đa 1 biên bản |
| `loai` | TEXT NOT NULL | `thieu_ben_trong` / `hu_hong_ben_trong` |
| `mo_ta` | TEXT NOT NULL | Từ 5 ký tự |
| `da_xem_video_dong_hang`, `da_xem_video_mo_hang` | BOOLEAN NOT NULL | CHECK: cả hai phải `true` |
| `so_bien_ban` | TEXT NOT NULL UNIQUE | Tự sinh `KN-YYYYMMDD-NNNN` (ngày lập giờ VN + `seq_so_bien_ban_khieu_nai`), in lên biên bản (migration `20261209_1400`) |
| `so_giay_to_nguoi_khieu_nai` | TEXT NULLABLE | CCCD 12 số / CMND 9 số của người khiếu nại; NULL chỉ với biên bản cũ lập trước migration, biên bản mới bắt buộc |
| `ghi_chu_bang_chung` | TEXT NULLABLE | Kênh nhận video (Zalo, email...) |
| `ten_nguoi_khieu_nai`, `sdt_nguoi_khieu_nai` | TEXT NOT NULL | Người đến khiếu nại (có thể là người nhà) |
| `ngan_hang`, `so_tai_khoan`, `ten_chu_tai_khoan` | TEXT NOT NULL | Nơi chuyển khoản |
| `nhan_vien_lap_id`, `thoi_gian_lap` | UUID FK → `nguoi_dung`, TIMESTAMPTZ | |
| `trang_thai` | TEXT NOT NULL DEFAULT `cho_chi` | `cho_chi` (đã lập, chờ kế toán chuyển khoản) → `hoan_tat`. CHECK buộc `hoan_tat` có đủ thông tin chi, `cho_chi` chưa có |
| `tien_hoan_cuoc` | NUMERIC(12,0) NOT NULL | Chụp lại `don_hang.gia_cuoc` lúc lập (hoàn 100%), không sửa được |
| `tien_den_bu` | NUMERIC(12,0) NOT NULL DEFAULT 0 | Nhân viên nhập lúc lập (đã thống nhất với quản lý bên ngoài), `>= 0` |
| `ke_toan_chi_id`, `thoi_gian_chi`, `ma_giao_dich_chi` | | Kế toán bấm "đã chi"; chỉ chi được một lần |
| `dang_chuyen_khoan_boi`, `dang_chuyen_khoan_luc` | UUID NULLABLE FK → `nguoi_dung`, TIMESTAMPTZ | (migration `20261214_1200`) Kế toán đã bấm "Bắt đầu chuyển khoản" — chỉ người này bấm "đã chi" được; xóa khi chi xong hoặc "Thôi, chưa chuyển". CHECK: cùng có / cùng trống, chỉ khi `cho_chi` |

`lich_su_khieu_nai_don` (`id`, `don_hang_id`, `khieu_nai_id` nullable, `hanh_dong` ∈ `khong_du_dieu_kien` / `lap` / `da_chi`, `ghi_chu`, `nguoi_thuc_hien_id`, `thoi_gian`): nhật ký mọi bước; dòng `khong_du_dieu_kien` (khách phản ánh nhưng thiếu video) không có biên bản nên `khieu_nai_id` để trống. **Không đụng két quầy / đối soát tiền mặt.**

---

## 6. Thông báo & nhật ký

### 6.1. `thong_bao` *(bảng bổ sung — không có tên tường minh trong `NGHIEP_VU.md`, cần thiết để không mất thông báo khi khách offline)*

`NGHIEP_VU.md` mô tả đẩy thông báo qua WebSocket (mục 8.1, 8.2) nhưng không nói nơi lưu trữ — nếu chỉ đẩy real-time, khách không online lúc sự kiện xảy ra sẽ mất thông báo vĩnh viễn.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `nguoi_nhan_id` | UUID NOT NULL, FK → `nguoi_dung(id)` | |
| `noi_dung` | TEXT NOT NULL | |
| `ve_id` | UUID NULLABLE, FK → `ve(id)` | Liên kết ngữ cảnh nếu gắn với 1 vé cụ thể (đổi xe, sự cố, sắp tới giờ) |
| `don_hang_id` | UUID NULLABLE, FK → `don_hang(id)` | Liên kết cảnh báo hàng chờ lâu |
| `da_doc` | BOOLEAN NOT NULL DEFAULT false | |
| `ngay_tao` | TIMESTAMPTZ NOT NULL DEFAULT now() | |
| `duong_dan` | TEXT NULLABLE | Trang frontend mở ra khi bấm vào thông báo (VD `/nhan-vien/quan-ly/lich-chay.html`) — dùng cho cán bộ; `NULL` = chỉ có chữ. Migration `20261023_0900_thong_bao_duong_dan.sql` |

**Thông báo gửi cho khách hàng** (`services/thong_bao_khach_service.py`, hiển thị ở trang Thông báo, kèm đẩy real-time qua WebSocket `/ws` và huy hiệu số chưa đọc): đặt vé thành công (chốt trả tại quầy), thanh toán thành công (cả lượt hoặc riêng 1 vé), thanh toán không thành công, hết hạn giữ chỗ (`jobs/quet_ve_het_han`), không đến (`services/khong_den_service`, khi phụ xe tích xác nhận lúc rời điểm, kèm số lần vi phạm), hoàn tác không đến (phụ xe gỡ ghi nhận), sắp đến giờ đi (`jobs/quet_nhac_sap_di`, nhắc 1 lần khi còn `NHAC_TRUOC_GIO_DON_PHUT` phút tới giờ đón tại đúng điểm đón). Thông báo về xe đến điểm/sự cố do phụ xe gửi ở `chuyen_xe_service`. Ghi DB trước rồi mới đẩy; lỗi gửi thông báo không làm hỏng nghiệp vụ chính.

**Thông báo gửi cho quản lý** (chuông ở thanh trên cùng khung Quản lý, `frontend/nhan-vien/quan-ly/thong-bao.js`, dùng chung API `/thong-bao/*` với mọi vai trò): hàng tồn cần quản lý xử lý (UC-25), chuyến bị hủy (trước giờ chạy hoặc giữa đường quay về — tóm tắt số vé hoàn, số hàng trả về; từ 12/12/2026), giấy tờ nhân sự sắp/đã hết hạn (UC-49, gửi `quan_ly_nhan_su`; chỉ tới chuông Quản lý khi chưa có tài khoản `quan_ly_nhan_su` nào đang hoạt động — `quan_ly_nhan_su` không dùng chuông này), và hai nhắc việc hằng ngày của `jobs/nhac_quan_ly.py` gửi cho mọi `quan_ly` đang hoạt động, mỗi tình trạng chỉ một lần (nội dung chứa ngày cuối cùng nên giữ nguyên khi tình trạng không đổi; so sánh bằng `thong_bao_repository.da_co_thong_bao_giong`): (1) cặp lịch chạy đang áp dụng chỉ còn chuyến đến hết `NGUONG_NHAC_SINH_CHUYEN_NGAY` (7) ngày tới, đã hết chuyến, hoặc chưa sinh chuyến nào → mở trang Lịch chạy; (2) tuyến có lịch đang áp dụng mà bộ giá cuối kết thúc trong `NGUONG_NHAC_BO_GIA_NGAY` (14) ngày, đã kết thúc, hoặc chưa có bộ giá → mở trang Giá vé. Chỉ nhắc, không tự sinh chuyến hay tạo giá. Giao diện Quản lý gồm nhiều trang .html nên chuông không dựa riêng vào WebSocket: mỗi trang tải xong là hỏi API lấy số chưa đọc, hỏi lại mỗi 60 giây và khi tab hiện lại.

### 6.2. `nhat_ky_admin`

Nhật ký thao tác của **`quan_ly`** — phục vụ tra soát. Hành động của `quan_ly_nhan_su` ghi ở bảng riêng (mục 6.3), không ghi vào đây.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `admin_id` | UUID NOT NULL, FK → `nguoi_dung(id)` | |
| `hanh_dong` | TEXT NOT NULL | VD `tao_tai_khoan`, `khoa_tai_khoan`, `mo_khoa_tai_khoan`, `sua_bien_che_co_dinh`, `cau_hinh_gia_ve`... (không còn gỡ hạn chế khách hàng: khách do hệ thống tự khóa, không ai gỡ — `NGHIEP_VU.md` mục 9). `ghi_chu` lưu lý do khóa/mở khóa (bắt buộc ở UC-37). Migration: `20261023_1000_tao_bang_nhat_ky_admin.sql` |
| `doi_tuong_loai` | TEXT NOT NULL | Bảng/loại đối tượng bị tác động |
| `doi_tuong_id` | UUID NOT NULL | |
| `ghi_chu` | TEXT NULLABLE | |
| `thoi_gian` | TIMESTAMPTZ NOT NULL DEFAULT now() | |

### 6.3. `nhat_ky_quan_ly_nhan_su` *(tách riêng khỏi `nhat_ky_admin`)*

Bảng này **chỉ ghi hành động do chính `quan_ly_nhan_su` thực hiện**. Nó **không dùng chung** với `quan_ly`. Với thiết kế này:
- `nhat_ky_admin` (đã có sẵn ở mục 6.2 file này) **giữ nguyên nghĩa gốc ban đầu của nó** — chỉ ghi hành động của `quan_ly` (tuyến, giá, xe, biên chế, tài khoản do `quan_ly` tạo/khóa...).
- `nhat_ky_quan_ly_nhan_su` là bảng **hoàn toàn tách biệt**, chỉ ghi 6 loại hành động mà `quan_ly_nhan_su` được phép làm — không lẫn hành động của `quan_ly` hay bất kỳ vai trò nào khác, kể cả khi 2 vai trò cùng làm 1 việc giống nhau (VD cả `quan_ly` và `quan_ly_nhan_su` đều tạo được tài khoản `phu_xe` — nhưng chỉ dòng do `quan_ly_nhan_su` tạo mới vào bảng này).

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `quan_ly_nhan_su_id` | UUID NOT NULL, FK → `nguoi_dung(id)` | Người thực hiện. Phải có `vai_tro = 'quan_ly_nhan_su'` — kiểm tra ở Service lúc ghi (không dùng `CHECK` được vì phải join sang `nguoi_dung`) |
| `hanh_dong` | TEXT NOT NULL, CHECK IN (`tao_tai_khoan`, `khoa_tai_khoan`, `mo_khoa_tai_khoan`, `tao_ho_so_nhan_su`, `sua_ho_so_nhan_su`, `cho_nghi_viec`, `doi_van_phong`) | 7 hành động đúng phạm vi UC-36/37 (khi actor là `quan_ly_nhan_su`) + UC-51 + nhánh đổi văn phòng của UC-36 (`doi_van_phong`, migration `20261106_0900`). Không có `xoa_tai_khoan` — xem mục 0.3 |
| `doi_tuong_loai` | TEXT NOT NULL, CHECK IN (`nguoi_dung`, `nhan_su_van_hanh`) | `nguoi_dung` khi thao tác lên tài khoản (`tao_tai_khoan`/`khoa_tai_khoan`/`mo_khoa_tai_khoan`); `nhan_su_van_hanh` khi thao tác lên hồ sơ (`tao_ho_so_nhan_su`/`sua_ho_so_nhan_su`/`cho_nghi_viec`) |
| `doi_tuong_id` | UUID NOT NULL | id tương ứng với `doi_tuong_loai` |
| `ghi_chu` | TEXT NULLABLE | VD lý do khóa tài khoản, lý do nghỉ việc |
| `thoi_gian` | TIMESTAMPTZ NOT NULL DEFAULT now() | |

**Quy ước:**
- Bảng **chỉ `INSERT`**, không có `UPDATE`/`DELETE` ở bất kỳ tầng nào (Repository không viết hàm sửa/xóa) — đảm bảo nhật ký không bị chỉnh sửa sau khi ghi.
- Ghi trong **cùng transaction** với thao tác nghiệp vụ — thao tác thành công thì có log, thất bại thì không có log "ma".
- Index nên đánh: `nhat_ky_quan_ly_nhan_su(quan_ly_nhan_su_id, thoi_gian DESC)` (xem nhật ký của chính mình — UC-52) và `nhat_ky_quan_ly_nhan_su(doi_tuong_loai, doi_tuong_id, thoi_gian DESC)` (tra lịch sử 1 tài khoản/hồ sơ cụ thể, kể cả lý do khóa gần nhất cho UC-37).

### 6.3a. `nhat_ky_dieu_do` *(migration `20261213_1000`, chốt 13/12/2026)*

Nhật ký thao tác của điều độ viên để đối soát trách nhiệm (điều độ viên hủy được chuyến). Mỗi thao tác điều độ (gán / đổi / gỡ xe, xe chạy thay, trả xe gốc, báo / bỏ hoãn, xác nhận xe chạy được, cho chạy tiếp, đổi nguyên nhân, cập nhật tình hình, điều xe thay giữa đường, hủy chuyến quay về, hủy chuyến bất khả kháng) ghi 1 dòng mỗi chuyến, cùng lúc với diễn biến `su_kien_chuyen`.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `nguoi_id` | UUID FK → `nguoi_dung` | Chỉ ghi khi `vai_tro = dieu_do_vien` (lọc trong câu INSERT) — phụ xe bấm "cho chạy tiếp" không vào bảng này |
| `hanh_dong` | TEXT | Cùng mã với `su_kien_chuyen.loai` |
| `chuyen_id` | UUID NULL | **Cố ý không khóa ngoại**: chuyến bị xóa / sửa thì nhật ký vẫn còn |
| `ma_chuyen`, `ma_tuyen`, `ten_tuyen`, `gio_khoi_hanh`, `bien_so_xe` | | Chụp lại lúc ghi (xe = xe đang chạy chuyến, xe chạy thay nếu có) |
| `noi_dung` | TEXT | Câu mô tả (giống diễn biến) |
| `chi_tiet` | JSONB NULL | Chỉ với 2 thao tác hủy: lý do, vé hoàn (mã, ghế, khách, SĐT, số tiền, hoàn VNPay tự động / chờ kế toán), tổng tiền hoàn, vé bị hủy không hoàn, đơn hàng đang trên xe |
| `thoi_gian` | TIMESTAMPTZ | |

Chỉ được **thêm**: trigger `nhat_ky_dieu_do_chi_them` chặn `UPDATE` / `DELETE` / `TRUNCATE`. Xem: quản lý toàn bộ (`GET /quan-ly/nhat-ky-dieu-do`), điều độ viên dòng của mình (`GET /dieu-do/nhat-ky`). Ghi nhật ký lỗi không làm hỏng thao tác đã xong, chỉ ghi log mức ERROR.

### 6.4. Tín hiệu thay đổi cho real-time *(không phải bảng — hàm + trigger, migration `20261212_1100`)*

Không lưu gì thêm: chỉ phát `pg_notify('thay_doi', '{"chu_de": [...]}')` khi dữ liệu đổi, để backend báo các trang đang mở tự tải lại (`ARCHITECTURE.md` mục 6.1). Gửi trong giao dịch nên **chỉ phát khi giao dịch commit**; rollback thì không có tín hiệu.

| Hàm / trigger | Trên bảng | Chủ đề phát |
|---|---|---|
| `phat_tin_hieu_thay_doi(TEXT[])` | — | Hàm chung: bỏ phần tử rỗng / trùng rồi `pg_notify` |
| `trg_tin_hieu_ve` → `tg_tin_hieu_ve()` | `ve` (AFTER INSERT/UPDATE/DELETE, mỗi dòng) | `chuyen:<chuyen_id>`, `van_phong:<diem_don_id>` (cả giá trị cũ lẫn mới) |
| `trg_tin_hieu_chuyen` → `tg_tin_hieu_chuyen()` | `chuyen_xe` | `chuyen:<id>`, `tuyen:<tuyen_id>` |
| `trg_tin_hieu_don_hang` → `tg_tin_hieu_don_hang()` | `don_hang` | `van_phong:<diem_gui_id>`, `van_phong:<diem_nhan_id>`, `chuyen:<chuyen_id>` |

Tín hiệu **không chứa dữ liệu** (chỉ id chủ đề) nên không cần phân quyền ở đây. Gỡ: `20261212_1100_tin_hieu_thay_doi_realtime.rollback.sql`.

---

### 6.5. `tuyen_pho_bien` *(migration `20261215_1000`, chốt 15/12/2026)*

Thẻ "Tuyến đường phổ biến" trên trang chủ khách hàng, quản lý cấu hình ở trang "Giao diện khách hàng" (`NGHIEP_VU.md` mục 8.7 ý 1f).

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `tuyen_id` | UUID FK → `tuyen` | Tuyến lấy chặng — dùng để biết thẻ còn hợp lệ không (2 khu vực còn trên tuyến, khu vực đi còn văn phòng trên tuyến) |
| `khu_vuc_di_id`, `khu_vuc_den_id` | UUID FK → `khu_vuc` | Chặng của thẻ (có thể là chặng con / chiều ngược của tuyến). CHECK khác nhau; **UNIQUE (đi, đến)**: mỗi chặng 1 thẻ |
| `gia_tu` | NUMERIC(12,0) | > 0, do quản lý nhập (gợi ý = giá gốc của chặng trong bộ giá hiện hành) — chỉ để hiển thị, không dùng tính tiền |
| `gia_goc_gach` | NUMERIC(12,0) NULL | Giá gạch ngang, CHECK > `gia_tu` |
| `anh_public_id` | TEXT | `public_id` ảnh **công khai** trên Cloudinary (delivery `upload`); URL dựng lúc trả về |
| `thu_tu` | INTEGER | Thứ tự hiển thị (nhỏ trước); thẻ mới vào cuối, đổi chỗ thì đánh số lại 1..n |
| `dang_hien` | BOOLEAN | `false` = khách không thấy |
| `ngay_tao` | TIMESTAMPTZ | |

### 6.6. `cau_hinh_he_thong` *(migration `20261215_1100`, chốt 15/12/2026)*

Cấu hình chung do quản lý sửa, dạng khóa → giá trị (mỗi khóa 1 dòng). Khóa nào hợp lệ, kiểm tra giá trị ra sao do backend quy định (`services/cau_hinh_service.py`); thiếu dòng thì dùng giá trị mặc định trong code.

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `khoa` | TEXT PK | Hiện chỉ có `hotline` — hotline **chung** của nhà xe (8–11 chữ số), khác hotline từng văn phòng `diem_don_tra.sdt_lien_he`. Migration tạo sẵn dòng `hotline = 0123459999` (số gán cứng trước đây) |
| `gia_tri` | TEXT | |
| `nguoi_sua_id` | UUID NULL FK → `nguoi_dung` | Quản lý sửa lần cuối (NULL = giá trị tạo sẵn) |
| `thoi_gian_sua` | TIMESTAMPTZ | |

Đọc công khai: `GET /cau-hinh/cong-khai` (không lộ người sửa); quản lý: `GET /quan-ly/cau-hinh`, `PUT /quan-ly/cau-hinh/hotline`.

## 7. Các giá trị tính động — cố ý không lưu thành cột/bảng riêng

Nhất quán với nguyên tắc "tính động qua query, không cache số liệu" — tránh rủi ro lệch với dữ liệu gốc:

| Giá trị | Cách tính |
|---|---|
| Vị trí suy luận theo lịch trình của 1 xe gốc (mục 3.3) | Tính theo `chuyen_xe.xe_id` (**không phải** `xe_thuc_te_id`) — nếu chưa có `chuyen_xe` nào kết thúc trước thời điểm xét → `xe.diem_goc_id`. Ngược lại → điểm cuối cùng theo hướng thực sự chạy của `chuyen_xe` gần nhất (theo `gio_khoi_hanh`) có `xe_id` khớp, kết thúc trước thời điểm xét — **`thu_tu` lớn nhất nếu `chieu = xuoi`, `thu_tu` nhỏ nhất nếu `chieu = nguoc`** (luôn `loai = 'van_phong'` ở cả 2 trường hợp, vì 2 đầu tuyến bắt buộc là văn phòng). Dùng để kiểm tra tính liên tục khi **gán xe** cho chuyến (UC-44) — **không đổi** dù chuyến đang chạy bằng xe thực tế khác. Chỉ tính được cho chuyến đã có `xe_id` — chuyến `xe_id IS NULL` (chưa gán xe, mục 3.5 `NGHIEP_VU.md`) chưa có vị trí nào để suy luận |
| Phương tiện vật lý thực sự chạy 1 chuyến cụ thể (mục 3.3) | `COALESCE(chuyen_xe.xe_thuc_te_id, chuyen_xe.xe_id)` — dùng để hiển thị biển số cho khách và theo dõi vị trí vật lý thật. Kết quả `NULL` = chuyến chưa gán xe, hệ thống hiển thị tên `loai_xe` thay vì biển số |
| "Chuyến của tôi" của 1 phụ xe (mục 3.2) | `chuyen_xe` có `xe_id` khớp 1 dòng `xe_nhan_su(nhan_su_van_hanh_id = X, trang_thai = 'dang_hoat_dong')` tại thời điểm truy vấn — chuyến `xe_id IS NULL` chưa thuộc về phụ xe nào |
| Ghế còn trống cho 1 đoạn `[don, tra)` (mục 6) | Không tồn tại `ve` nào cùng `(chuyen_id, so_ghe)`, trạng thái `giu_cho`/`da_thanh_toan`, có khoảng `[thu_tu(diem_don), thu_tu(diem_tra))` giao với đoạn đang xét — **`thu_tu` dùng ở đây là `thu_tu` hiệu lực theo `chieu` của chuyến** (đảo dấu nếu `chieu = nguoc`, mục 2.4) — dùng `chuyen_xe.loai_xe_id.so_do_ghe` để biết tổng số ghế, không cần `xe_id` đã gán hay chưa |
| Số lần vi phạm no-show của 1 khách hàng (mục 9) | Đếm `ve` của khách có `trang_thai = 'khong_den'` — nhóm theo `khach_hang_id`, lọc theo khoảng thời gian gần nhất (không còn cần xét `het_han`, vì "thanh toán tại quầy" không có `het_han` do hết hạn nữa, mục 3.4/6 `NGHIEP_VU.md`) |
| Tỷ lệ lấp đầy ghế của 1 chuyến (mục 8.6 điểm 2) | `COUNT(ve active)` / tổng số ghế trong `loai_xe.so_do_ghe` của `chuyen_xe.loai_xe_id` — chỉ để thống kê, **không** dùng để hủy chuyến |
| Giá vé thực tế của 1 chuyến cho 1 cặp điểm (mục 2.5, mục 3.1 file này) | `gia_ve.gia_goc` của bộ giá áp dụng cho ngày khởi hành của chuyến `× chuyen_xe.he_so_gia` (hệ số chốt lúc sinh chuyến từ lịch chạy, mục 3.5 `NGHIEP_VU.md`) — nhân lúc truy vấn, **không lưu thành cột riêng** cho từng tổ hợp (tuyến × cặp điểm × loại xe), tránh bùng nổ số dòng cần nhập tay khi có nhiều loại xe. Tính được **ngay từ khi chuyến được sinh ra**, không cần đợi gán `xe_id` |
| Còn được tự hủy giữ chỗ hay không (mục 7/8.1/9 `NGHIEP_VU.md`) | `now() < (chuyen_xe.gio_khoi_hanh + tuyen_diem_don_tra.thoi_gian_du_kien_phut của diem_don_id − X phút cấu hình)` — mốc này **chỉ dùng cho tự hủy**; no-show không tính theo giờ mà do phụ xe xác nhận khi rời điểm (`NGHIEP_VU.md` mục 8.2 điểm 6); qua mốc này API hủy trả lỗi, không xóa/sửa DB |
| Hoàn tiền tự động qua cổng hay do kế toán xử lý thủ công (mục 7 `NGHIEP_VU.md`, UC-19/41) | `ve.ma_giao_dich_cong_thanh_toan IS NOT NULL` → gọi API hoàn tiền của VNPay (kèm `gio_thanh_toan` làm ngày giao dịch gốc) — thành công thì tạo `lich_su_hoan_tien` với `trang_thai = 'da_hoan_tu_dong'` luôn. `NULL` (trả tiền mặt), hoặc API hoàn tiền gọi thất bại → tạo `lich_su_hoan_tien` với `trang_thai = 'cho_xu_ly'`, chờ `ke_toan` xử lý (UC-22) |
| Danh sách hoàn tiền đang chờ `ke_toan` xử lý (mục 8.8 `NGHIEP_VU.md`) | `lich_su_hoan_tien` có `trang_thai = 'cho_xu_ly'` — phạm vi **toàn hệ thống**, không lọc theo văn phòng (vì `ke_toan` không gắn văn phòng nào, mục 2) |

---

## 8. Sơ đồ quan hệ (dạng liệt kê)

```
nguoi_dung 1──1 ho_so_khach_hang     (vai_tro = khach_hang)
nguoi_dung 1──1 ho_so_can_bo_diem    (vai_tro = nhan_vien_quay_ve | nhan_vien_gui_hang)
nguoi_dung N──N tuyen                 (qua dieu_do_vien_tuyen, vai_tro = dieu_do_vien)
nguoi_dung 0──1 nhan_su_van_hanh     (vai_tro = phu_xe — chiều ngược lại nullable)
ho_so_can_bo_diem N──1 diem_don_tra  (van_phong_id)

nhan_su_van_hanh 1──N giay_to_nhan_su
nhan_su_van_hanh 1──N xe_nhan_su
xe 1──N xe_nhan_su

khu_vuc 1──N diem_don_tra
tuyen 1──N tuyen_diem_don_tra N──1 diem_don_tra
khu_vuc 1──N gia_ve (diem_di_id), khu_vuc 1──N gia_ve (diem_den_id)
tuyen 1──N bo_gia_ve
bo_gia_ve 1──N gia_ve (mỗi bộ có giá của mọi chặng của tuyến)

diem_don_tra 1──1 xe (diem_goc_id)
tuyen 0──N xe
loai_xe 1──N xe

xe 0──N chuyen_xe        (xe_id — xe gốc, nullable tới khi gán xe)
xe 0──N chuyen_xe        (xe_thuc_te_id — xe chạy thay, nullable)
loai_xe 1──N chuyen_xe   (loai_xe_id — loại xe cam kết)
tuyen 1──N chuyen_xe
tuyen 1──N lich_chay_dinh_ky
loai_xe 1──N lich_chay_dinh_ky
lich_chay_dinh_ky 0──N chuyen_xe
chuyen_xe 1──N lich_su_diem_dung_chuyen N──1 diem_don_tra

chuyen_xe 1──N ve
diem_don_tra 1──N ve (diem_don_id), diem_don_tra 1──N ve (diem_tra_id)
nguoi_dung(khach_hang) 0──N ve

ve 1──1 lich_su_hoan_tien
nguoi_dung 0──N lich_su_hoan_tien (nhan_vien_xu_ly_id, dang_chuyen_khoan_boi, tai_khoan_nhap_boi)
lich_su_hoan_tien 1──N cuoc_goi_hoan_tien N──1 nguoi_dung (nguoi_id — kế toán gọi)

tuyen 1──N don_hang        (tuyen_id — chọn lúc nhận hàng)
chuyen_xe 0──N don_hang    (chuyen_id — nullable, chỉ gán lúc phụ xe chọn xếp lên xe, mục 10.2)
diem_don_tra 1──N don_hang (diem_gui_id), diem_don_tra 1──N don_hang (diem_nhan_id)
loai_hang 1──N don_hang
nguoi_dung 1──N don_hang (nhan_vien_gui_id)
don_hang 1──N khieu_nai_don_hang      (biên bản khiếu nại; nguoi_dung 0──N khieu_nai_don_hang qua nhan_vien_lap_id, ke_toan_chi_id, dang_chuyen_khoan_boi)
don_hang 1──N lich_su_khieu_nai_don

tuyen 1──N tuyen_pho_bien             (thẻ tuyến phổ biến trên trang chủ khách hàng)
khu_vuc 1──N tuyen_pho_bien (khu_vuc_di_id), khu_vuc 1──N tuyen_pho_bien (khu_vuc_den_id)
nguoi_dung(quan_ly) 0──N cau_hinh_he_thong (nguoi_sua_id)

nguoi_dung 1──N thong_bao
ve 0──N thong_bao
nguoi_dung(quan_ly) 1──N nhat_ky_admin
nguoi_dung(quan_ly_nhan_su) 1──N nhat_ky_quan_ly_nhan_su
```

---

## 9. Bổ sung cần làm rõ với nhóm trước khi migrate thật

- **Câu lệnh `CREATE EXTENSION "pgcrypto"`** cần chạy trong migration đầu tiên để có hàm `gen_random_uuid()`.
- Index nên đánh thêm: `ve(chuyen_id, so_ghe)` (mục 4 — bắt buộc vì bị `SELECT ... FOR UPDATE` quét thường xuyên, khác `don_hang` vốn không còn cơ chế khóa dòng tương tự từ khi bỏ chống quá tải tự động, mục 10.2), `don_hang(tuyen_id) WHERE chuyen_id IS NULL` (danh sách đơn chờ chất lên xe theo tuyến, UC-26, mục 10.2), `chuyen_xe(xe_id, gio_khoi_hanh)` (dùng cho truy vấn vị trí xe, mục 7), `chuyen_xe(xe_id) WHERE xe_thuc_te_id IS NOT NULL` (dùng để liệt kê nhanh mọi chuyến đang chạy thay của 1 xe gốc, UC-20), `chuyen_xe(xe_id) WHERE xe_id IS NULL` (danh sách "chuyến cần gán xe", UC-44, mục 3.5), `ho_so_can_bo_diem(van_phong_id)` (điều độ viên/nhân viên quầy vé lọc theo phạm vi mình phụ trách gần như mọi truy vấn).
- **Sinh `chuyen_xe` từ `lich_chay_dinh_ky` là thao tác thủ công của `quan_ly`** (`NGHIEP_VU.md` mục 3.5, UC-47) — không có job định kỳ (đã bỏ; `jobs/` chỉ còn các job quét theo thời gian của UC-19/44/25 và quét hết hạn giữ chỗ; không có job no-show). Cần logic tránh sinh trùng theo (lịch, ngày) và ghép múi giờ VN tường minh (xem mục 3.5 file này).
- **Bảng `thong_bao`** là đề xuất bổ sung của tôi (giống bản v1) — xác nhận lại có cần hay chấp nhận mất thông báo khi khách offline trước khi đưa vào migration chính thức.
- **Cơ chế "đặt cọc" cho lô nhiều vé** (`NGHIEP_VU.md` mục 3.4): khi lô >600.000đ chưa đủ số vé `la_ve_dat_coc` được thanh toán trong 5 phút, toàn bộ lô (cùng `ma_dat_cho`) phải chuyển `het_han` — đây là logic Service quét theo `ma_dat_cho`, không có constraint DB nào diễn tả trực tiếp được, cần test kỹ ở tầng integration test.
- **Cơ chế "hoãn" chuyến (`chuyen_xe.dang_hoan`) + ngưỡng cảnh báo 6 tiếng** (`NGHIEP_VU.md` mục 3.3): việc bật/tắt `dang_hoan` (không dời `gio_khoi_hanh`, lý do lưu ở `ly_do_hoan`), và mở quyền hủy-hoàn-100% cho vé `da_thanh_toan` (UC-41) đều là logic Service, không phải constraint DB — đặc biệt lưu ý chuyến **không bao giờ** được phép tự động chuyển `da_huy` chỉ vì hết xe thay thế, kể cả khi vượt ngưỡng cảnh báo. Có **2 đường bật cờ `dang_hoan`** cần cài đặt riêng: điều độ viên bật thủ công (UC-20, xe đã gán rồi hỏng) và job định kỳ tự bật (UC-44 ⏱, chưa từng gán được xe mà đã tới `gio_khoi_hanh`) — job UC-44 nên gộp chung vào đúng `jobs/quet_het_han.py` (`ARCHITECTURE.md` mục 5), quét `chuyen_xe` có `xe_id IS NULL AND gio_khoi_hanh <= now() AND trang_thai = 'chua_khoi_hanh'`.
- **Xử lý sự cố giữa đường theo `chuyen_xe.loai_su_co`** (`NGHIEP_VU.md` mục 3.3/4/7, UC-19, chốt lại 07/12/2026): phụ xe chỉ báo khi xe không tự đi tiếp được (sự cố nhỏ: "Báo trễ", không đổi trạng thái); **không có ngưỡng nào tự động đổi trạng thái hay hoàn tiền**. `loi_nha_xe`: từ khi xe dừng (`gio_bat_dau_su_co`) đủ **2 tiếng**, khách (chưa lên xe hoặc đang trên xe) được hủy vé nhận hoàn 100% — vé `da_huy` + `lich_su_hoan_tien` `loi_nha_xe_giua_duong`; chưa đủ 2 tiếng khách tự xuống thì `da_xuong_xe`, không hoàn; khách chờ tiếp không hoàn. `loi_khach_quan`: không hoàn, khách tự xuống `da_xuong_xe`; điều độ viên xác nhận không thể tiếp tục → chuyến `da_huy` + `quay_ve_tu_luc`, hoàn 100% vé chưa tới nơi ngay (`bat_kha_khang_khong_hoan_thanh`), vé chưa lên → `da_huy`, vé đang trên xe giữ `da_len_xe` tới khi phụ xe trả về điểm đã lên (→ `da_huy`), đơn đang trên xe trả về văn phòng gửi → `cho_van_chuyen`, `chuyen_id = NULL`; phụ xe xác nhận `quay_ve_xong_luc` khi hết khách / hàng. Không đổi nguyên nhân sự cố được nữa khi đã có vé được hoàn vì sự cố. Mỗi sự cố chỉ điều xe thay 1 lần (`gio_dieu_xe_thay`).
- **Chuyển khoản thủ công của `ke_toan` (UC-22) chỉ ghi nhận kết quả, không tích hợp ngân hàng**: hệ thống không có API/webhook nào với ngân hàng cho bước này (khác VNPay dùng cho thanh toán/hoàn tự động). Trình tự (chốt 14/12/2026): kế toán **lưu trước** `so_tai_khoan_nhan`/`ten_ngan_hang_nhan`/`ten_chu_tai_khoan_nhan` khi khách đọc qua điện thoại (`tai_khoan_nhap_boi/_luc`) → bấm "Bắt đầu chuyển khoản" (`dang_chuyen_khoan_boi/_luc`, chặn kế toán khác) → tự chuyển khoản ngoài hệ thống → nhập mã giao dịch và đánh dấu `trang_thai = 'da_hoan_chuyen_khoan_thu_cong'` — chỉ để lưu vết đối soát, hệ thống không tự động xác minh các thông tin này đúng hay không.
- **Phân quyền đọc `lich_su_hoan_tien`**: các cột `so_tai_khoan_nhan`/`ten_ngan_hang_nhan`/`ten_chu_tai_khoan_nhan` là dữ liệu nhạy cảm — chỉ `ke_toan`/`quan_ly` đọc được, các vai trò khác (kể cả nhân viên quầy vé tra cứu tình trạng hoàn tiền, mục 8.4 `NGHIEP_VU.md`) chỉ thấy `trang_thai`/`thoi_gian_hoan_xong`, không thấy thông tin tài khoản.
- **Phân quyền đọc hồ sơ nhân sự**: `nhan_su_van_hanh.so_cccd`, `ngay_sinh` và `giay_to_nhan_su` (số giấy tờ, ảnh) là dữ liệu nhạy cảm — chỉ `quan_ly_nhan_su`/`quan_ly` đọc được; ảnh phát qua URL có chữ ký, không lưu URL cố định.
- **Ngưỡng cảnh báo giấy tờ (mặc định 30 ngày, UC-49)**: hệ thống chưa có bảng cấu hình tham số, tạm để hằng số trong `backend/app/config.py`.
- **Cho nghỉ việc (UC-51) chạy trong 1 transaction**: đặt `nhan_su_van_hanh.trang_thai`, khóa `nguoi_dung.dang_hoat_dong` (nếu là phụ xe), chuyển `xe_nhan_su.trang_thai` sang `tam_nghi`, ghi `nhat_ky_quan_ly_nhan_su` — cả 4 cùng thành công hoặc không làm gì. Nhật ký chỉ `INSERT`, không có `UPDATE`/`DELETE`.
- **Seed tài khoản `quan_ly` gốc**: migration khởi tạo phải insert đúng 1 dòng `nguoi_dung` với `vai_tro = 'quan_ly'`, `la_tai_khoan_goc = true` — kèm partial unique index (mục 1.1) để không ai (kể cả bug ở tầng Service) vô tình tạo thêm dòng `true` thứ 2. Phân quyền tạo/khóa `quan_ly`/`quan_ly_nhan_su` (UC-36/37 `NGHIEP_VU.md`) kiểm tra hoàn toàn ở Service dựa trên cột này, không có `CHECK` constraint nào diễn tả được logic "chỉ actor X mới thao tác được vai trò Y".

---

## 10. Mã hiển thị tự sinh (`ma`)

### 10.1. Khu vực, điểm đón/trả, tuyến, loại xe, chuyến, vé

Áp dụng cho 6 mã: `khu_vuc.ma`, `diem_don_tra.ma`, `tuyen.ma`, `loai_xe.ma`, `chuyen_xe.ma` và `ve.ma_ve` — quy tắc nghiệp vụ ở `NGHIEP_VU.md` mục 3.6. Mã được **hàm Python dựng lúc `INSERT`** (migration `20261008_1100_ma_tu_sinh_bang_ham_python.sql` đã gỡ các trigger sinh mã trước đây):

- `app/utils/ma_tu_sinh.py`: các hàm thuần `ma_khu_vuc`, `ma_tuyen`, `ma_loai_xe`, `ma_diem_don_tra`, `ma_chuyen`, `ma_ve` — unit test được (`tests/unit/test_ma_tu_sinh.py`). Số đệm 0 bằng định dạng Python nên **không cắt** khi số dài hơn độ rộng (`KV1000`, `VE1000000`).
- `app/repositories/ma_repository.py`: lấy số thứ tự **trong giao dịch của lệnh INSERT** — sequence của Postgres cho khu vực/tuyến/loại xe/vé (không trùng, không tái dùng kể cả khi nhiều người thêm cùng lúc), `UPDATE khu_vuc SET so_diem_da_cap = so_diem_da_cap + 1 ... RETURNING` cho điểm đón/trả.
- Mỗi repository tạo bản ghi (`dia_diem_repository`, `xe_repository`, `chuyen_xe_repository`, `ve_lock_repository`) tự điền cột mã. **Cột mã là `NOT NULL UNIQUE` nên INSERT nào quên điền sẽ báo lỗi ngay**, không sinh mã sai.

| Bảng | Dạng mã | Nguồn số / thành phần |
|---|---|---|
| `khu_vuc` | `KV001` | sequence `seq_ma_khu_vuc` (toàn cục) |
| `tuyen` | `T001` | sequence `seq_ma_tuyen` |
| `loai_xe` | `LX001` | sequence `seq_ma_loai_xe` |
| `diem_don_tra` | `KV001-DT001` | bộ đếm `khu_vuc.so_diem_da_cap`; `UPDATE ... RETURNING` **khóa dòng khu vực** nên 2 người cùng thêm điểm vào 1 khu vực được xếp hàng, không trùng số. Khu vực không tồn tại → lỗi FK (23503) |
| `chuyen_xe` | `T001-LX001-261008-0800-DI` | `tuyen.ma` + `loai_xe.ma` + `YYMMDD-HHMM` theo giờ Việt Nam của `gio_khoi_hanh` + `DI` (xuoi) / `VE` (nguoc); gồm cả loại xe vì cùng tuyến/chiều/giờ vẫn có thể có 2 chuyến khác loại xe |
| `ve` | `VE000001` | sequence `ve_ma_seq` |

- Trigger `BEFORE UPDATE` (`giu_nguyen_ma`, `giu_ma_ve`) đặt lại mã cũ — **mã không sửa được** dù truyền vào (áp dụng cho `khu_vuc`, `diem_don_tra`, `tuyen`, `loai_xe`, `ve`). Đây là ràng buộc dữ liệu, giữ ở DB làm lưới an toàn.
- **Riêng `chuyen_xe`** không có trigger giữ mã: khi quản lý sửa giờ (UC-48), `chuyen_xe_repository.sua_gio_chuyen` tự dựng lại mã theo giờ mới và `UPDATE` giờ cùng mã trong một lệnh. Đường điều độ viên dời giờ lúc `dang_hoan` không động tới cột `ma` nên mã giữ nguyên (chuyến khi đó đã có khách).
- Trigger `BEFORE UPDATE` (`chan_doi_khu_vuc_diem`) chặn đổi `diem_don_tra.khu_vuc_id` (lỗi 23514).
- Số thứ tự sequence/`so_diem_da_cap` **không lùi** khi xóa bản ghi → mã đã cấp không tái sử dụng.
- Migration `20260930_1000` đã điền mã cho dữ liệu có sẵn trước (khu vực theo tỉnh + tên; điểm theo tên trong từng khu vực; tuyến theo `ngay_tao`; loại xe theo tên), đặt lại sequence/bộ đếm, rồi mới `SET NOT NULL` + `UNIQUE`; migration `20261008_1000` đánh số bù `ma_ve` cho vé cũ.
- Mã chuyến có `UNIQUE`: sau khi sửa giờ, mã mới không thể trùng chuyến khác vì Service đã chặn trùng (loại xe, ngày, giờ) trước khi ghi; `UNIQUE` chỉ còn là lưới an toàn cuối.

### 10.2. Mã nhân viên (`nguoi_dung.ma`, `nhan_su_van_hanh.ma`)

Quy tắc nghiệp vụ ở `NGHIEP_VU.md` mục 2. Migration `20261105_0900_ma_nhan_vien.sql`. Khác 6 mã ở mục 10.1 ở chỗ **mã dựng từ tiền tố vai trò** và **cột cho phép trống**.

| Tiền tố | Ai | Cột | Sequence |
|---|---|---|---|
| `TX` | Tài xế (hồ sơ, không có tài khoản) | `nhan_su_van_hanh.ma` | `seq_ma_tai_xe` |
| `PX` | Phụ xe | `nguoi_dung.ma` (hồ sơ dùng lại, không có mã riêng) | `seq_ma_phu_xe` |
| `QV` | Nhân viên quầy vé | `nguoi_dung.ma` | `seq_ma_quay_ve` |
| `GH` | Nhân viên gửi hàng | `nguoi_dung.ma` | `seq_ma_gui_hang` |
| `DDV` | Điều độ viên | `nguoi_dung.ma` | `seq_ma_dieu_do_vien` |
| `KT` | Kế toán | `nguoi_dung.ma` | `seq_ma_ke_toan` |
| `NS` | Quản lý nhân sự | `nguoi_dung.ma` | `seq_ma_quan_ly_nhan_su` |
| `QL` | Quản lý (tài khoản gốc cố định `QL0000`, không dùng sequence; các quản lý khác từ `QL0001`) | `nguoi_dung.ma` | `seq_ma_quan_ly` (bắt đầu từ 1) |

Khách hàng **không có mã**. Dạng mã `<tiền tố><số 4 chữ số>` (`PX0001`, `DDV0012`); quá 9999 thì số dài ra, không cắt.

- **Sinh mã:** `app/utils/ma_tu_sinh.py` (`TIEN_TO_NHAN_VIEN`, `MA_QUAN_LY_GOC`, `ma_nhan_vien(vai_tro, so)`) và `app/repositories/ma_repository.py` (`cap_ma_nhan_vien(cur, vai_tro)`). Mã được cấp **trong cùng transaction với lệnh `INSERT`**: `tai_khoan_can_bo_repository.tao_tai_khoan` (UC-36) và `nhan_su_van_hanh_repository.tao_ho_so` (UC-49, chỉ tài xế). Vai trò không có mã (khách hàng...) bị từ chối **trước khi lấy số** nên không làm hao sequence.
- **Cột cho phép NULL** (khác 6 mã trên là `NOT NULL`): khách hàng không có mã; hồ sơ phụ xe không có mã riêng; các script seed demo chèn thẳng `nguoi_dung` (không đi qua UC-36) không điền mã. **Không có `CHECK` bắt buộc cán bộ phải có mã** — đường tạo cán bộ trên môi trường thật chỉ có UC-36 (và tài khoản gốc seed trong migration) và cả hai đều tự điền mã.
- **Ràng buộc:** `UNIQUE` một phần (`nguoi_dung_ma_duy_nhat`, `nhan_su_van_hanh_ma_duy_nhat`, bỏ qua dòng trống); `nguoi_dung_ma_hop_le` (khách hàng phải trống; có mã thì đúng tiền tố của `vai_tro`, `^<TIỀN TỐ>[0-9]{4,}$`); `nguoi_dung_ql0000_chi_cho_tai_khoan_goc`; `nhan_su_van_hanh_ma_hop_le` (chỉ `chuc_danh = 'tai_xe'`, `^TX[0-9]{4,}$`).
- **Mã không sửa được:** trigger `BEFORE UPDATE` `giu_ma_nhan_vien()` chỉ giữ mã khi mã **đã có** (khác `giu_nguyen_ma()` luôn ghi đè): tài khoản chưa có mã vẫn điền bù được, đã có mã thì không đổi được.
- **Dữ liệu cũ:** migration điền mã trước, tạo trigger sau; quản lý gốc `QL0000`, cán bộ còn lại theo `(ngay_tao, id)` trong từng vai trò, tài xế theo `(ngay_vao_lam, id)` (hồ sơ không có `ngay_tao`); rồi đặt lại sequence cho khớp.
- **Số không tái sử dụng**, có thể có chỗ trống (transaction hỏng sau khi lấy số) — giống các mã khác. Giữ nguyên khi khóa tài khoản hay cho nghỉ việc.
- **Hiển thị:** API trả `ma` ở danh sách / chi tiết tài khoản cán bộ, hồ sơ nhân sự (tài xế: mã hồ sơ; phụ xe: mã tài khoản liên kết qua `COALESCE`) và ô chọn tài khoản phụ xe; tìm kiếm được theo mã.
- **Lưu ý bảo trì:** thêm vai trò mới vào `nguoi_dung.vai_tro` thì phải thêm tiền tố / sequence và sửa `CHECK nguoi_dung_ma_hop_le` (nhánh `ELSE false` hiện từ chối mọi `INSERT` của vai trò chưa khai báo).
