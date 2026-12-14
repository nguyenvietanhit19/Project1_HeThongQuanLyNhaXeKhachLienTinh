# Hướng dẫn chia việc & làm việc nhóm (CONTRIBUTING)

Tài liệu này mô tả cách nhóm 5 người chia việc code cho nhau sao cho **chuyên nghiệp**, **mỗi người chỉ cần hiểu sâu đúng phần nghiệp vụ của mình**, và **ít xung đột nhất có thể trong phạm vi cho phép** — đọc trước khi bắt đầu code, cùng với các tài liệu nghiệp vụ/kỹ thuật liệt kê ở `README.md`.

> **Cập nhật 15/12/2026 theo code thật:** mục 2 (ai làm phần nào), 4 (cấu trúc file), 5.2 (job), 5.6 (hàm dùng chung) và 8 (migration) đã sửa theo đúng code đang chạy. Các mục còn lại là **nguyên tắc làm việc** nhóm đặt ra lúc đầu, vẫn áp dụng. Danh sách file đầy đủ: `ARCHITECTURE.md` mục 3.

---

## 1. Nguyên tắc chia việc: theo vai trò (role/nghiệp vụ)

Nhóm đã cân nhắc 2 cách:

1. **Chia theo domain (dọc theo bảng dữ liệu)** — 1 người sở hữu trọn 1 nhóm bảng (VD "tuyến/chuyến" thuộc 1 người, bất kể phục vụ vai trò nào). Ưu điểm: gần như zero conflict kỹ thuật. Nhược điểm đã gặp phải khi thử: 1 người phải làm nhiều giao diện khác phong cách hẳn nhau (khách hàng, quản lý, điều độ viên...), và phải hiểu nghiệp vụ của nhiều vai trò cùng lúc — khó cho người chưa nắm hết `NGHIEP_VU.md`.
2. **Chia theo vai trò (actor thật trong `UML_DIAGRAMS.md`)** — 1 người = 1-2 vai trò trọn vẹn, đúng như `NGHIEP_VU.md` mục 8 đã chia sẵn theo từng vai trò (8.1 Khách hàng, 8.2 Phụ xe, 8.6 Điều độ viên...). Mỗi người chỉ cần đọc kỹ đúng 1-2 mục 8.x liên quan tới mình, không phải hiểu toàn bộ nghiệp vụ hệ thống. **Chọn cách này.**

**Đánh đổi cần biết trước** (không né tránh): vài bảng dữ liệu (`ve`, `chuyen_xe`) bị nhiều vai trò khác nhau cùng cần đọc/sửa ở các giai đoạn khác nhau trong vòng đời của nó — VD Khách hàng đặt vé, Phụ xe xác nhận lên xe, Điều độ viên xử lý sự cố đều chạm `ve`/`chuyen_xe`. Cách xử lý: **đúng 1 người sở hữu file thật của bảng đó, người khác chỉ được gọi hàm có sẵn, không tự viết SQL/logic riêng** — chi tiết ở mục 5. Đây là phần quan trọng nhất tài liệu, đọc kỹ trước khi code bất kỳ chỗ nào đụng tới 2 bảng này.

---

## 2. 5 người & vai trò phụ trách

Phân công thực tế (theo các nhánh `feature/<tên>-...` đã merge):

| # | Người | Phần phụ trách | UC chính |
|---|---|---|---|
| **1** | **Vanh** (trưởng nhóm) | Đăng ký / đăng nhập, toàn bộ **Quản lý** (danh mục, lịch chạy, giá vé, chuyến, thống kê, giao diện khách hàng), **Khách hàng** (trang chủ, tra cứu, đặt vé, VNPay), **Điều độ viên** (phân công theo tuyến, sự cố, xe chạy thay), **Kế toán**; khung dự án, real-time | 01–05, 08, 18–20, 22, 29–35, 39, 41, 44, 47, 48, 53 |
| **2** | **Sơn** | **Nhân viên quầy vé** (bán vé, in vé, hủy hoàn ở quầy, thống kê quầy); bản đầu của gán xe UC-44 | 09, 11, 41 (quầy), 39 (quầy) |
| **3** | **Dũng** | **Phụ xe** (giao diện di động: lên / xuống xe, hành trình, chất / dỡ hàng, báo sự cố, chiều ngược) | 12, 13, 15, 17, 26, 27, 39 (phụ xe) |
| **4** | **Nghĩa** | **Quản lý nhân sự** (hồ sơ, giấy tờ, ảnh Cloudinary, cho nghỉ việc, nhật ký, đổi văn phòng), tài khoản cán bộ | 36, 37, 49, 51, 52 |
| **5** | **Trinh** | **Nhân viên gửi hàng** (nhận, giao, hàng tồn, hủy đơn, khiếu nại); bản đầu của hoàn tiền kế toán | 23, 24, 25, 54, 39 (gửi hàng) |

Số UC theo `NGHIEP_VU.md` mục 11 (40 use case đang dùng; UC-28 đã bỏ 12/12/2026, UC-54 hủy đơn gửi hàng thêm sau). Nhiều phần do trưởng nhóm sửa / làm tiếp sau khi thành viên bàn giao — xem `LICH_SU_THAY_DOI.md`.

### Chi tiết backend/frontend từng phần

**1 — Vanh**
- Backend: `nguoi_dung_repository`, `mat_khau_service`, `email_service`, `auth_middleware`, `dia_diem_*`, `gia_ve_*`, `lich_chay_*`, `chuyen_service`, `xe_*`, `bien_che_*`, `thong_ke_quan_ly_*`, `cau_hinh_*`, `tuyen_pho_bien_*`; `tim_kiem_chuyen_*`, `ve_lock_repository`, `dat_ve_service`, `thanh_toan_service`, `vnpay_service`, `cong_thanh_toan_gia_service`; `dieu_do_*`, `phan_cong_dieu_do_*`, `su_co_giua_duong_*`, `xe_ve_goc_service`, `nhat_ky_dieu_do_*`; `ke_toan_hoan_tien_*`; `websocket_manager`, `cap_nhat_truc_tiep_service`. Routes: `auth.py`, `quan_ly.py`, `cau_hinh.py`, `tuyen_pho_bien.py`, `chuyen.py`, `ve.py`, `thanh_toan.py`, `dieu_do.py`, `phan_cong_dieu_do.py`, `nhat_ky_dieu_do.py`, `ke_toan.py`, `websocket.py`.
- Frontend: `frontend/index.html`, `frontend/khach-hang/`, `frontend/nhan-vien/dang-nhap.html`, `nhan-vien/quan-ly/`, `nhan-vien/dieu-do/`, `nhan-vien/ke-toan/`, `frontend/shared/`.

**2 — Sơn**
- Backend: `quay_ve_service`, `quay_ve_repository`, `thong_ke_quay_*`, route `quay_ve.py`.
- Frontend: `frontend/nhan-vien/quay-ve/`.

**3 — Dũng**
- Backend: route `phu_xe.py`, `phu_xe_chi_tiet_service`, `ve_service` (lên / xuống xe), `khong_den_service`, `di_chuyen_service` — gọi `chuyen_xe_service` (hành trình, sự cố) và `gui_hang_service` (chất / dỡ hàng).
- Frontend: `frontend/nhan-vien/phu-xe/` (giao diện di động).

**4 — Nghĩa**
- Backend: `ho_so_nhan_su_service`, `nhan_su_van_hanh_repository`, `giay_to_nhan_su_repository`, `luu_tru_anh_service`, `tai_khoan_can_bo_*`, `tong_quan_nhan_su_*`, `nhat_ky_service`, `nhat_ky_doc_repository`, `nhat_ky_quan_ly_nhan_su_repository`, `nhat_ky_admin_repository`, job `canh_bao_giay_to.py`. Routes: `nhan_su.py`, `tai_khoan_can_bo.py`, `nhat_ky.py`.
- Frontend: `frontend/nhan-vien/quan-li-nhan-su/`.

**5 — Trinh**
- Backend: `don_hang_repository`, `gui_hang_service`, `theo_doi_don_service`, `khieu_nai_*`, job `quet_hang_ton.py`. Routes: `gui_hang.py`, `khieu_nai.py`.
- Frontend: `frontend/nhan-vien/gui-hang/`, trang khách `khach-hang/tra-cuu-don.html`.

---

## 3. Sơ đồ phụ thuộc giữa 5 người — đọc kỹ trước khi bắt đầu

```
1 (auth, danh mục Quản lý) ──── nền tảng bắt buộc cho MỌI người, không phụ thuộc ai
   │
   ├──> 2 cần 1: đăng nhập, đọc gia_ve/loai_xe (tính giá, sơ đồ ghế),
   │           đọc tuyen_diem_don_tra (thu_tu — dùng cho thuật toán chống trùng ghế)
   ├──> 3 cần 1: đăng nhập
   ├──> 4 cần 1: đăng nhập, đọc xe/loai_xe (điều kiện gán xe), đọc tuyen_diem_don_tra (vị trí xe)
   └──> 5 cần 1: đăng nhập

2 (ve_lock, ve_repository) ──── bị 3 và 4 gọi vào
   │
   ├──> 3 GỌI 2: xác nhận lên/xuống xe (UC-12/13) — đổi ve.trang_thai
   └──> 4 GỌI 2: khi 1 chuyến bị hủy do sự cố khách quan (UC-19), cần tìm các vé
               đã trả tiền bị ảnh hưởng để chuyển hoàn tiền — 4 ĐỌC dữ liệu vé qua
               hàm của 2, không tự truy vấn bảng ve

4 (chuyen_xe_service) ──── bị 3 gọi vào, và tự gọi ngược lại 2 + 5
   │
   ├──> 3 GỌI 4: xác nhận xuất phát/tới điểm/báo sự cố (UC-15, UC-17) —
   │           đổi chuyen_xe.trang_thai, 3 không tự viết SQL cho việc này
   └──> 4 GỌI 5: khi chuyến bị hủy do sự cố khách quan (UC-19), gọi
               lich_su_hoan_tien_repository.tao_hoan_tien() cho từng vé bị ảnh hưởng
               (5 chỉ tạo bản ghi hoàn tiền, không biết gì về xử lý sự cố)

2 (ve_repository) ──── bị 5 gọi vào khi khách hủy vé nhận hoàn
   │
   └──> 5 GỌI 2: khi khách hủy vé nhận hoàn (UC-41, do 2 tự xử lý là chính —
               xem ghi chú dưới) cần đổi ve.trang_thai = 'da_huy'

3 (phu_xe.py) ──── GỌI 5: xác nhận chất/dỡ hàng (UC-26/27) — nút bấm nằm trên
               màn hình 3 sở hữu (chuyen-dang-chay.html) nhưng gọi API của 5
```

**Ghi chú UC-41**: đây là UC do Khách hàng/Quầy vé (người 2) chủ động thực hiện (mục 11 `NGHIEP_VU.md`), nên phần lớn logic (đổi `ve.trang_thai`, gọi tạo hoàn tiền) nằm gọn trong code của người 2 — người 2 tự gọi tạo khoản hoàn (`lich_su_hoan_tien_repository`), không cần người 5 chủ động làm gì. Chỉ UC-19 (tự động, do sự cố khách quan — người 4 xác nhận) mới thực sự là người 4 chủ động gọi sang người 2 và người 5.

### Tóm tắt: ai phải xong trước, ai chỉ cần gọi hàm

| Người | Người khác phụ thuộc vào mình | Mình gọi vào người nào |
|---|---|---|
| 1 | 2, 3, 4, 5 đều cần đăng nhập; 2 và 4 còn cần đọc dữ liệu tuyến/xe/giá | Không gọi ai |
| 2 | 3 (đổi trạng thái vé), 4 (đọc vé bị ảnh hưởng), 5 (không — 5 không gọi 2) | Gọi 1 (auth, dữ liệu), gọi 5 (tạo hoàn tiền khi UC-41) |
| 3 | Không ai phụ thuộc 3 | Gọi 1 (auth), gọi 2, gọi 4, gọi 5 |
| 4 | 3 (đổi trạng thái chuyến) | Gọi 1 (auth, dữ liệu), gọi 2 (đọc vé), gọi 5 (tạo hoàn tiền) |
| 5 | 3 (chất/dỡ hàng) | Gọi 1 (auth) |

**Kết luận thứ tự làm việc**: **Người 1 đi trước tiên** (nền tảng đăng nhập + danh mục — xem mục 5.4). Sau đó **2 và 4 nên làm sớm** (vì 3 và 5 đều gọi vào 2/4 khá nhiều). **3 là người phụ thuộc nhiều nhất** (gọi cả 4 người kia) — nên để 3 làm sau cùng, hoặc dựng giao diện tĩnh trước rồi nối API sau (mục 9).

---

## 4. Trang HTML: chia theo màn hình thực tế dùng, không phải theo UC

**Không phải 1 UC = 1 file** — nhiều UC chỉ là 1 nút bấm nằm chung trên 1 màn hình đang mở. VD người 3 (phụ xe) lúc xe đang chạy chỉ mở **1 màn hình `chuyen-dang-chay.html`**, trên đó có đủ nút cho UC-12 (lên xe), UC-13 (xuống xe), UC-15 (tới điểm), UC-17 (báo sự cố), UC-26/27 (chất/dỡ hàng, gọi API người 5) — gộp nhiều UC vào 1 file vì đó là đúng cách phụ xe thao tác thực tế.

Nhờ chia theo vai trò, **mỗi người giờ chỉ cần dựng đúng 1-2 giao diện nhất quán** (không còn tình trạng 1 người phải làm 3 phong cách UI khác hẳn nhau như bản chia theo domain trước) — nhưng vẫn áp dụng nguyên tắc "chia theo màn hình thực tế dùng" ở trong phạm vi của từng người.

### Cấu trúc file thực tế

```
frontend/
  index.html               # trang chủ công khai
  shared/                  # DÙNG CHUNG: api-client.js, auth-check.js, design-tokens.css, hotline.js,
                           #   thoi-gian-thuc.js (real-time), so-dien-thoai.js, hanh-trinh-don.*
  khach-hang/              # dang-ky, dang-nhap, quen-mat-khau, tim-chuyen, cong-thanh-toan-gia,
                           #   ket-qua-thanh-toan, ve-cua-toi, thong-bao, tra-cuu-don (+ .js/.css cùng tên)
  nhan-vien/
    dang-nhap.html  quen-mat-khau.html   # điểm vào chung cho mọi vai trò cán bộ
    shared/auth-check.js
    quan-ly/  quay-ve/  phu-xe/  dieu-do/  gui-hang/  ke-toan/  quan-li-nhan-su/
                           # mỗi vai trò tự có nav.js / api-client.js / auth-check.js / css riêng
    phu-xe/chuyen-dang-chay.html   # gộp UC-12, 13, 15, 17, 26, 27 trên 1 màn hình
```

Mỗi vai trò vẫn tự viết **khung trang** (menu, api-client, css) trong thư mục của mình, không import từ thư mục vai trò khác. Thư mục `frontend/shared/` chỉ chứa phần **thật sự giống nhau toàn hệ thống**: `design-tokens.css` (màu / token, `THIET_KE_UI.md`), `hotline.js` (hotline chung từ cấu hình), `thoi-gian-thuc.js` (WebSocket theo chủ đề, `ARCHITECTURE.md` mục 6.1), `so-dien-thoai.js`, `hanh-trinh-don.*` và `api-client.js` / `auth-check.js` cho trang khách. Thêm file vào `shared/` thì báo cả nhóm, vì sửa ở đây ảnh hưởng mọi trang.

---

## 5. Các điểm dễ xảy ra conflict hoặc cần thống nhất "hợp đồng" (contract) trước khi code

### 5.1. Bảng `ve` bị nhiều người cùng chạm — tách file rõ ràng để không ai sửa nhầm phần người khác

- `ve_lock_repository.py` (**người 2 sở hữu duy nhất**) — hàm trọng tâm `giu_ghe(...)` (thay cho tên dự kiến `khoa_va_kiem_tra_trung_ghe`) — khóa dòng `chuyen_xe` + `SELECT ... FOR UPDATE` các vé cùng ghế + kiểm tra overlap + tạo vé `giu_cho` trong 1 transaction (`NGHIEP_VU.md` mục 6); cùng file có các hàm cập nhật cả lượt đặt chỗ đã khóa (thu hẹp đoạn, chốt thanh toán tại quầy, hủy giữ chỗ, quét hết hạn) vì chúng chia sẻ cùng điều kiện "vé còn đang giữ chỗ". Đây là phần khó/nhạy cảm nhất hệ thống — bug ở đây có thể gây bán trùng ghế thật. Tách file riêng dù chỉ 1 người dùng, để dễ viết `tests/integration` riêng cho đúng phần này.
- `ve_repository.py` (**người 2 sở hữu**) — mọi thứ còn lại của vé: đọc/tra cứu, đổi trạng thái (`da_thanh_toan`, `da_len_xe`, `khong_den`, `da_huy`...).

**Quy tắc**: người 3, 4, 5 chỉ gọi hàm người 2 cung cấp (`xac_nhan_len_xe()`, `xac_nhan_xuong_xe()`, `huy_ve_nhan_hoan()`, `tim_ve_da_thanh_toan_theo_chuyen()`), **không ai khác được tự viết SQL cho bảng `ve`**.

### 5.2. `jobs/` — mỗi người viết job riêng, KHÔNG dùng chung 1 file `quet_het_han.py`

Bản kế hoạch kỹ thuật gốc (`ARCHITECTURE.md`) gộp hết tác vụ định kỳ vào 1 file — nếu giữ vậy, nhiều người cùng phải sửa chung 1 file → đúng kiểu rủi ro "merge sạch nhưng logic dẫm chân nhau" ở mục 1. **Đổi cách chia**: mỗi người viết 1 file job riêng, tự đăng ký lịch chạy độc lập trong `main.py`:

```
jobs/quet_ve_het_han.py          # 1 phút  — vé giữ tạm / thanh toán ngay quá hạn → het_han (no-show KHÔNG có job: phụ xe xác nhận)
jobs/quet_giao_dich_vnpay.py     # 60 giây — chỉ sandbox: hỏi VNPay các giao dịch chờ khi IPN không tới
jobs/quet_nhac_sap_di.py         # 5 phút  — nhắc khách sắp tới giờ đón
jobs/nhac_khach_quay_ve.py       # 1 phút  — nhắc quầy vé gọi khách "trả tại quầy" sắp tới giờ chạy
jobs/quet_chuyen_chua_co_xe.py   # 5 phút  — UC-44: nhắc điều độ ≤48h / khẩn ≤6h, tới giờ chưa có xe → dang_hoan
jobs/quet_hang_ton.py            # 1 giờ   — UC-25: nhắc gọi báo 24h, cảnh báo 7 ngày, hàng tồn 14 ngày
jobs/canh_bao_giay_to.py         # 24 giờ  — UC-49: giấy tờ nhân sự sắp / đã hết hạn
jobs/nhac_quan_ly.py             # 07:00   — nhắc quản lý sinh thêm chuyến / tạo bộ giá nối tiếp
```

Không còn job hoàn tiền tự động (cơ chế "hoàn sau 3 tiếng" đã bỏ 07/12/2026) và không có job sinh chuyến (quản lý sinh thủ công, UC-47).

### 5.3. `websocket_manager.py` — hạ tầng dùng chung, xây 1 lần, không ai sửa lại

Người 1 xây file này lúc dựng khung dự án (mục 5.4), với 1 hàm duy nhất kiểu `broadcast(nguoi_dung_id, noi_dung)`. Các người khác chỉ **gọi hàm này**, không sửa file — giống hệt cách dùng `auth_middleware`. *(Cập nhật 12/12/2026: thêm real-time theo chủ đề — `dang_ky`, `nhan_tin_hieu_db`, `bat_dau_nghe_db`; thông báo cá nhân vẫn gọi `broadcast_sync(nguoi_dung_id, noi_dung)` / `gui_su_kien_sync(...)`. Trang muốn tự cập nhật thì dùng `frontend/shared/thoi-gian-thuc.js`, không tự mở WebSocket riêng — chi tiết `ARCHITECTURE.md` mục 6.1.)*

### 5.4. `main.py`, `db.py`, `config.py`, migration đầu tiên — người 1 dựng khung dự án ngày đầu tiên

Người 1 dựng bộ khung này trong buổi làm việc đầu tiên (vì cần bảng `nguoi_dung` + tài khoản `quan_ly` gốc sớm nhất — `DATABASE.md` mục 9): `docker-compose.yml`, `Dockerfile`, migration `0001_init_extensions.sql` (`CREATE EXTENSION pgcrypto`), rồi `20260917_0900_tao_bang_nguoi_dung.sql` (bảng `nguoi_dung` + tài khoản `quan_ly` gốc), `main.py`/`db.py`/`config.py` cơ bản chạy được `"OK"`. Sau đó **`main.py` chỉ còn bị chạm để thêm 1 dòng `include_router(...)`** mỗi khi 1 người xong route đầu tiên — luôn thêm cuối danh sách, gần như không conflict.

### 5.5. Sidebar/khung giao diện — mỗi người tự dựng riêng, không dùng chung

Khác quyết định ban đầu: **không có `shared/nav-*.js` dùng chung giữa các vai trò**. Mỗi người tự viết `nav.js` (mảng link menu của riêng domain mình), `api-client.js`, `auth-check.js`, css khung dashboard... ngay trong thư mục domain của mình (VD `frontend/nhan-vien/quan-ly/nav.js`) — xem ví dụ đầy đủ ở `frontend/nhan-vien/quan-ly/` (người 1 đã dựng). Vì mỗi vai trò có khu vực riêng biệt trong `frontend/nhan-vien/` (mục 4) và không ai cần sửa file của người khác, tách riêng hoàn toàn đơn giản hơn phối hợp qua 1 file chung — không mất gì về conflict (vốn đã gần như 0 nhờ chia theo vai trò), chỉ đánh đổi 1 ít trùng lặp code (VD `api-client.js` gần giống nhau giữa các domain), chấp nhận được.

### 5.6. Thống nhất chữ ký hàm (function signature) TRƯỚC khi code

Vì 3/4/5 sẽ gọi hàm của 1/2/4 — **thống nhất tên hàm + tham số + kiểu trả về ngay từ đầu tuần 1** (viết ra giấy/Discord/Notion, chưa cần code thật). Tối thiểu cần chốt trước:

Các hàm dùng chung đang có trong code:

- `chuyen_xe_service.xac_nhan_xuat_phat(chuyen_id, nguoi_dung_id)`, `.xac_nhan_toi_diem(chuyen_id, diem_don_tra_id, nguoi_dung_id)`, `.bao_su_co(chuyen_id, loai_su_co, ly_do, nguoi_dung_id, ...)` — phụ xe gọi.
- `ve_service.xac_nhan_len_xe(chuyen_id, ve_id, nguoi_dung_id)`, `.xac_nhan_xuong_xe(...)` — phụ xe gọi.
- `ve_lock_repository.giu_ghe(...)` và các hàm cùng file (giữ ghế, chốt thanh toán, hủy giữ chỗ, quét hết hạn).
- `lich_su_hoan_tien_repository.tao_hoan_tien(...)`, `.huy_ve_quay_va_tao_hoan_tien(ve_id, ly_do)` — quầy vé, sự cố, kế toán dùng chung.
- `gui_hang_service.xac_nhan_chat_hang(don_hang_id, chuyen_id, nguoi_dung_id)`, `.xac_nhan_do_hang(don_hang_id, nguoi_dung_id)` — phụ xe gọi.

---

## 6. Tái sử dụng UI mà không cần framework ("component" viết tay)

Dự án dùng HTML/CSS/JS tĩnh, chưa cần framework (`ARCHITECTURE.md` mục 3) — nhưng vẫn nên tránh copy-paste UI lặp lại, bằng 2 kỹ thuật JS thuần:

1. **HTML partial qua `fetch()`** — cho phần tĩnh giống hệt nhau mọi nơi (nav, header, footer) **trong cùng 1 domain của 1 người** (VD nav dùng chung cho các trang trong `quan-ly/`). Không dùng kỹ thuật này để chia sẻ giữa các domain khác nhau — mỗi domain tự viết bản riêng (mục 5.5).
2. **JS render-function** — cho phần lặp lại nhưng khác dữ liệu, cũng chỉ trong phạm vi 1 người. VD người 2 viết 1 hàm `renderVeCard(ve)` dùng chung cho cả trang "lịch sử vé" (khách hàng) lẫn "bán vé tại quầy" (nhân viên quầy vé) — vì cả 2 đều thuộc người 2 nên không phát sinh vấn đề gì; người 1 viết 1 hàm `renderDataTable(columns, rows, onEdit, onDelete)` dùng chung cho các trang danh mục trong `quan-ly/`.

Không dùng Web Components (custom element gốc trình duyệt) — đường học (Shadow DOM, lifecycle) không đáng cho quy mô 1 tháng.

---

## 7. Quy ước Git

### 7.1. Chiến lược nhánh (GitHub Flow — không cần GitFlow)

Vì `main` tự động deploy lên Render/Vercel mỗi khi có push (`CI_CD_VA_DEPLOY.md`), không có chu kỳ release riêng, nên không cần GitFlow (`develop`/`release`/`hotfix`) — chỉ cần `main` luôn ở trạng thái chạy được + nhánh feature ngắn hạn:

1. **`main` được bảo vệ** (GitHub Settings → Branches → protect `main`): cấm push trực tiếp, bắt buộc qua Pull Request (PR), bắt buộc ít nhất 1 approve. Trưởng nhóm được merge bằng "bypass rules" khi cần (`HUONG_DAN_LAM_VIEC.md` mục 3).
2. **Nhánh feature tạo từ `main`**, đặt tên `feature/<tên>-<việc>` — VD `feature/vanh-ke-toan`, `feature/Trinh-huy-don`, `feature/tuanhdung-phu-xe`. Thêm 2 loại: `fix/<mô tả>` (sửa bug phát hiện sau), `chore/<mô tả>` (việc không phải tính năng).
3. **Nhánh sống ngắn**: 1 PR ≈ 1 UC (hoặc vài UC nhỏ liên quan), không gom cả vai trò vào 1 PR khổng lồ.
4. **Kéo `main` về nhánh mình thường xuyên** trong lúc code, không đợi tới lúc mở PR mới biết có conflict.
5. **Merge PR bằng "Squash and merge"** — gộp toàn bộ commit lặt vặt thành đúng 1 commit sạch trên `main`.
6. **Không dùng fork** — cả 5 người cùng 1 repo, push nhánh thẳng lên `origin`.
7. **Ai mở PR, người đó tự resolve conflict** trước khi xin review lại.

### 7.2. Review PR

- PR đụng vào `ve_lock_repository.py` (người 2, mục 5.1) bắt buộc **2 người review** — logic khóa dòng/overlap khó thấy sai bằng mắt, hậu quả nặng nếu sai (bán trùng ghế thật).
- Các PR khác: 1 người review là đủ.
- Không tự merge PR của chính mình.
- **PR nào gọi vào hàm của người khác** (mục 5.6) nên xin đúng người sở hữu review, dù không bắt buộc — để xác nhận gọi đúng hợp đồng đã thống nhất.

### 7.3. (Tùy chọn, repo chưa dùng) File `CODEOWNERS`

```
# .github/CODEOWNERS
backend/app/**/ve_lock_*      @nguoi-2
backend/app/**/ve_repository* @nguoi-2
backend/app/**/chuyen_xe_*    @nguoi-4
backend/app/**/nguoi_dung_*   @nguoi-1
```

---

## 8. Quy ước Migration

Đổi từ số thứ tự (`0003_x.sql`) sang **timestamp** để tránh 2 người cùng lúc đặt trùng số: `20260920_1400_them_cot_xxx.sql`. Mỗi người tự viết migration cho bảng thuộc phần mình. Migration đầu tiên (`0001_init_extensions.sql`) do người 1 dựng (mục 5.4). Từ 12/12/2026 mỗi file mới kèm `<tên>.rollback.sql`. Production tự chạy migration khi Render khởi động bản mới (`CI_CD_VA_DEPLOY.md` mục 2).

---

## 9. Quy trình code: API-contract-first + vertical slice

Không code "hết backend rồi mới code frontend" (waterfall) — làm theo từng lát mỏng xuyên suốt (vertical slice):

1. **Chốt schema trước** (Pydantic request/response) — `DATABASE.md`/`NGHIEP_VU.md` đã mô tả sẵn từng cột/quy tắc, chỉ cần dịch sang class Python.
2. **Viết route trả dữ liệu giả (hardcode)** ngay, chưa cần logic thật — FastAPI tự sinh Swagger (`/docs`) ngay từ bước này, test được API mà chưa cần frontend.
3. **Nối frontend gọi route giả đó** — dựng giao diện, thấy chạy được với dữ liệu giả.
4. **Quay lại viết logic thật** (Service + Repository) đằng sau route, thay dữ liệu giả bằng dữ liệu thật — frontend không cần sửa gì vì shape response không đổi.

---

## 10. Thứ tự làm việc lúc khởi động dự án (kế hoạch ban đầu, đã qua)

| Thời điểm | Việc cần xong |
|---|---|
| Ngày 1 | Người 1 dựng khung dự án (Docker, migration đầu, `main.py`/`db.py` chạy `"OK"`, seed tài khoản `quan_ly` gốc, `auth_middleware` tối thiểu) |
| Tuần 1 | Người 1: đăng nhập + danh mục xe/loại xe/giá vé/tuyến cơ bản. Người 2 và 4: bắt đầu song song (2 viết `tests/unit` cho thuật toán khóa ghế bằng mock; 4 viết `chuyen_xe_service` theo `NGHIEP_VU.md` mục 3.3). Người 5: viết schema + Service + `tests/unit`, chưa cần chờ ai |
| Cuối tuần 1 – đầu tuần 2 | Người 2 và 4 có bản nháp ổn định → thống nhất chữ ký hàm với người 3 (mục 5.6) nếu chưa chốt từ đầu |
| Từ tuần 2 | Người 3 bắt đầu nối thật (wiring) với người 2/4/5. *(Thực tế: chưa viết `tests/integration`; phần khóa dòng được kiểm thử bằng script chạy tay trên DB thử.)* |

---

## 11. Quản lý công việc

1 Issue GitHub = 1 UC, theo đúng số trong `NGHIEP_VU.md` mục 11 (bảng ma trận use case) — không cần nghĩ lại mô tả, không ai vô tình làm trùng UC.
