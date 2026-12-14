# Lịch sử thay đổi

Nhật ký các nhánh do **Vanh** làm (cùng Claude Code): vấn đề, lý do, quyết định đã chốt, thay đổi, kiểm tra và việc còn mở.

- **Giờ ghi trong tài liệu:** giờ Việt Nam (UTC+7).
- **Cách đọc:** nhánh mới nhất ở trên. Mỗi nhánh có bảng lịch sử, rồi tới các mục chi tiết.
- **Trước đây** file này tên là `THAY_DOI_NHANH_XU_LY_SU_CO.md` và chỉ ghi nhánh xử lý sự cố. Đổi tên ngày 29/11/2026 để gom mọi nhánh.

| # | Nhánh | PR | Thời gian | Trạng thái | Nội dung chính |
|---|---|---|---|---|---|
| 0----- | `feature/vanh-soat-tai-lieu` | — | 15/12 – nay | **Đang làm, chưa commit** | Soát lại tài liệu: xóa tài liệu tạm đã xong việc, chép phần còn hiệu lực vào tài liệu chính, viết lại tài liệu chính đúng theo code (ERD, sơ đồ UC, kiến trúc, deploy, phân công). |
| 0---- | `feature/vanh-giao-dien-khach-hang` | #82 | 15/12 | Đã merge | Trang **Giao diện khách hàng** của quản lý, mục **Tuyến phổ biến** (giống vexere): quản lý chọn tuyến → chặng (2 khu vực trên tuyến) → giá từ (gợi ý giá gốc) + giá gạch ngang → ảnh; ẩn / hiện, đổi thứ tự, sửa, xóa. Trang chủ khách hàng hiện dãy thẻ, bấm là tìm luôn chặng đó. Mục **Thông tin liên hệ**: quản lý sửa **hotline chung** (trước gán cứng ở 3 file); chi tiết ở mục 0---- bên dưới |
| 0--- | `feature/vanh-ke-toan` | #81 | 13/12 – 14/12 | Đã merge | Vai trò kế toán. Bước 1 — **lưới an toàn hoàn tiền**: VNPay đã trừ tiền nhưng vé không ghi nhận được (hết hạn giữ chỗ vì IPN trễ, hoặc vé bị hủy vì điều độ viên hủy chuyến lúc khách đang trả) → tự tạo khoản hoàn `cho_xu_ly` (`ly_do = 'thanh_toan_khong_ghi_nhan'`, lưu mã giao dịch VNPay đã trừ — migration `20261214_1000`), báo kế toán + khách, trang kết quả thanh toán báo "sẽ được hoàn"; chi tiết ở mục 0--- bên dưới |
| 0-- | `feature/vanh-hoan-thien-su-co` | #80 | 13/12 | Đã merge | Tìm lỗ hổng phần sự cố: xe thay đang tới lại hỏng trên đường — nút "Xe thay hỏng trên đường" (xe đó chuyển bảo trì, điều xe khác, xe mới phải rảnh mọi chuyến xe hỏng đang gánh; trước đây bị kẹt vì "mỗi sự cố chỉ điều xe thay 1 lần"); xe chạy thay lại hỏng: diễn biến các chuyến sau ghi rõ xe gốc |
| 0- | `feature/vanh-test-xu-ly-su-co` | #78 | 13/12 | Đã merge | Test + sửa phần xử lý sự cố: hộp Gán xe hiện khu vực / địa chỉ vị trí xe, phóng to; Điều xe thay thế chặn xe ở xa tuyến, lọc theo trạng thái, mỗi xe hiện đủ trạng thái; phụ xe: Thống kê có "Xe của tôi" + chuyến chạy bằng xe thay, xem lại chuyến có tab Diễn biến; **nhật ký thao tác điều độ** (`nhat_ky_dieu_do`, chỉ thêm, ảnh chụp chi tiết khi hủy chuyến; quản lý xem toàn bộ, điều độ viên xem của mình); quản lý xem chi tiết chuyến có thêm tab Hàng hóa + Diễn biến; **hành trình đơn gửi hàng chi tiết**: trang tra cứu QR 5 chặng (biển số xe, từng điểm dừng giữa điểm gửi – nhận với giờ đã qua / dự kiến, các mốc hoãn / sự cố / xe thay bằng câu soạn sẵn, hạn giữ hàng, real-time), nhân viên có câu mô tả trạng thái (`mo_ta_trang_thai`) + **hành trình nội bộ** `GET /gui-hang/don-hang/{id}/hanh-trinh` (chuyến, xe gốc / xe chạy thay, trễ / sớm, liên hệ tổ lái + điều độ viên, giờ dự kiến và thực tế từng điểm, mọi diễn biến kèm người làm; component `shared/hanh-trinh-don.js`) ở chi tiết đơn gửi hàng + tab Hàng hóa của quản lý + khung chi tiết đơn của phụ xe (`hanh_trinh` trong `/phu-xe/don-hang/{id}/chi-tiet`, có chế độ tối); **xe sửa xong / trả về xe gốc**: cột `xe.co_mat_o_goc_tu` (migration `20261213_1100`) — quản lý bật Hoạt động = xe ở văn phòng gốc, xe chạy thay được trả về mà không còn chuyến gán thì tự chạy về văn phòng gốc (giờ ước lượng), còn chuyến thì ở lại; hộp kiểm tra trước "Trả về xe gốc" (`GET /dieu-do/chu-trinh/{id}/xe-thay-the/kiem-tra`, `tra-xe-goc.js`); trả về xe gốc trả luôn mọi chu trình sau của xe gốc còn chạy thay trong 1 giao dịch (chu trình sau bị chặn thì giữ xe chạy thay, chu trình được chọn bị chặn thì không trả gì); xe chạy thay xong chuyến chạy thay cuối cùng mà không còn chuyến gán thì tự chạy về văn phòng gốc (`xe_ve_goc_service`); nhắc "xe gốc đã sửa xong" ở chu trình xuất phát từ văn phòng gốc; thông báo sửa xong chỉ gửi điều độ viên phụ trách tuyến |
| 0 | `feature/vanh-sua-loi-su-co-xe-chay` | #77 | 12/12 – 13/12 | Đã merge | Bỏ UC-28 (phụ xe báo thất lạc / hư hỏng hàng) ở mọi nơi; thống kê quản lý đổi "Sự cố hàng" thành "Khiếu nại hàng"; điều độ viên **hủy chuyến chưa khởi hành do bất khả kháng**; báo khẩn khi xe vừa quay về không ở đúng điểm xuất phát của chuyến sau |
| 0a | `feature/vanh-xu-ly-su-co-don-hang` | #76 | 09/12 – 12/12 | Đã merge | Khiếu nại hàng thiếu / hỏng bên trong kiện: biên bản (đủ 2 video, 72 giờ, lập = quản lý đã đồng ý bên ngoài, đền bù nhập lúc lập), in biên bản A4, kế toán chuyển khoản gộp; tab Hàng đến có thẻ "Đã giao" + lọc ngày (đợt 1: DB + API + khối trong hộp Chi tiết đơn) |
| 0b | `feature/vanh-sua-loi-gui-hang` (+ `feature/vanh-qr-tra-cuu-don-hang`) | #74, #75 | 09/12 | Đã merge | Nhân viên gửi hàng: thêm chi tiết hàng (bắt buộc, gợi ý nhanh, sửa / tìm được); số kiện + mỗi kiện 1 nhãn; biên nhận / nhãn dán đủ thông tin; quản lý: văn phòng bắt buộc có hotline; tab Đơn gửi đi làm lại (bấm dòng xem chi tiết, lọc ngày, cột Hành trình); 3 tab Hàng đến / Hàng chờ lâu / Đơn gửi đi đồng bộ 1 khuôn giao diện; Thống kê làm lại (Lúc này / Trong kỳ + so kỳ trước, phân bổ, đối soát đủ) theo giao diện Thống kê của quản lý |
| 0c | `feature/vanh-sua-loi-quay-ve` | #73 | 08/12 | Đã merge | Quầy vé: tra SĐT chỉ hiện vé đã chốt; thu vé "trả tại quầy" bằng tiền mặt hoặc chuyển khoản tới khi xe rời điểm đón; hotline chỉ giữ chỗ, mọi vé trả tại quầy; tra cứu / bộ lọc / đổi điểm; hotline đặt cho văn phòng đón bất kỳ |
| 0d | `feature/vanh-sua-loi-su-co` | #72 | 07/12 – 08/12 | Đã merge | Sửa lỗi xử lý sự cố: trang Điều hành cập nhật real-time khi phụ xe đổi trạng thái hành trình; quy tắc sự cố giữa đường mới (hủy nhận hoàn từ 2 tiếng, bỏ hoàn 3 tiếng, hủy chuyến quay về) |
| 1 | `feature/vanh-su-co-va-dieu-do` | #71 | 29/11 03:39 – 30/11 | Đã merge | Điều độ viên 4 tab (Tổng quan, Điều hành, Gán xe, Tra cứu); gỡ xe; đổi xe khi đã quá giờ; báo / bỏ hoãn; phụ xe báo xe hỏng trước giờ chạy, gọi điều độ viên, xem diễn biến xử lý |
| 2 | `feature/vanh-phan-quyen-vai-tro` | #70 | 29/11 02:53 – 03:38 | Đã merge | Quản lý chỉ giám sát, không làm thay vai trò khác; nút "Nhắc điều độ viên phụ trách" |
| 3 | `feature/vanh-tra-cuu-bien-che` | #69 | 29/11 02:03 – 02:52 | Đã merge | Tra cứu ai thuộc xe nào, tuyến nào; Tổng quan quản lý nhân sự; hộp chi tiết hồ sơ, thêm ảnh |
| 4 | `feature/vanh-xu-ly-su-co` | #68 | 26/11 08:34 – 29/11 02:01 | Đã merge | Tìm kiếm, bộ lọc trang Gán xe; "không đến" do phụ xe xác nhận, bỏ 2 job tự động |
| 5 | `feature/vanh-cai-thien-quan-ly` | #67 | 25/11 22:17 – 26/11 08:11 | Đã merge | Trang Thống kê của quản lý; nền trắng, bóng thẻ, sidebar nhóm |

Tổng hợp việc còn mở của mọi nhánh ở [mục 6](#6-việc-còn-mở-tổng-hợp).

---

## 0-----. `feature/vanh-soat-tai-lieu`: soát lại tài liệu

- **Tạo nhánh từ:** `main` tại `c8c0049` (PR #82), 15/12.
- **Trạng thái:** chưa commit.
- **Nguyên tắc (Vanh):** chỗ nào tài liệu ghi "chưa chốt" hoặc lệch thì đối chiếu code, viết đúng theo code đang chạy.

| Thời gian | Việc | Kết quả |
|---|---|---|
| 15/12 | Soát tài liệu: `KHIEU_NAI_DON_HANG_GUI.md` ghi "đợt 2, 3 chưa làm" | Thực tế đợt 3 (trang kế toán, #81) và đợt 2 (nhãn trong danh sách, thống kê) đã xong; **bỏ** trang danh sách mọi biên bản cho quản lý (Vanh). Sửa trạng thái file; **chép nghiệp vụ khiếu nại vào `NGHIEP_VU.md` mục 10.6** (phạm vi, nguyên tắc, điều kiện, luồng, quyền, giao diện, thống kê) + ý 4 ở mục 8.5; các chỗ trỏ sang file cũ (NGHIEP_VU 8.8, UC-28, DATABASE 5.3b, NGHIEP_VU_GUI_HANG) đổi sang mục 10.6. |
| 15/12 | Soát tài liệu nhóm C (tài liệu tạm đã xong việc) + nhóm D (README nhỏ) | **Xóa** `DIEU_DO_VIEN_THEO_TUYEN_DE_XUAT.md`, `THAY_DOI_TUYEN_2_CHIEU.md`, `database_dieuDoVien.md`, `KE_HOACH_SUA_GUI_HANG.md`, `KHIEU_NAI_DON_HANG_GUI.md`, `HANG_KHI_CHUYEN_HUY_GIUA_DUONG.md`, `docs/superpowers/` — nội dung còn hiệu lực đã có ở NGHIEP_VU (8.6, UC-44, 10.6), DATABASE (2.4–2.6, mục 3), NGHIEP_VU_GUI_HANG (5.1, 5.4, 8.6). **Bổ sung NGHIEP_VU:** mục 10.1 thêm quy tắc **hủy đơn tại văn phòng gửi** (UC-54, trước chỉ có ở NGHIEP_VU_GUI_HANG); UC-19 ghi rõ hàng trả về văn phòng gửi khi xe quay về xử lý thế nào theo code (đơn về `cho_van_chuyen`; gửi tiếp chờ chuyến sau, lấy lại thì hủy đơn hoàn cước) thay cho câu "do nhóm gửi hàng chốt"; UC-37 ghi cảnh báo "tuyến hết điều độ viên" là **chưa làm**. **QUY_TRINH_TEST_GUI_HANG:** gạch ca F7, H4 (báo hư hỏng — bỏ cùng UC-28), sửa ví dụ I2. **Chú thích code** (31 dòng, không đổi logic; để nguyên file migration) trỏ sang tài liệu chính. **README** `frontend/khach-hang`, `frontend/nhan-vien`, `backend/tests/integration` viết lại theo trang / thư mục hiện có. |
| 15/12 | Soát tài liệu nhóm A (tài liệu chính) — viết đúng theo code đang chạy (Vanh: "đối chiếu với code để viết cho đúng") | **ERD.dbml**: thêm 11 bảng + 45 cột còn thiếu, giá trị enum mới, đối chiếu DB dev 37 bảng / 356 cột khớp 100%; bỏ index `ve(chuyen_id, so_ghe)` vì DB không có. **USE_CASE.puml / UML_DIAGRAMS.md**: bỏ UC-28 (sơ đồ phụ xe, activity, nhánh "báo hư hỏng" ở UC-26/27), thêm UC-54 (sơ đồ gửi hàng + activity `AD_UC54_HuyDonGuiHang`), UC-19 bỏ "UC-43 cũ", lớp gửi hàng thay `BaoCaoSuCoHang` bằng `KhieuNaiDonHang` + trạng thái `daHuy`. **NGHIEP_VU mục 11**: thêm dòng UC-54, đếm lại 40 use case đang dùng (41 dòng trừ UC-28). **README / ARCHITECTURE / CI_CD / HUONG_DAN / CONTRIBUTING / THIET_KE_UI**: danh sách tài liệu, stack đang deploy (Vercel, Render, Supabase Session pooler, Brevo, Cloudinary, VNPay giả lập/sandbox), cây thư mục và tên file thật, 8 job thật (bỏ dòng "cảnh báo đang hoãn 6 tiếng" không có trong code), IPN `GET /thanh-toan/vnpay/ipn`, migration production tự chạy qua Dockerfile, checklist bảo mật đánh dấu theo code (chưa có rate limiting), phân công thực tế theo nhánh, in bằng trình duyệt (không thư viện PDF). `.env.example`: Cloudinary dùng cả cho ảnh tuyến phổ biến. | **Phát hiện chưa sửa:** DB chưa có index `ve(chuyen_id, ...)`; `backend/scripts/kiem_thu_giao_dien_gui_hang.py` còn bước F7/H4/I2 gọi API báo thất lạc đã bỏ; 19 unit test lỗi có từ trước nên CI trên PR có thể đỏ. |
| 15/12 | Soát nhóm B — tài liệu tạm phần quản lý nhân sự của Nghĩa (Vanh: "đã hoàn thiện, kiểm tra lại ở code, ok thì xóa") | **Đối chiếu code, tất cả đã làm đúng:** Cloudinary (≤ 5MB, JPEG/PNG/WebP theo nội dung thật, thư mục `nha_xe/<APP_ENV>/...`, xóa ảnh cũ sau khi lưu DB, `invalidate=True`); đổi văn phòng (lý do 200 từ / 2000 ký tự, khóa văn phòng cũ rồi đếm đồng nghiệp cùng vai trò); tách quyền (`_QUYEN_TAO/XEM/KHOA` đúng ma trận, hồ sơ / nghỉ việc chỉ `quan_ly_nhan_su`); UC-51 (chặn chuyến `dang_chay`/`gap_su_co`, 2 tài xế + 1 phụ xe, biên chế → `tam_nghi`, khóa dòng hồ sơ); UC-52 (`UNION ALL`, tối đa 200 dòng, ngày giờ VN); mã nhân viên (tiền tố + 4 số, `QL0000`, DB dev đủ mã). Quy tắc đều đã có ở NGHIEP_VU (mục 8.9, UC-36/37/49/51/52) và DATABASE (1.4, 1.6, 6.2, 6.3, 10.2). **Xóa** 15 file: `BAO_CAO_CONG_VIEC_QUAN_LY_NHAN_SU.md`, 8 file `KE_HOACH_*` (Cloudinary, đổi văn phòng, mã nhân viên, phân quyền, UC-36/37/51/52), `NHAP_QUAN_LY_NHAN_SU.md`, `TAC_DONG_DEN_NGUOI_KHAC_QUAN_LY_NHAN_SU.md`, `TOM_TAT_QUAN_LY_NHAN_SU.md`, `TOM_TAT_DOAN_CHAT_23_10_DEN_05_11_2026.md`, `TOM_TAT_CONG_VIEC.txt`, `database_quanLyNhanSu.md`. **Chú thích code** (20 chỗ, 16 file, không đổi logic; để nguyên 3 file migration) trỏ sang ARCHITECTURE mục 1, NGHIEP_VU, DATABASE 10.2. **NGHIEP_VU mục 2:** 4 vai trò vận hành do **quản lý nhân sự** tạo (trước ghi "quản lý", lệch code). | **Còn mở (từ tài liệu của Nghĩa):** UC-37 ca `quan_ly` gốc và ca khóa phụ xe làm xe thiếu người mới có unit test, chưa thử tay; chuỗi hàm cũ `PUT /quan-ly/ho-so-can-bo-diem` (`gui_hang_service.gan_van_phong_can_bo`) vẫn còn, giao diện không gọi; `main.py` có 5 dòng `from app.jobs import ...` lặp (vô hại). |
| 15/12 | Vanh: kiểm tra các UC đã đủ chưa, viết ở file nào | Script đối chiếu 41 dòng ma trận (NGHIEP_VU mục 11) với đặc tả mục 12, `USE_CASE.puml`, sơ đồ theo tác nhân và sơ đồ hoạt động trong `UML_DIAGRAMS.md`: **đủ cả 40 UC đang dùng** (UC-28 đã bỏ, không có sơ đồ). **Sửa tác nhân lệch, theo code:** UC-03 thêm mọi vai trò cán bộ (có trang `nhan-vien/quen-mat-khau.html`); UC-41 thêm phụ xe (`POST /phu-xe/.../huy-hoan-tien`) ở sơ đồ và đặc tả; bỏ `quan_ly` khỏi UC-49/51 trong `USE_CASE.puml`; UC-39 của quản lý nhân sự = thống kê nhân sự ở trang Tổng quan (không có thống kê doanh thu); tên UC-19 trong ma trận ghi UC-43 đã bỏ. | Sau khi sửa: tác nhân khớp ở cả 3 nơi. |
| 15/12 | Vanh: soát sơ đồ hoạt động (activity) để viết báo cáo — đối chiếu từng sơ đồ với code | **UML_DIAGRAMS.md mục 2, vẽ lại theo code:** UC-02 (thứ tự kiểm tra: chưa xác nhận, bị khóa trước mật khẩu), UC-08 (mốc chốt = giờ đón − 5 phút, quầy hủy thay, lượt QR / đặt cọc), UC-09 (hotline chỉ giữ chỗ, tra khách theo SĐT, tối đa 8 ghế, điểm đón), UC-11 (chỉ văn phòng điểm đón thu tiền / in, đặt cọc, VNPay tại quầy, không chặn theo giờ), UC-12/13/15 (bỏ nút "Xuất phát" riêng — "Bắt đầu di chuyển", chặn khi còn khách xuống / hàng dỡ, điều kiện xuất phát, xe chạy thay tự về gốc), UC-17, UC-18 (hệ số giá cặp lịch), UC-47, UC-48 (nhắc điều độ viên), UC-49 (hồ sơ không gắn tài khoản), UC-51, UC-53 (phụ xe không tự sửa), UC-44 (gán theo chu trình, khác loại chỉ cảnh báo, biên chế đủ người), UC-19, UC-20 (bỏ thuê xe ngoài / mốc 30 phút; trả về xe gốc có xem trước, áp cho chu trình sau), UC-22 (lưu tài khoản, bắt đầu / thôi chuyển, thử hoàn VNPay, mã giao dịch), UC-23–27 (mô tả hàng, số kiện, biên nhận QR, mốc 24 giờ, hoàn tác), UC-29–36, UC-39, UC-41. **Thêm 2 sơ đồ:** `AD_UC11_DoiDiemDonTra` (đổi điểm đón / trả, NGHIEP_VU 8.4 điểm 5), `AD_UC20_HuyTruocGioChay`. **Theo code, khách không tự hủy vé nhận hoàn trên ứng dụng** (chỉ quầy vé và phụ xe có nút): bỏ khách khỏi UC-41 ở ma trận, đặc tả, `USE_CASE.puml`, sơ đồ UC khách hàng. **NGHIEP_VU:** UC-15 bước 1 ("Bắt đầu di chuyển"), UC-20 luồng chính viết lại theo code + nhánh kèm theo hủy chuyến trước giờ chạy, UC-44 khác loại chỉ cảnh báo, UC-49 tiền điều kiện. | Sơ đồ UC-01/03/04/05, UC-52, UC-54, UC-33, UC-37 đã khớp code, giữ nguyên. **Còn mở:** NGHIEP_VU mục 3.3 (nguồn xe a/b, thuê ngoài, mốc 30 phút) còn văn bản cũ; kế toán có trang Tổng quan nhưng ma trận UC-39 ghi ❌. |
| 15/12 | Vanh: sửa 3 chỗ còn mở sau khi soát sơ đồ hoạt động | **NGHIEP_VU mục 3.3** (+ sơ đồ trạng thái chuyến, mục 8.6, UC-20/44, DATABASE `dang_hoan` và ghi chú gán xe): bỏ nguồn (b) "xe thuê / mượn ngoài do điều độ viên thêm vào" — điều độ viên chỉ chọn xe đang có, thêm xe là việc của quản lý (UC-34); điểm 8 "lệch ≤ / > 30 phút" viết lại theo code: không tính độ trễ, không dời giờ, chỉ cảnh báo khẩn trên tab Điều hành khi quá giờ hơn 30 phút chưa xuất phát và chưa hoãn (`PHUT_QUA_GIO_CANH_BAO`), điều độ viên tự bấm Báo hoãn (giữ số điểm 8/9 vì code trích dẫn); chỗ ghi khách "chủ động hủy nhận hoàn" sửa thành qua quầy vé / hotline (khớp UC-41). **UC-39**: ô kế toán giữ ❌, ghi rõ trang Tổng quan của kế toán thuộc UC-22; UC-22 thêm mô tả trang Tổng quan (việc chờ, số đã chi theo ngày, khoản chi gần nhất). **Mục 8.9 điểm 3**: quản lý nhân sự chỉ xem thống kê nhân sự (trước ghi "thống kê toàn hệ thống như quản lý", sai code và mâu thuẫn ma trận). |
| 15/12 | Vanh hỏi: xe hỏng trước giờ chạy có phải chờ 2 tiếng mới được hủy nhận hoàn như sự cố giữa đường không (dòng 07/12 ghi "cả khách chờ điểm đầu") | **Kiểm tra code:** mốc 2 tiếng chỉ áp dụng cho chuyến `gap_su_co` (đã xuất phát). Trước giờ chạy, quyền hủy nhận hoàn chỉ dựa vào cờ `dang_hoan`, không tính giờ: phụ xe "Báo xe hỏng" không đổi trạng thái chuyến, nên khi điều độ viên chưa báo hoãn thì khách không hủy nhận hoàn được dù chờ bao lâu; báo hoãn (hoặc tự hoãn vì tới giờ chưa có xe) thì hủy được ngay. **Chốt (Vanh): giữ nguyên như code.** Đã ghi rõ vào `NGHIEP_VU.md` (mục 3.3 điểm 9, mục 7 bảng + danh sách không hoàn, UC-17 nhánh trước giờ chạy, UC-20, UC-41 tác nhân / tiền điều kiện / rẽ nhánh) và `UML_DIAGRAMS.md` (AD_UC41, ghi chú ở AD_UC17); sửa chú thích cũ "mốc tính 3 tiếng" trong `chuyen_xe_service.bao_su_co` thành 2 tiếng. |
| 15/12 | Vanh: số UC nhảy (05 → 08...) khó dùng cho báo cáo; `UML_DIAGRAMS.md` là nơi các thành viên lấy code PlantUML để vẽ | **Đánh số lại riêng `UML_DIAGRAMS.md` liên tục UC01 – UC40** (viết liền, không gạch ngang, để phân biệt với mã cũ `UC-xx`): tiêu đề mục 2, tên sơ đồ hoạt động (`AD_UC06_...`), bí danh trong 8 sơ đồ use case, tham chiếu trong chữ; mục 2 sắp lại đúng thứ tự 01 → 40; bỏ chú thích "gộp từ UC-xx cũ" ở tiêu đề, thay bằng **bảng đối chiếu** ở đầu file (số mới ↔ mã trong `NGHIEP_VU.md` / code ↔ mã cũ đã gộp). `NGHIEP_VU.md`, `USE_CASE.puml`, mã nguồn **giữ mã cũ**; sửa 2 chỗ trỏ tên sơ đồ (`AD_UC40_HuyDonGuiHang` trong NGHIEP_VU, `AD_UC31_ThongKe` trong chú thích `chuyen_xe_service.py`). Kiểm cấu trúc 43 sơ đồ hoạt động: không lỗi mới. |
| 15/12 | Vanh: đổi luôn `USE_CASE.puml` sang số mới | Nhãn và bí danh trong `USE_CASE.puml` đổi sang UC01 – UC40 (giống `UML_DIAGRAMS.md`), bỏ dòng "(gộp từ / gồm cơ chế UC-xx cũ)" trong nhãn, thêm chú thích đầu file trỏ tới bảng đối chiếu; câu ghi chú ở đầu `UML_DIAGRAMS.md` sửa theo. `NGHIEP_VU.md` và mã nguồn vẫn giữ mã cũ. Sửa kèm nhãn UC29 (tạo tài khoản): trước ghi "quản lý: mọi vai trò" — sai code, quản lý chỉ tạo kế toán / quản lý / quản lý nhân sự, vai trò vận hành do quản lý nhân sự tạo. |
| 15/12 | Vanh: sơ đồ use case chỉ hiện "<>", phải ghi rõ include / extend và đúng quy tắc chiều mũi tên | Nhãn `<<include>>` bị một số trình xem coi là thẻ HTML nên mất chữ → đổi thành **`«include»`** (45 chỗ trong `UML_DIAGRAMS.md`, 35 chỗ trong `USE_CASE.puml`). Chiều mũi tên đã đúng quy tắc (từ use case chính sang Đăng nhập). Thêm ghi chú quy tắc «include» / «extend» ở đầu mục 1 `UML_DIAGRAMS.md`; hiện chưa có quan hệ «extend». Vanh phát hiện thiếu: **UC06 Hủy vé chưa thanh toán** của khách cần đăng nhập (API `POST /ve/dat-cho/{ma}/huy`, `POST /ve/{id}/huy` chỉ cho khách đã đăng nhập) → thêm `UC06 «include» UC02` ở sơ đồ khách hàng và `USE_CASE.puml`; soát lại mọi sơ đồ theo tác nhân, không còn use case cần đăng nhập nào thiếu «include». |
| 15/12 | Vanh: nối thêm tác nhân Cổng thanh toán vào các use case hoàn tiền | Theo code hệ thống gọi VNPay hoàn tiền tự động ở UC32 (hủy vé nhận hoàn — quầy vé, phụ xe), UC14 (xử lý sự cố), UC15 (nhánh hủy chuyến trước giờ chạy), UC16 (kế toán "Thử hoàn lại qua VNPay") → thêm tác nhân "Cổng thanh toán" vào sơ đồ phụ xe, quầy vé, điều độ viên, kế toán và `USE_CASE.puml`. Đổi chiều đường nối thành **từ use case sang cổng thanh toán** (tác nhân phụ, không tự bắt đầu use case) — kể cả UC05 (trước vẽ `CTT --> UC05`); ghi quy ước ở đầu mục 1 `UML_DIAGRAMS.md`. |
| 15/12 | Vanh: vẽ lại toàn bộ 43 sơ đồ hoạt động theo quy tắc UML | Soát theo bộ quy tắc của nhóm: cả 43 sơ đồ chưa chia làn, 114/165 hình thoi có nhánh không nhãn, nhãn chưa đặt trong [...], 29 ô hành động lẫn điều kiện, 19 ô làm nhiều việc, vòng lặp UC01/UC03/UC40 chưa đúng mẫu → vẽ lại cả 43 sơ đồ trong UML_DIAGRAMS.md mục 2 (40 UC + 3 nhánh kèm theo của UC08, UC15, UC29): chia làn theo người thực hiện (tác nhân, Hệ thống, Cổng thanh toán), hình thoi trống với nhãn [..] ở mọi nhánh, mỗi ô một việc bắt đầu bằng động từ, vòng lặp có ô báo lỗi trên đường quay lại, thêm đoạn "Quy ước vẽ" ở đầu mục 2. Nghiệp vụ giữ nguyên; hoàn VNPay tự động ghi đúng code (chỉ vé có giao dịch VNPay riêng). Chưa vẽ thử được trên máy này — cần dán vào PlantUML kiểm tra hình |
| 15/12 | Vanh: thu gọn chiều ngang sơ đồ hoạt động | Vẽ thử UC05 thấy hình quá rộng do ghi chú và nhãn dài → bỏ toàn bộ note khỏi 43 sơ đồ, chuyển thành mục *Ghi chú* (gạch đầu dòng theo tên ô hành động) dưới 41 sơ đồ có ghi chú; chữ trong ô hành động và nhãn nhánh xuống dòng khoảng 30 ký tự, chia dòng đều; sửa đoạn Quy ước vẽ cho khớp |

---

## 0----. `feature/vanh-giao-dien-khach-hang`: tuyến phổ biến trên trang chủ khách hàng

- **Tạo nhánh từ:** `main` tại `8fa1ab5` (PR #81), 15/12.
- **Trạng thái:** đã merge (#82, `main` `c8c0049`).

| Thời gian | Việc | Kết quả |
|---|---|---|
| 15/12 | Vanh muốn quản lý cấu hình giao diện khách hàng: hiện các tuyến khách hay đi để bấm vào cho nhanh, khỏi chọn 2 điểm (giống mục "Tuyến đường phổ biến" của vexere: ảnh, "Hà Nội - Sa Pa", "Từ 250.000đ", giá gạch ngang). Thêm bằng modal: chỉ chọn tuyến có sẵn, nhập giá từ (có gợi ý), chọn ảnh; thẻ đã tạo ẩn / hiện / xóa được | **Chốt:** (1) chọn tuyến rồi chọn **2 khu vực trên tuyến** (chặng con, chiều nào cũng được; điểm đi phải có văn phòng trên tuyến, khác tỉnh); (2) giá gợi ý = **giá gốc của chặng trong bộ giá hiện hành** (chưa có bộ áp dụng hôm nay thì bộ sắp tới); (3) thêm **sửa giá / đổi ảnh**, **đổi thứ tự**, **giá gạch ngang** (không bắt buộc, phải lớn hơn giá từ). |
| 15/12 | Làm | **Bảng** `tuyen_pho_bien` (migration `20261215_1000`): tuyến, khu vực đi / đến (mỗi cặp 1 thẻ), giá từ, giá gạch, `anh_public_id`, thứ tự, đang hiện. **Ảnh công khai** trên Cloudinary (`nha_xe/<APP_ENV>/giao_dien/tuyen_pho_bien`, delivery `upload` — khác ảnh nhân sự cần chữ ký), URL trả về đã cắt 640×420 + tự nén. Đổi ảnh / xóa thẻ: lưu DB xong mới xóa ảnh cũ; lưu DB lỗi thì xóa ảnh vừa tải. **API** `/quan-ly/tuyen-pho-bien` (danh sách, lựa chọn tuyến, gợi ý giá, thêm / sửa bằng form-data, ẩn hiện, đổi thứ tự, xóa) và công khai `GET /chuyen/tuyen-pho-bien` (chỉ thẻ đang hiện và **còn hợp lệ** — tuyến vẫn còn 2 khu vực đó). **Trang** `quan-ly/giao-dien-khach-hang.html` (mục sidebar mới dưới Thống kê): lưới thẻ giống trang khách, nút lên / xuống, công tắc ẩn / hiện, Sửa, Xóa; modal 2 cột có xem trước thẻ. **Trang chủ** (`index.html`): mục "Tuyến đường phổ biến" dưới ô tìm kiếm, 4 thẻ một hàng, nút cuộn trái / phải; bấm thẻ tìm chặng đó theo ngày đang chọn. |

| 15/12 | Vanh hỏi hotline ở giao diện khách hàng có gán cứng không (biên nhận, biên bản đã có hotline riêng từng văn phòng) | **Rà lại:** biên nhận / biên bản có **cả hai**: số văn phòng (từ DB, sửa ở Điểm đón/trả) và dòng hotline **chung** gán cứng `0123459999` ở 3 file (`khung-trang.js`, `gui-hang/core.js`, `ke-toan/bien-ban.js`). **Chốt:** chỉ cho sửa hotline chung, đặt ở trang Giao diện khách hàng. |
| 15/12 | Làm hotline chung | **Bảng** `cau_hinh_he_thong` (khóa → giá trị, migration `20261215_1100`, tạo sẵn `hotline = 0123459999`). **API** `GET /cau-hinh/cong-khai` (công khai), `GET /quan-ly/cau-hinh`, `PUT /quan-ly/cau-hinh/hotline` (8–11 chữ số, bỏ khoảng trắng / dấu chấm / gạch; ghi người sửa). **Frontend:** file chung `/shared/hotline.js` (`soHotline()`, phần tử `data-hotline` tự đổi khi tải xong; nhớ số trong localStorage, mất mạng vẫn có số) thay 3 hằng số gán cứng — nạp ở 6 trang khách, trang gửi hàng, trang Chi khiếu nại của kế toán (tăng `?v=` các file JS đã sửa). Trang Giao diện khách hàng thêm mục **Thông tin liên hệ** (ô hotline, Lưu chỉ bật khi đã đổi, hỏi xác nhận, hiện ai sửa lúc nào). |

**Kiểm tra:** hotline — 12 unit test (`test_cau_hinh.py`: mặc định khi chưa có dòng, chuẩn hóa 4 dạng số, 6 dạng sai, công khai không lộ người sửa); HTTP trên DB tạm 9/9 (401 / 403 / 400 / 422, sửa `1900 6067` → `19006067`, trang công khai thấy số mới); `hotline.js` bằng DOM giả (tải được thì thay chữ + `tel:`, mất mạng / server lỗi giữ số đã nhớ hoặc mặc định). Toàn bộ pytest: 1599 đạt, 19 lỗi có sẵn.

**Kiểm tra (tuyến phổ biến):** 25 unit test mới (`test_tuyen_pho_bien.py`) — chặng con / chiều ngược, chặng sai (trùng điểm, ngoài tuyến, điểm đi không có văn phòng, cùng tỉnh), giá sai, ảnh bắt buộc / sai định dạng, thứ tự tải → lưu → xóa ảnh cũ, lưu lỗi thì dọn ảnh vừa tải, danh sách công khai. HTTP trên DB tạm (bản sao dev, đã xóa) với **Cloudinary thật**: 26/26 — quyền (kế toán 403), gợi ý giá Hà Nội - SaPa 300.000đ, 400 / 409 đúng chỗ, ảnh công khai mở được, đổi thứ tự, ẩn thì khách không thấy, đổi ảnh / xóa thẻ thì ảnh cũ bị xóa trên Cloudinary; ảnh thử đã dọn hết. Câu "còn hợp lệ": giả lập tuyến bỏ SaPa → thẻ thành không hợp lệ. Trang quản lý vẽ bằng DOM giả. Toàn bộ pytest: 1587 đạt, 19 lỗi có sẵn.

---

## 0---. `feature/vanh-ke-toan`: vai trò kế toán

- **Tạo nhánh từ:** `main` tại `849e2db` (PR #80), 13/12.
- **Trạng thái:** đã merge (PR #81, `8fa1ab5`).

| Thời gian | Việc | Kết quả |
|---|---|---|
| 13/12 | Vanh: phân tích hiện có những trường hợp hoàn tiền nào cần tới kế toán | **Phân tích:** hoàn vé (UC-41 hoãn / lỗi nhà xe ≥ 2 tiếng, hủy chuyến quay về, hủy chuyến trước giờ chạy) — VNPay chạy sandbox: vé trả bằng giao dịch riêng 1 vé (`VE…`) được hoàn tự động ngay, còn vé trả tiền mặt, vé thuộc giao dịch cả lượt đặt (`DC…`, VNPay chỉ hoàn toàn phần được cả giao dịch) và lần hoàn VNPay lỗi thì về kế toán; chi bồi thường khiếu nại hàng (`khieu_nai_don_hang` `cho_chi`). Hủy đơn gửi hàng hoàn tiền mặt tại quầy, không qua kế toán. Lỗ hổng: tiền VNPay đã trừ nhưng vé không ghi nhận được thì chỉ trả mã cho cổng, không tạo khoản hoàn nào. |
| 13/12 | Vanh: hạn giữ chỗ là 10 phút + 5 phút thanh toán, sao lại có ca IPN trễ? Nhân viên chỉ hủy giữ chỗ khi khách yêu cầu | **Chốt:** link VNPay hết hạn trước hạn giữ 2 phút nên luồng thường an toàn; bỏ ca "quầy hủy lúc khách đang trả" (vé lẻ trả online cần tài khoản, khách vãng lai không dùng) và bỏ hướng chặn hủy khi đang thanh toán. Còn 2 ca: điều độ viên hủy chuyến lúc khách đang trả; IPN tới trễ quá 2 phút đệm. |
| 14/12 | Vanh trả lời đề xuất: mã giao dịch bắt buộc khi hoàn tay; có ghi chú cuộc gọi / hẹn gọi lại; không báo khách khi hoàn xong; đối soát tiền mặt quầy để sau; thứ tự Hoàn tiền vé → Chi khiếu nại → Lịch sử → Tổng quan; có nút "Thử hoàn lại qua VNPay" (VNPay dev đang chạy **sandbox** — trước đó tôi đọc nhầm giá trị mặc định `gia_lap` trong code) | **Đã làm trang Hoàn tiền vé** (`nhan-vien/ke-toan/hoan-tien.html`, đăng nhập vai trò `ke_toan` vào thẳng trang này, có chuông thông báo): bảng chờ xử lý / đã hoàn qua VNPay / đã chuyển khoản, tìm theo mã vé / mã đặt chỗ / tên / SĐT; hộp xử lý: thông tin vé + chuyến + giao dịch VNPay, ghi cuộc gọi (bảng `cuoc_goi_hoan_tien`, migration `20261214_1100`, chỉ thêm), thử hoàn qua VNPay (hoàn một phần — loại 03 — khi vé nằm trong giao dịch cả lượt nhiều vé; khóa dòng chống bấm trùng; VNPay đã nhận mà lưu lỗi thì cảnh báo đừng chuyển khoản thêm), xác nhận đã chuyển khoản (4 trường bắt buộc). API `/ke-toan/hoan-tien…`. Thông báo cho kế toán (hủy chuyến, thanh toán không ghi nhận được) bấm vào mở trang này. `vnpay_service.hoan_tien_toan_phan` thêm `mot_phan`, trả cả phản hồi lỗi có chữ ký để báo lý do. |
| 14/12 | Vanh hỏi thống kê quản lý có cần sửa sau khi chuyển hoàn tiền / bồi thường sang kế toán; chốt: doanh thu thuần **chỉ trừ phần hoàn 100% cước** của biên bản khiếu nại, đền bù thêm không trừ | **Đã sửa trang Thống kê quản lý** (`thong_ke_quan_ly_repository.py`, `thong-ke.js`): hoàn cước của biên bản khiếu nại vào `hoan_hang` (ngày lập biên bản, văn phòng đã thu cước) → doanh thu thuần, theo tuyến / điểm / thời gian đều trừ; tab Hoàn tiền: thẻ Hoàn cước hàng = hủy đơn + hoàn cước khiếu nại, thêm thẻ **Bồi thường khiếu nại** (lập trong kỳ: hoàn cước + đền bù) và **Biên bản chờ chi**, bảng **Biên bản khiếu nại hàng chờ chi** (ai đang chuyển khoản); bảng hoàn vé đang chờ thay cột Tài khoản nhận bằng **Tiến độ** (chưa gọi / không nghe máy / hẹn gọi lại / đã có tài khoản / ai đang chuyển); thêm nhãn lý do "Thanh toán không ghi nhận được" (trước hiện mã thô); Việc cần xử lý thêm "Biên bản khiếu nại hàng chờ chi". Kiểm tra trên DB dev (chỉ đọc): hoàn cước hàng 250.000 = hủy 105.000 + khiếu nại 145.000, khớp ở tổng / tuyến / điểm / chuỗi, đền bù 500.000 không trừ; mọi tab chạy được; vẽ tab bằng DOM giả không lỗi. |
| 14/12 | Vanh nhờ thêm dấu "?" ở các mục trang Thống kê quản lý, rê chuột vào đọc mô tả (giống thống kê nhân viên gửi hàng) | **Đã thêm** (`thong-ke.js`, `thong-ke.css`): bảng `GIAI_THICH` tra theo nhãn — mọi thẻ số và tiêu đề khối của 7 tab có dấu "?" (rê chuột hoặc Tab tới), nói rõ công thức, tính theo ngày nào, có phụ thuộc kỳ hay là số hiện tại; ô mô tả sát mép cửa sổ tự mở vào trong; ẩn khi in. Không gắn vào tiêu đề cột bảng (bảng cuộn ngang sẽ cắt ô mô tả). Kiểm tra: vẽ 7 tab bằng DOM giả với số liệu dev — 41 thẻ + 37 khối đều có mô tả, không còn mục thiếu / khóa thừa. |
| 14/12 | Vanh: mã giao dịch chỉ có sau khi chuyển xong; đồng ý thêm nút "Bắt đầu chuyển khoản" để 2 kế toán không chuyển trùng; muốn nhập tài khoản khách đọc qua điện thoại **trước**, kiểm tra lại rồi mới chuyển (đang nhập mà lỡ thoát hộp là mất); hộp chi tiết rộng ngang hơn | **Đã làm:** migration `20261214_1200` (**đã chạy trên DB dev**, chỉ thêm cột): `lich_su_hoan_tien` + `khieu_nai_don_hang` thêm `dang_chuyen_khoan_boi/_luc` (CHECK: cùng có / cùng trống, chỉ khi còn chờ, hoàn vé phải có tài khoản), hoàn vé thêm `tai_khoan_nhap_boi/_luc`. Hoàn vé 3 bước: **lưu tài khoản** (`PUT /ke-toan/hoan-tien/{id}/tai-khoan`, sửa được tới khi bắt đầu chuyển) → **Bắt đầu chuyển khoản** (`POST …/bat-dau-chuyen-khoan`, `nhan_thay` khi người khác đang chuyển) → **Xác nhận đã chuyển khoản** chỉ còn nhập mã giao dịch (chỉ người đang chuyển) hoặc **Thôi, chưa chuyển** (`…/thoi-chuyen-khoan`); đang chuyển thì không sửa tài khoản, không thử hoàn VNPay (chặn cả trong lúc khóa dòng). Khiếu nại: `POST /gui-hang/khieu-nai/{id}/bat-dau-chuyen-khoan`, `…/thoi-chuyen-khoan`, "Đã chi" chỉ người đang chuyển. Bảng thêm cột Chuyển khoản (chưa có tài khoản / đã có / ai đang chuyển). Hộp chi tiết rộng 1180px, 2 cột (trái: thông tin; phải: các bước xử lý dạng thẻ có số bước, tài khoản có nút sao chép), hỏi lại khi đóng mà còn ô nhập dở; thao tác xong vẽ lại hộp vẫn giữ các ô đang gõ dở. |
| 14/12 | Vanh: các khoản hoàn tiền / bồi thường phải bấm vào xem chi tiết (bồi thường xem được biên bản), bỏ nút Xử lý / Chi tiền ở dòng — thao tác nằm trong hộp chi tiết; trạng thái cuộc gọi nhiều màu | **Đã làm:** cả 3 trang bấm vào dòng là mở (bỏ cột nút); trang Lịch sử bấm dòng sang đúng khoản ở trang Hoàn tiền vé (`?khoan=`) / Chi khiếu nại (`?id=`). Kết quả cuộc gọi thành nhãn màu: chưa gọi xám, không nghe máy đỏ nhạt, hẹn gọi lại vàng, **tới giờ hẹn đỏ đậm**, đã lấy được tài khoản xanh (bảng, hộp chi tiết, nhật ký cuộc gọi, nút chọn kết quả). Hộp hoàn vé thêm lý do của chuyến, kênh bán, email, giá vé, giờ thanh toán / hủy. Hộp khiếu nại tải `GET /gui-hang/khieu-nai/{id}/chi-tiet` (mới; quản lý + kế toán; chỉ trả các cột đơn cần cho biên bản): trạng thái, bằng chứng video, khối Đơn hàng (tuyến, chuyến, người gửi / nhận, hàng, cước), nhật ký khiếu nại của đơn, **Xem biên bản** (xem trước khổ giấy) + **In biên bản** (dùng lại `gui-hang/bien-ban-khieu-nai.js`, hàm phụ trợ + CSS chép sang `ke-toan/bien-ban.js` / `bien-ban.css`, in qua iframe riêng). |
| 14/12 | Vanh test xong trang Lịch sử, làm tiếp tổng quan | **Đã làm trang Tổng quan** (`nhan-vien/ke-toan/tong-quan.html`, nay là trang vào sau đăng nhập của `ke_toan`, mục đầu menu): 5 thẻ số (hoàn vé đang chờ, tới giờ hẹn gọi lại / chưa gọi, hoàn lại qua VNPay được, biên bản chờ chi, đã chi tháng này); bảng Việc cần làm (8 khoản, bấm mở thẳng — trang Hoàn tiền vé nhận `?khoan=<id>`); biểu đồ cột chồng đã chi theo ngày + biểu đồ tròn theo nhóm (dùng lại `thong-ke-bieu-do.js` và bảng màu trang Thống kê, chạy lại bộ kiểm tra màu: đạt, màu xanh lá tương phản thấp nên có chú thích + bảng nổi); chi gần đây. API `GET /ke-toan/tong-quan`. |
| 14/12 | Vanh test xong trang Chi bồi thường khiếu nại, làm tiếp lịch sử | **Đã làm trang Lịch sử chi tiền** (`nhan-vien/ke-toan/lich-su.html`): sổ chi chung gộp hoàn vé đã xong (VNPay / chuyển khoản) + bồi thường khiếu nại đã chi; lọc ngày chi xong (giờ VN, mặc định đầu tháng → hôm nay), loại, cách chi, người xử lý (có "Tự động"), tìm theo mã / khách / SĐT / số tài khoản / mã giao dịch; tổng số khoản + tổng tiền, phân trang 50 dòng; **xuất CSV** (UTF-8 có BOM cho Excel, tối đa 10.000 dòng, có dòng tổng). API `GET /ke-toan/lich-su`, `/lich-su/tuy-chon-loc`, `/lich-su/xuat-csv`. |
| 14/12 | Vanh test xong trang Hoàn tiền vé, làm tiếp chi bồi thường khiếu nại | **Đã làm trang Chi bồi thường khiếu nại** (`nhan-vien/ke-toan/chi-khieu-nai.html`, dùng API có sẵn `GET /gui-hang/khieu-nai`, `POST …/da-chi`): bảng Chờ chi / Đã chi, tìm kiếm, hộp chi tiết (đơn, mô tả, hoàn cước + đền bù, tài khoản nhận + sao chép), xác nhận đã chi bằng mã giao dịch. Thông báo lập biên bản cho kế toán nay bấm vào mở thẳng biên bản (`_bao(..., duong_dan_rieng=...)`); danh sách Đã chi xếp vừa chi lên trước. |
| 14/12 | Vanh: làm lưới an toàn tạo khoản hoàn cho kế toán | **Đã làm:** migration `20261214_1000` (thêm lý do `thanh_toan_khong_ghi_nhan`, cột `ma_tham_chieu_vnpay_da_tru` + `ma_giao_dich_cong_da_tru`); IPN / querydr / ReturnURL thành công mà vé hết hạn hoặc đã hủy → mỗi vé 1 khoản hoàn `cho_xu_ly` (chỉ vé `giu_cho` / `het_han` / `da_huy` của đúng giao dịch, số tiền phải khớp), báo mọi kế toán đang hoạt động + khách; cổng gọi lại chỉ tạo / báo 1 lần; lỗi khi tạo không làm hỏng IPN. Trang kết quả thanh toán của khách hiện "Vé không còn giữ được … sẽ hoàn lại toàn bộ". |

**File đã sửa:** `backend/migrations/20261214_1100_cuoc_goi_hoan_tien(.rollback).sql`, `ke_toan_hoan_tien_repository.py`, `ke_toan_hoan_tien_service.py`, `routes/ke_toan.py`, `main.py`, `vnpay_service.py`, `su_co_giua_duong_service.py` (đường dẫn thông báo kế toán), `frontend/nhan-vien/ke-toan/` (`hoan-tien.html`, `nav.js`, `api-client.js`, `auth-check.js`), `dang-nhap.html`, `quan-ly/thong-bao.js` (chuông cho `ke_toan`), test `test_ke_toan_hoan_tien.py` (11 test); `backend/migrations/20261214_1000_hoan_tien_thanh_toan_khong_ghi_nhan(.rollback).sql`, `lich_su_hoan_tien_repository.py` (`tao_hoan_thanh_toan_khong_ghi_nhan`), `thanh_toan_service.py`, `thong_bao_khach_service.py`, `frontend/khach-hang/ket-qua-thanh-toan.html`, test `test_luoi_an_toan_hoan_tien.py` (12 test) + `test_vnpay.py`.

**Kiểm tra bắt đầu chuyển khoản:** DB nháp (đã xóa) 44/44: chưa có tài khoản không bắt đầu được (cả CHECK của DB), lưu tài khoản ghi người nhập, bấm lại giữ giờ bắt đầu, người khác không sửa tài khoản / bắt đầu / xác nhận, VNPay bị chặn và không gọi cổng, nhận thay đổi người + giờ, chỉ người đang chuyển thôi được, xong thì giữ tài khoản + xóa dấu (CHECK chặn dấu trên khoản đã xong); HTTP qua uvicorn tạm: 400 / 409 / 422 / 403 đúng chỗ, khiếu nại tương tự. Giao diện: dựng hộp bằng DOM giả từ dữ liệu thật ở mọi trạng thái, không có `undefined`; unit test 1562 đạt (8 mới), 19 lỗi có từ trước.

**Kiểm tra bấm xem chi tiết:** API chi tiết hoàn vé (dev, chỉ đọc) trả đủ trường mới; `…/chi-tiet` khiếu nại: kế toán + quản lý 200, không tồn tại 404; dựng biên bản bằng Node từ dữ liệu thật: không có `undefined` / `NaN`; 2 unit test mới (1554 đạt, 19 lỗi có từ trước).

**Kiểm tra trang Tổng quan:** API trên DB dev (chỉ đọc) 200, quản lý 403; trên DB nháp (đã xóa) sau khi chi 1 biên bản + chuyển khoản 1 vé: cộng đúng theo ngày / nhóm, việc cần làm bỏ khoản hẹn chưa tới giờ; 1 unit test mới (1552 đạt, 19 lỗi có từ trước).

**Kiểm tra trang Lịch sử chi tiền:** đọc DB dev qua API (chỉ đọc): 6 khoản / 7.080.000đ, 403 với quản lý, 422 loại sai, 400 ngày ngược, CSV có BOM; trên DB nháp (đã xóa) sau khi chi 1 biên bản + chuyển khoản 1 vé: sổ gộp đúng 2 loại, lọc loại / cách / người / tìm mã giao dịch đúng, CSV đúng dòng khiếu nại; 3 unit test mới (1551 đạt, 19 lỗi có từ trước).

**Kiểm tra trang Chi bồi thường khiếu nại:** HTTP qua uvicorn tạm trên DB nháp (đã xóa): kế toán xem 200, quản lý chi 403, mã giao dịch quá ngắn 422, chi 200 → `hoan_tat` + báo nhân viên lập, chi lần 2 400; unit test khiếu nại 47 đạt.

**Kiểm tra trang Hoàn tiền vé:** chạy trên DB nháp (bản sao, đã xóa sau khi thử): ghi cuộc gọi + thứ tự danh sách (tới giờ hẹn lên đầu, hẹn chưa tới xuống cuối), trigger chặn sửa cuộc gọi, chuyển khoản lần 2 bị chặn, khóa dòng khi người khác đang hoàn, lưới an toàn → thử hoàn VNPay (giả cổng) gửi đúng hoàn một phần; HTTP qua uvicorn tạm: 200 / 403 vai trò khác / 422 thiếu mã giao dịch / 409 xử lý lần 2 / 404.

**Kiểm tra lưới an toàn:** toàn bộ unit test 1537 đạt, 19 lỗi có từ trước (test_ve_le, test_thong_bao_khach, test_lich_su_ve, test_vnpay_truy_van); câu INSERT chạy trên DB thật trong transaction rollback (tạo đúng, bỏ vé đã có khoản hoàn / vé đã đi, gọi lại không tạo thêm, số dòng không đổi); IPN qua HTTP chạy bình thường.

**Còn mở:** vé bị trả 2 lần (2 giao dịch cho cùng vé) chưa bắt — hiếm, vướng ràng buộc 1 khoản hoàn / vé; đủ 4 trang kế toán; biên bản khiếu nại ghi sai tài khoản thì kế toán chưa có cách báo lại nhân viên gửi hàng; đối soát tiền mặt quầy để sau; hoàn UC-41 tại quầy / phụ xe chưa báo kế toán.

## 0. `feature/vanh-sua-loi-su-co-xe-chay`: sửa lỗi phần sự cố xe chạy

- **Tạo nhánh từ:** `main` tại `d48ddfe` (PR #76), 12/12.
- **Trạng thái:** chưa commit.

| Thời gian | Việc | Kết quả |
|---|---|---|
| 12/12 | Vanh: bỏ chức năng phụ xe báo thất lạc / hư hỏng hàng, vì hàng có sự cố thì xử lý khiếu nại sau ở nhân viên gửi hàng | **Chốt (Vanh chọn "bỏ hết mọi nơi"):** bỏ UC-28. **Phụ xe:** bỏ nút "Báo thất lạc / hư hỏng đơn này", trang `bao-su-co-hang.html`, mục "Báo cáo thất lạc / hư hỏng" trong chi tiết đơn, nhãn "Đã báo hư hỏng / thất lạc", bộ lọc "Có báo sự cố", cảnh báo khi chất / dỡ, dòng đếm trong tóm tắt chuyến (ô "Báo cáo hàng hư hỏng" đổi thành "Đơn đã dỡ"). **Backend:** bỏ `POST /phu-xe/don-hang/{id}/bao-su-co-hang`, `GET /gui-hang/don-hang/{id}/su-co`, các cột đếm báo cáo trong API đơn / chuyến, file `bao_cao_su_co_hang_repository.py` (không còn dùng). **Gửi hàng:** bỏ nhãn "báo cáo sự cố" ở Hàng đến, hộp cảnh báo khi giao, dòng sự cố trong Thống kê và Excel (Excel thêm dòng "Biên bản khiếu nại"). **Quản lý:** thẻ "Sự cố hàng" đổi thành **"Khiếu nại hàng"** (số biên bản + tiền bồi hoàn), chip theo loại khiếu nại. Bảng `bao_cao_su_co_hang` **giữ nguyên dữ liệu cũ** (9 báo cáo trên dev), không còn đọc / ghi. Kiểm tra: unit 1.460 đạt, 19 lỗi có sẵn từ trước (đã bỏ các test của UC-28); gọi API thật trên dev 14/14 (API cũ trả 404, thống kê / hàng đến / tổng quan chuyến / chi tiết đơn của phụ xe chạy đúng); cú pháp JS các trang đã sửa — **chưa xem trên trình duyệt** |

| 12/12 | Vanh: chuyến xuôi bị hủy giữa đường vì thiên tai, xe quay về; chuyến chiều về đã gán xe theo chu trình nhưng xe không ở đúng nơi để chạy — xử lý thế nào | **Chốt (Vanh):** (1) thêm **"Hủy chuyến (bất khả kháng)"** cho chuyến chưa khởi hành, **chỉ điều độ viên**, bắt buộc lý do; (2) vé đã trả tiền **hoàn 100%**, vé giữ chỗ hủy, **đơn đã chất lên xe trả về văn phòng gửi** chờ chuyến sau; (3) chuyến sau của xe vừa quay về mà xuất phát ở điểm khác → **cảnh báo khẩn** (chỉ báo, không tự xử lý). **Đã làm:** migration `20261212_1000` (cột `huy_truoc_gio_chay_luc`, `ly_do_huy_truoc_gio_chay`, CHECK; thêm loại diễn biến `huy_truoc_gio_chay`); API `POST /dieu-do/chuyen/{id}/huy-truoc-gio-chay`; báo khách, phụ xe, nhân viên văn phòng gửi có hàng bị trả về; việc khẩn `xe_quay_ve_sai_diem` ("Xe … đã quay về … — không chạy được chuyến … từ …: đổi xe, báo hoãn hoặc hủy chuyến") ở trang Gán xe và thẻ chuyến, kèm nút "Chọn xe thay"; nút **"Hủy chuyến (bất khả kháng)"** trên thẻ chuyến chưa xuất phát (Điều hành, Tra cứu) và **trang Gán xe**: nút "Hủy chuyến" nhỏ trên từng chuyến chưa khởi hành của thẻ chu trình + trên việc khẩn "xe quay về" ở mục Cần chú ý (Vanh hỏi "nút hủy ở đâu" vì chuyến ngày mai chỉ hiện ở Gán xe); chuyến đã hủy hiện "Hủy trước giờ chạy lúc … · lý do". Kiểm tra: 14 unit test mới (tổng 1.460 + 14 đạt, 19 lỗi có sẵn); API thật trên bản sao DB (đã xóa) với đúng tình huống trên dev (chuyến xuôi 12/12 20:18 đã hủy quay về, chuyến ngược 13/12 06:00 từ Bắc Hà): cảnh báo khẩn hiện đúng, quản lý bị 403, thiếu lý do bị chặn, hủy → 1 vé hoàn 100%, 1 vé giữ chỗ hủy, 1 đơn trả về văn phòng gửi, khách được báo, hủy lần 2 bị chặn, cảnh báo hết sau khi hủy — **chưa xem trên trình duyệt** |

| 12/12 | Vanh: (1) nút "Hủy chuyến" nhỏ trên thẻ chu trình che mất thông tin → đưa vào hộp chi tiết khi bấm vào chuyến; (2) điều độ viên nhập thông báo / sự cố bằng hộp `alert` / `prompt` khó nhìn → làm thành giao diện; (3) trang Gán xe phải hiện đủ cả chuyến đã qua giờ để quan sát, có phân trang và lọc theo đoạn ngày, mặc định từ hôm nay về sau | **Đã làm:** (1) bỏ nút hủy trên thẻ chu trình và mục Cần chú ý; **bấm vào 1 chuyến → hộp chi tiết chuyến** (dùng chung `dd-chuyen.js` với Điều hành / Tra cứu: xe, phụ xe, hành trình, nút Báo hoãn / Hủy chuyến (bất khả kháng) / Đổi xe…). (2) `hop-thoai.js` mới — hộp hỏi / xác nhận / báo lỗi dùng chung (tiêu đề, dòng giải thích, khung cảnh báo đỏ, ô nhập có bắt buộc, ô giờ, ô tích cam kết cho thao tác không hoàn tác được, nút đỏ); thay **mọi** `prompt` / `confirm` / `alert` ở trang điều độ (báo hoãn, bỏ hoãn, cập nhật tình hình + giờ dự kiến chạy lại, đổi nguyên nhân, cho chạy tiếp, hủy quay về, hủy trước giờ chạy, gỡ xe, trả xe gốc, xe vẫn chạy được, chọn xe khác loại). (3) API mới `GET /dieu-do/danh-sach-chu-trinh` (tu_ngay mặc định hôm nay, den_ngay trống = về sau, tuyến, loại xe, tình trạng, từ khóa, trang, số dòng): lấy mọi chuyến (mọi trạng thái) của chu trình trong đoạn ngày + chu trình còn đang hoãn; lọc + phân trang ở máy chủ; trả số đếm từng chip, loại xe, việc Cần chú ý của cả khoảng. Giao diện: ô **Từ ngày – đến ngày** thay "3 ngày tới" / "Mọi ngày khởi hành", chip mới **"Đã qua giờ"**, chuyến đã chạy hiện nhãn (Đang chạy / Gặp sự cố / Hoàn thành / Đã hủy), chu trình đã qua giờ mờ đi và không có nút thao tác, **phân trang 10 chu trình / trang**; bấm việc Cần chú ý của chu trình ở trang khác vẫn mở được; bấm thông báo nhảy tới chu trình tự chuyển đoạn ngày về đúng ngày đó. Kiểm tra: API trên dev (mặc định, 1 ngày, đã qua giờ, trang 2, tìm biển số, tham số sai → 400); DOM giả 15/15 (gọi API đúng tham số, không còn nút hủy trên thẻ, nhãn trạng thái, phân trang, đổi ngày / chip, bấm chuyến → hộp chi tiết → Hủy chuyến mở hộp nhập, khóa nút tới khi tích cam kết, thiếu lý do bị chặn, gọi đúng API); unit 1.474 đạt (19 lỗi có sẵn) — **chưa xem trên trình duyệt** |

| 12/12 | Vanh: bổ sung thông báo cho các vai trò khi hủy chuyến — cần báo đến ai | **Chốt (Vanh chọn cả 4 nhóm đề xuất):** báo thêm **nhân viên quầy vé điểm đón**, **quản lý**, **kế toán**, **gửi hàng văn phòng nhận + điều độ viên khác cùng tuyến** (khách có tài khoản, phụ xe, văn phòng gửi đã có từ trước). **Đã làm:** `bao_cac_vai_tro_khi_huy` dùng chung cho hủy trước giờ chạy và hủy quay về; chụp danh sách vé + đơn trên xe ngay trước khi hủy (`anh_chup_truoc_khi_huy`); quầy vé nhận danh sách khách vãng lai (tên – SĐT – ghế – mã vé – đã trả hoàn 100% / giữ chỗ đã hủy), điểm đón không có quầy → quầy văn phòng thu tiền → không có thì ghi vào thông báo quản lý; kế toán chỉ nhận khi còn vé chưa hoàn tự động; hủy quay về báo thêm văn phòng gửi (hàng được chở về); không báo lại chính người hủy; lỗi gửi chỉ ghi log. Kiểm tra: bản sao DB (đã xóa) 7/7 người nhận đúng (cả nhánh có / không có quầy vé ở điểm đón), 6 unit test mới cho từng nhánh; unit 1.480 đạt, 19 lỗi có sẵn |

| 12/12 | Vanh: làm real-time cho toàn bộ được không, ưu nhược điểm, có làm chậm hệ thống không → đồng ý Bước 1 (sửa nền) + các màn hình Bước 2 | **Phân tích:** không chậm đáng kể ở quy mô đồ án; rủi ro thật là hạ tầng cũ (1 kết nối / người — tab sau ghi đè tab trước; danh sách kết nối trong bộ nhớ 1 tiến trình; gửi từ luồng API bằng `asyncio.run` và bỏ qua lỗi im lặng; rớt mạng mất tin), tải lại dồn dập, giao diện tự giật khi đang thao tác → chỉ bật ở màn hình vận hành. **Đã làm Bước 1:** `websocket_manager` viết lại (nhiều kết nối / người, đăng ký chủ đề, gộp tín hiệu, gửi về đúng vòng lặp chính, kết nối chết tự gỡ, lỗi ghi log); `/ws` cho kết nối không đăng nhập (chỉ nhận tín hiệu chủ đề) và nhận `{"theo_doi": [...]}`; migration `20261212_1100` trigger `ve` / `chuyen_xe` / `don_hang` → `pg_notify('thay_doi')`; luồng nền `LISTEN` tự nối lại; `frontend/shared/thoi-gian-thuc.js` (gộp 600 ms, hoãn khi đang thao tác, tự nối lại + tải lại sau khi nối lại). **Bước 2:** sơ đồ ghế khách (`dat-ve.js`) và quầy bán vé (`ban-ve.html`) — ghế đang chọn bị người khác lấy thì bỏ và báo; trang Gán xe (theo các tuyến phụ trách, làm mới cả hộp chi tiết; đang chọn xe thì đợi); màn chuyến đang chạy của phụ xe; danh sách lượt vé ở quầy (`tra-cuu-ve.html`, theo văn phòng mình); gửi hàng (Hàng đến / Hàng chờ lâu / Đơn gửi đi, theo văn phòng đang xem). Tài liệu: `ARCHITECTURE.md` mục 6.1. Kiểm tra: backend đầu cuối với WebSocket thật 5/5 (kết nối ẩn danh nhận đúng chủ đề, kết nối theo dõi chuyến khác không nhận, 5 thay đổi gộp 1 tín hiệu, bỏ theo dõi thì thôi nhận); 7 unit test `websocket_manager` (nhiều tab, kết nối chết, chủ đề sai, gộp, gửi từ luồng khác); DOM giả `ThoiGianThuc` 13/13; chạy chính file JS trong Node nối backend dev nhận tín hiệu thật; unit 1.487 đạt, 19 lỗi có sẵn — **chưa xem trên trình duyệt** |

---

## 0a. `feature/vanh-sua-loi-gui-hang`: sửa lỗi vai trò nhân viên gửi hàng

- **Tạo nhánh từ:** `main` tại `ac3a6f1` (PR #73), 09/12. Lúc đầu tên `feature/vanh-hoan-thien-su-co`, đổi tên khi chưa có commit vì Vanh muốn sửa phần gửi hàng trước.
- **Trạng thái:** chưa commit.
- **Dữ liệu DB dev (08/12, Vanh yêu cầu):** đã xóa mọi chuyến khởi hành từ 08/12 trở đi (10 chuyến 08–12/12) cùng 39 vé, 2 đơn hàng gửi và dữ liệu đi kèm (9 thông báo, 1 lịch sử đổi điểm, 8 diễn biến chuyến, 4 lịch sử điểm dừng, 12 lịch sử trạng thái đơn), trong 1 giao dịch; sao lưu trước ở `/tmp/truoc_xoa_chuyen_tu_0812.dump` trong container db.

| Thời gian | Việc | Kết quả |
|---|---|---|
| 09/12 | Vanh: tạo đơn gửi chỉ chọn được loại hàng, chưa ghi được bên trong có gì (VD hàng thông thường là quần áo, giày dép) | **Chốt (Vanh chọn):** bắt buộc nhập; ô chữ + nút gợi ý nhanh. **Đã làm:** cột `don_hang.mo_ta_hang` (migration `20261209_1000_don_hang_mo_ta_hang.sql`, **đã chạy trên DB dev**, chỉ thêm cột — đơn cũ để trống; nhật ký chỉnh sửa nhận thêm trường `mo_ta_hang`). Form tạo đơn: ô "Chi tiết hàng" dưới Loại hàng hóa, nút gợi ý đổi theo loại hàng (thông thường: Quần áo, Giày dép, Đồ gia dụng…; dễ vỡ: Đồ gốm sứ, Điện thoại…; tài liệu; thực phẩm), bấm là nối vào ô bằng dấu phẩy, không lặp; hàng cấm không gợi ý; hộp xác nhận đọc lại chi tiết hàng. Hiện chi tiết hàng ở: bảng đơn gửi + file CSV, hàng đến, hộp giao hàng, chi tiết đơn, biên nhận, nhãn dán, hộp hủy đơn, màn phụ xe (chi tiết chuyến, chất / dỡ hàng, cảnh báo hàng chưa chất, chi tiết đơn). Ô tìm đơn tìm được theo chi tiết hàng. Hộp sửa đơn (đổi tên thành "Sửa thông tin đơn") sửa được chi tiết hàng, không cần lý do, có nhật ký, báo văn phòng còn lại. Tài liệu: `NGHIEP_VU.md` mục 10.1, `DATABASE.md` (`don_hang.mo_ta_hang`, `lich_su_chinh_sua_don`). Unit test 1.403 đạt (19 lỗi có sẵn, thêm 9 bài); **HTTP thật trên bản sao DB (đã xóa) 14/14**; giao diện giả lập 20/20 |
| 09/12 | Vanh: khi tạo đơn in những gì, tờ nào đưa khách, tờ nào dán; kiểm tra 2 tờ đã đủ thông tin chưa; mã vạch là thật hay vẽ cho đẹp | **Trả lời:** biên nhận đưa người gửi, nhãn dán lên kiện; bằng chứng xem trên hệ thống + biên nhận khách giữ (khách soát lại trước khi rời quầy), không in thêm tờ có chữ ký. Mã vạch là Code128 thật (JsBarcode) của mã vận đơn — **giải mã thử bằng ZXing ra đúng mã**; dùng ở ô quét tab Hàng đến (máy quét USB). **Chốt (Vanh):** làm hết mục thiếu, nhiều kiện chọn cách A. **Đã làm:** cột `don_hang.so_kien` (migration `20261209_1100_don_hang_so_kien.sql`, **đã chạy trên DB dev**, đơn cũ = 1); form tạo đơn ô Số kiện (1–99); **mỗi kiện 1 nhãn "KIỆN i/N"** (nhân bản nhãn, mỗi nhãn 1 trang khi in); nhãn thêm "Gửi từ: văn phòng · giờ" và dòng cảnh báo xếp dỡ in to (dễ vỡ / đông lạnh); biên nhận thêm địa chỉ + SĐT văn phòng gửi, nhân viên tiếp nhận (tên + mã), hotline nhà xe (cùng số trang khách), dòng "bản đã chỉnh sửa thông tin đơn"; hộp giao hàng + phiếu bàn giao ghi số kiện, xác nhận "đã kiểm đủ N kiện"; số kiện hiện ở danh sách đơn, hàng đến, CSV, màn phụ xe. API trả thêm `so_kien`, `sdt_diem_gui`, `ten_nhan_vien_gui`, `ma_nhan_vien_gui`. **Phát hiện:** 7/7 văn phòng chưa có `sdt_lien_he` và chưa có màn hình / API nào nhập được → SĐT văn phòng trên biên nhận đang trống. Unit test 1.408 đạt (19 lỗi có sẵn); **HTTP thật trên bản sao DB (đã xóa) 22/22**; giao diện giả lập 38/38 |
| 09/12 | Vanh: văn phòng chưa có số điện thoại → ở vai trò quản lý, tạo điểm đón/trả loại văn phòng thì phải nhập hotline | **Chốt:** văn phòng **bắt buộc** hotline 8–11 chữ số (di động, số bàn có mã vùng, 1900xxxx; khoảng trắng / dấu chấm / gạch tự bỏ); điểm dừng không có hotline (gửi lên cũng bỏ). **Không cần migration** (cột `diem_don_tra.sdt_lien_he` đã có từ `20261004_0900`). **Đã làm:** API tạo / sửa điểm đón/trả nhận và trả `sdt_lien_he`; form quản lý thêm ô "Hotline văn phòng" (chỉ hiện + bắt buộc khi loại là Văn phòng); danh sách hiện "Hotline …" hoặc "Chưa có hotline" (chữ cam) dưới địa chỉ văn phòng; ô tìm kiếm tìm được theo số. Văn phòng cũ chưa có số → lần sửa tiếp theo phải điền. Biên nhận gửi hàng tự hiện SĐT văn phòng gửi khi đã có. Unit test thêm 13 bài (`test_dia_diem_schema.py`); **HTTP thật trên bản sao DB (đã xóa) 13/13**; giao diện giả lập 12/12 |
| 09/12 | Vanh: tab Đơn gửi đi sơ sài, không bấm vào xem chi tiết được; nhờ phân tích danh sách đã đủ thông tin, bố trí hợp lý chưa | **Phân tích:** chỉ đơn hủy có nút xem; thiếu mốc thời gian của trạng thái, chuyến / xe, chuyến gặp sự cố, đơn chờ xếp xe lâu, tuyến; nơi nhận bị lẫn trong dòng SĐT; cột "In lại" chứa cả nút sửa / hủy; nút chỉ có emoji; lọc trạng thái bằng dropdown không có số; không lọc được theo ngày; 10 dòng/trang; có dòng chú thích dưới tiêu đề. **Chốt (Vanh đồng ý toàn bộ đề xuất):** chờ xếp xe quá 24 giờ là cảnh báo; làm cả backend đếm. **Đã làm:** API `GET /gui-hang/don-hang` thêm `tu_ngay`, `den_ngay` (ngày tạo, giờ VN; từ > đến → 400) và `kem_dem=true` trả `dem_theo_trang_thai` (cùng bộ lọc, bỏ lọc trạng thái); mọi API đơn trả thêm `thoi_gian_len_xe` (lần gần nhất sang `da_len_xe`, lấy từ `lich_su_trang_thai_don`). Giao diện: bấm dòng (hoặc Enter) mở hộp Chi tiết đơn dùng chung với Hàng đến — mở từ tab này thì cảnh báo theo góc văn phòng gửi (chờ xếp lâu / chuyến sự cố, hoãn, hủy), thêm dòng Lên xe lúc, Giao lúc, nhân viên tiếp nhận, giờ chạy của chuyến; cột mới: Mã vận đơn (+ dấu "Đã sửa") · Đi tới (văn phòng nhận đậm + tuyến) · Người gửi → Người nhận · Hàng hóa · Cước · **Hành trình** (chờ bao lâu / xe + giờ chạy + giờ lên xe / tới nơi + đã báo người nhận chưa / tồn bao lâu / giao lúc / hủy lúc + lý do + đã hoàn) · Thao tác (nút "Chi tiết" + menu ⋯: in biên nhận, in nhãn (N nhãn), in phiếu hoàn, sửa, hủy); dòng chờ xếp xe > 24 giờ tô vàng, chuyến có vấn đề tô đỏ; hàng chip trạng thái có số thay dropdown; ô Thời gian (Mọi ngày / Hôm nay / Hôm qua / 7 ngày / 30 ngày / Chọn khoảng ngày); 20 dòng/trang; bỏ dòng chú thích; CSV thêm Tuyến, Xe, Lên xe / Tới nơi / Giao lúc. Unit test 1.423 đạt (19 lỗi có sẵn, thêm 3 bài); **HTTP thật trên bản sao DB (đã xóa) 7/7**; giao diện giả lập 29/29 |
| 09/12 | Vanh: xem cả tab Hàng đến & giao hàng, Hàng chờ lâu; 3 tab khó nhìn, bố trí chưa khoa học, màu khó nhìn — làm lại cho đồng bộ, nổi bật thứ cần, theo tông hệ thống | **Phân tích:** mỗi tab 1 kiểu đầu trang (đoạn chú thích dài, bộ lọc nằm lẫn với nút Tải lại); quá nhiều màu không theo ý nghĩa (xanh dương, tím nhạt, cam, vàng, đỏ, xanh lá lẫn lộn, dòng "cần gọi" tô vàng cả loạt); tiền phải thu khi giao nằm lẫn trong ô "Hàng & cước"; nhãn nhiều emoji; Hàng chờ lâu không có hàng hóa / tiền, không tìm / lọc được; bảng Hàng đến 10 dòng/trang; ô tìm không tìm theo chi tiết hàng. **Đã làm (chỉ giao diện, sao lưu bản cũ ở scratchpad `sao_luu_gui_hang_truoc_lam_lai_3_tab`):** 1 khuôn cho 3 tab — tiêu đề có vạch cam + số đơn; **thanh thống kê bấm để lọc** (mẫu `gv-stat` của Quản lý; bấm lại bỏ lọc; ô bằng 0 mờ) thay chip; thanh công cụ cao đều 46px; bảng tiêu đề tím nhạt gạch cam như bảng Quản lý; **bảng màu theo ý nghĩa**: tím = đang trên xe, xanh ngọc = đã ở văn phòng chờ lấy, xanh lá = đã giao / nút Giao, cam = việc nhân viên phải làm & tiền phải thu, đỏ = khẩn (hàng tồn, chuyến sự cố), xám = chờ xếp xe / đã hủy; chỉ dòng khẩn mới tô nền; bỏ đoạn chú thích (quy tắc vẫn ở tooltip ô Việc cần làm + hộp Liên hệ). Hàng đến: ô Hàng đến 5 nhóm (Cần gọi báo, Chờ người nhận lấy, Quá 7 ngày, Hàng tồn, Đang trên xe tới); cột mới Mã · Người nhận (+ tên người gửi) · Hàng hóa · **Thu khi giao** (số tiền cam đậm; trả trước / đã thu thì nhạt) · Tình trạng · Việc cần làm · Thao tác (Giao hàng xanh + Liên hệ; đơn cần gọi thì Liên hệ đứng trước; menu ⋯: Xem chi tiết, Sửa thông tin đơn); tìm theo chi tiết hàng; 20 dòng/trang. Hàng chờ lâu: 3 ô (Quá 7 ngày gọi lại người nhận / Quá 7 ngày gọi người gửi / Hàng tồn quá 14 ngày), ô tìm, thêm cột Hàng hóa (kèm tiền thu khi giao), CSV thêm loại / chi tiết hàng / số kiện. Cả 3 bảng bấm dòng mở Chi tiết đơn, menu ⋯ dùng chung. Giao diện giả lập: 3 tab 30/30, Đơn gửi đi 29/29, chi tiết hàng 35/35 — **chưa xem trên trình duyệt** |
| 09/12 | Vanh: các nút thao tác ở Hàng đến to và bị che → bỏ cột Thao tác; hộp Chi tiết đơn lớn hơn, xem được cả thông tin lẫn lịch sử liên hệ | **Đã làm:** bảng Hàng đến bỏ cột Thao tác, thêm cột **Người gửi** (tên, SĐT, văn phòng gửi); bảng Hàng chờ lâu bỏ cột Thao tác; bấm dòng (hoặc Enter) mở hộp Chi tiết đơn, mọi thao tác (Giao hàng, Sửa thông tin, In lại, Hủy) nằm ở chân hộp. Quét mã + Enter vẫn mở thẳng hộp giao hàng. **Hộp Chi tiết đơn** rộng 1120px, tiêu đề tím có mã vận đơn + trạng thái, 2 cột: trái = người nhận / người gửi (SĐT bấm gọi), hàng hóa & cước, lộ trình, mốc thời gian; phải = khối **Liên hệ người nhận** (chip trạng thái, tóm tắt, lịch sử có màu, form ghi kết quả với lựa chọn có màu, không emoji) + hành trình đơn + lịch sử chỉnh sửa. Hộp Liên hệ riêng đã bỏ (nhúng vào hộp này); đơn đã giao / quản lý xem thì chỉ đọc; đơn xem từ Đơn gửi đi (văn phòng gửi) không có khối liên hệ vì API chỉ cho văn phòng nhận. Đơn gửi đi giữ nguyên cột Thao tác. Giao diện giả lập: liên hệ 27/27, 3 tab 27/27, thống kê 54/54, chi tiết hàng 35/35, đơn gửi đi 29/29 — **chưa xem trên trình duyệt** |
| 09/12 | Vanh: mã QR để khách quét bằng điện thoại theo dõi trạng thái đơn (nhánh `feature/vanh-qr-tra-cuu-don-hang`) | **Chốt (Vanh):** QR in trên **cả biên nhận lẫn nhãn từng kiện**; đường dẫn `https://project1-he-thong-quan-ly-nha-xe-kh.vercel.app/khach-hang/tra-cuu-don.html?ma=<mã vận đơn>`. **Đã làm:** thư viện `qrcode-generator` 1.4.4 (MIT) đặt ở `gui-hang/vendor/` (máy quầy không cần Internet), `ma-vach.js` thêm `veMaQr`, `duongDanTraCuuDon`, `layMaVanDonTuChuoi`; **sau đó Vanh chốt bỏ hẳn mã vạch, chỉ giữ QR** ở cả 4 loại giấy in (biên nhận: QR ngay dưới mã vận đơn ở đầu phiếu; nhãn kiện: QR to bên trái + mã vận đơn chữ to + KIỆN i/N bên phải; phiếu bàn giao; phiếu hủy), trang gửi hàng không còn nạp JsBarcode (file vẫn giữ vì quầy vé dùng); ô quét ở Hàng đến nhận cả mã vận đơn lẫn đường dẫn QR (máy quét 2D). API công khai `GET /gui-hang/tra-cuu/{ma}` trả thêm `thoi_gian_len_xe`, `thoi_gian_huy`, `sdt_diem_nhan`, `ten_loai_hang`, `so_kien` — vẫn **không** có tên / SĐT người gửi, người nhận, cước (2 unit test chặn). Trang khách mới `khach-hang/tra-cuu-don.html` (+ `.js`, `.css`): ô nhập mã, nhãn trạng thái, 4 bước hành trình (nhận gửi → lên xe → tới văn phòng nhận → đã giao; đơn hủy 2 bước), nơi nhận hàng + điện thoại văn phòng bấm gọi; chân trang khách thêm liên kết "Tra cứu đơn gửi hàng". Kiểm tra: unit test schema 40/40; QR trên biên nhận, 3 nhãn, phiếu bàn giao, phiếu hủy **giải mã lại bằng ZXing đúng đường dẫn**; trang khách 15/15; HTTP thật API công khai — **chưa xem trên trình duyệt / chưa quét bằng điện thoại thật** |
| 09/12 | Vanh: xử lý khiếu nại khi người nhận thấy hàng thiếu / hỏng bên trong kiện (nhánh `feature/vanh-xu-ly-su-co-don-hang`) | **Chốt (Vanh) và đặc tả `KHIEU_NAI_DON_HANG_GUI.md`:** chỉ khiếu nại của người nhận tại văn phòng nhận; **phải có đủ video đóng hàng + mở hàng** lúc lập (không bổ sung sau, mở hàng không cần quay tại quầy); hạn **72 giờ** kể từ lúc giao; nhân viên gửi hàng lập + quản lý xác nhận (= nhà xe nhận lỗi); **hoàn 100% cước + đền bù thêm** (bên ngoài quyết, quản lý nhập) cho người đến khiếu nại; **kế toán chuyển khoản một khoản gộp**, không tiền mặt, không đụng két; chưa có kế toán thì "Chờ chi", quản lý không bấm thay; thiếu video → không lập biên bản nhưng ghi 1 dòng lịch sử đơn. **Đợt 1 đã làm:** migration `20261209_1200_khieu_nai_don_hang.sql` (2 bảng, ràng buộc CHECK bắt buộc đủ 2 video và đủ thông tin theo trạng thái, chỉ mục duy nhất từng phần chống lập trùng); API `/gui-hang/don-hang/{id}/khieu-nai` (xem, lập, ghi "chưa đủ điều kiện"), `/gui-hang/khieu-nai` (danh sách), `/xac-nhan`, `/khong-xac-nhan` (quản lý), `/da-chi` (chỉ `ke_toan`); thông báo kèm đường dẫn mở thẳng đơn; khối **Khiếu nại** trong hộp Chi tiết đơn (form lập biên bản có 2 ô tick bắt buộc, quản lý xác nhận / không xác nhận tại chỗ); `?don=<mã>` mở thẳng chi tiết. Chưa làm: nhãn trong danh sách, danh sách chờ xác nhận, thống kê (đợt 2); trang kế toán (đợt 3). Kiểm tra: **38 unit test mới (tổng 1.466 đạt, 19 lỗi có sẵn)**; **API thật trên bản sao DB (đã xóa) đủ vai trò / trạng thái, hai quản lý bấm cùng lúc chỉ một người thành công**; DOM giả 37/37; migration đã chạy trên DB dev. **Sửa cùng ngày (Vanh nhắc lại):** lập biên bản = đã giải quyết bên ngoài, quản lý đã đồng ý, nhà xe nhận lỗi → **bỏ hẳn bước quản lý xác nhận / không xác nhận** (migration `20261209_1500`, bỏ API `/xac-nhan`, `/khong-xac-nhan`), **đền bù thêm nhập ngay trong form lập**, biên bản đi thẳng "Chờ kế toán chuyển khoản", thông báo kế toán. Thêm **in biên bản A4** như văn bản thật (số biên bản `KN-YYYYMMDD-NNNN`, CCCD/CMND người khiếu nại, số tiền bằng chữ, ký 3 bên; migration `20261209_1400`). Tab **Hàng đến & Giao hàng** thêm thẻ **"Đã giao"** (mọi đơn đã giao, `GET /gui-hang/hang-da-giao`) và lọc **từ ngày – đến ngày** cho toàn danh sách. Kiểm tra lại: 47 unit test khiếu nại (tổng 1.475 đạt, 19 lỗi có sẵn), API thật trên bản sao DB 11/11 — **chưa xem trên trình duyệt** |
| 09/12 | Vanh: thiết kế lại phần liên hệ để nhân viên nhìn danh sách Hàng đến là biết đơn nào đã gọi, chưa gọi | **Chốt (Vanh):** không đặt mốc "gọi lại sau X giờ" (đã báo thì 1–vài ngày sau mới gọi lại), không làm nút ghi nhanh trên dòng; 2 quy tắc phụ (báo quản lý chỉ khi đã gọi người gửi không được; báo quản lý bắt buộc ghi chú) **chưa chốt**. **Đã làm:** API đơn trả thêm `so_lan_goi_nguoi_nhan`, `so_lan_khong_duoc_nguoi_nhan`, `so_lan_goi_nguoi_gui`, `so_lan_khong_duoc_nguoi_gui`, `lan_goi_cuoi_*`, `thoi_gian_bao_duoc`, `nhan_vien_bao_duoc`, `ghi_chu_bao_duoc` (tính từ lúc hàng tới hoặc lần sửa SĐT người nhận gần nhất; không cần migration); Hàng đến: nhóm "Cần gọi báo" tách thành **Chưa gọi lần nào** (đỏ) và **Gọi chưa được** (cam), cột "Việc cần làm" thành **Liên hệ** (chip 3 trạng thái, lần gọi cuối của ai lúc nào, đã báo thì kèm người báo + ghi chú hẹn, quá 7 ngày / hàng tồn kèm lần gọi người gửi), thứ tự chưa gọi → gọi chưa được (lần cuối lâu nhất trước) → quá 7 ngày → đã báo; modal Liên hệ: tóm tắt các lần gọi + lịch sử lên trước form, lịch sử có màu; liên kết "Chưa gọi báo" ở trang Thống kê vẫn lọc cả 2 nhóm. DB dev sinh lại đơn (có đơn chưa gọi lần nào). Giao diện giả lập 17/17 (+ các bài cũ vẫn đạt); **chưa xem trên trình duyệt** |
| 09/12 | Vanh: sao Thống kê gửi hàng không làm giao diện giống Thống kê của quản lý | **Đã làm:** tab Thống kê của nhân viên gửi hàng dùng lại giao diện trang quản lý (như quầy vé): nạp `quan-ly/thong-ke.css` + `quan-ly/thong-ke-bieu-do.js`; thanh chọn kỳ dạng nút bo tròn Ngày / **Tuần** (mới) / Tháng / Năm / Tùy chọn, ◀ nhãn kỳ ▶, nút Hiện tại, In báo cáo, Xuất Excel; 8 thẻ số `tkq-the` (thẻ chính = Tiền mặt thu tại quầy, nhãn ▲▼ rê chuột thấy số kỳ so sánh); khối "Lúc này" thành danh sách kiểu "Cần xử lý" (bấm mở danh sách đã lọc, đếm số việc); biểu đồ vẽ bằng BD (sản lượng, tiền mặt cột chồng, vành khuyên cách trả cước + nhãn hoàn / còn trong két, 3 thanh ngang phân bổ, tiền theo nhân viên); bảng đối soát `tkq-bang`. Bỏ dải tiền mặt và ô chọn ngày/tháng/năm cũ. Bản in giữ biểu đồ cũ (vẽ theo bề rộng cố định). Sao lưu bản trước ở scratchpad. Giao diện giả lập 52/52 (+ 3 tab 30/30, Đơn gửi đi 29/29, chi tiết hàng 35/35) — **chưa xem trên trình duyệt** |
| 09/12 | Vanh: phân tích trang Thống kê đã đủ thông tin chưa → làm cả 2 đợt đề xuất | **Phân tích:** chỉ đếm số đơn + tiền mặt; thiếu tiền chưa thu, cước phát sinh, tốc độ xử lý, phân bổ (đi đâu, hàng gì, vì sao hủy), chất lượng (sửa đơn, sự cố), số đơn theo nhân viên, so với kỳ trước; số "lúc này" lẫn với số "trong kỳ" phải chú thích; ô không bấm được; dòng tổng đối soát trống 2 cột; nhiều dòng chú thích. **Đã làm:** API `/gui-hang/thong-ke` thêm `so_don_cho_xep_qua_24h`, `so_don_cod_cho_thu`, `tien_cod_cho_thu`, `cuoc_phat_sinh`, `tong_kg_gui`, `tong_kien_gui`, `so_don_len_xe`, `tb_gio_cho_xep_xe` (tạo → lên xe lần đầu, theo `lich_su_trang_thai_don`), `tb_gio_cho_lay`, `so_don_giao_trong_7_ngay`, `so_don_bi_sua`, `so_bao_cao_su_co`; API mới `GET /gui-hang/thong-ke-phan-bo` (theo văn phòng nhận, loại hàng, lý do hủy, sự cố theo loại, số đơn tiếp nhận / giao từng nhân viên). Giao diện: khối **Lúc này** 8 ô bấm mở đúng tab đã lọc (Chờ xếp xe → Đơn gửi đi; Chưa gọi báo / Chờ lấy / Quá 7 ngày / Sắp tới / Cước sẽ thu → Hàng đến; Hàng tồn → Hàng chờ lâu); khối **Trong kỳ** 8 thẻ kèm ▲▼% so kỳ trước (xanh = tốt, đỏ = xấu; kỳ đang chạy so cùng số ngày, VD 1–9/12 với 1–9/11); 3 biểu đồ mới (gửi đi đâu, loại hàng, lý do hủy); bảng đối soát thêm cột Tiếp nhận, Giao, dòng tổng đủ cột, người chỉ có đơn không cầm tiền vẫn có dòng; bỏ hết dòng chú thích; Excel thêm cột kỳ trước + trang "Phân bổ", bản in thêm bảng phân bổ + biểu đồ gửi đi đâu. Unit test 1.426 đạt (19 lỗi có sẵn, thêm 3 bài); **HTTP thật trên bản sao DB (đã xóa) 18/18** — đối chiếu từng chỉ số với SQL viết tay; giao diện giả lập 32/32 (+ 3 tab 30/30, Đơn gửi đi 29/29, chi tiết hàng 35/35) — **chưa xem trên trình duyệt** |

---

## 0b. `feature/vanh-sua-loi-quay-ve` (PR #73): sửa lỗi vai trò nhân viên quầy vé

- **Tạo nhánh từ:** `main` tại `3b78fe1` (PR #72), 08/12.
- **Trạng thái:** đã merge (#73).

| Thời gian | Việc | Kết quả |
|---|---|---|
| 08/12 | Vanh: quầy tra vé theo SĐT thấy cả vé khách đang thao tác dở trên web, kể cả vé khách đã bấm ✕ bỏ | **Đã sửa** (dưới) |
| 08/12 | Vanh: vé online "trả tại quầy" chỉ thu được tiền mặt; quá giờ khởi hành là không thu được nữa, kể cả khi xe trễ chưa đi | **Chốt:** quầy chọn tiền mặt hoặc chuyển khoản (khách quét QR tài khoản nhà xe ngoài hệ thống, nhân viên kiểm tra nhận đủ rồi xác nhận); thu được tới khi xe rời điểm đón. **Đã sửa** (dưới) |
| 08/12 | Vanh: hotline do nghiệp vụ bên ngoài quyết định cho đặt 1 hay nhiều vé, mọi vé đặt qua hotline đều thanh toán tại quầy | **Chốt:** hotline chỉ giữ chỗ — bỏ link VNPay, bỏ đặt cọc. **Đã sửa** + `NGHIEP_VU.md` (mục 8.4 điểm 2–3, UC-09, UC-11) |
| 08/12 | Vanh: kết quả tra SĐT trộn vé nhiều lượt, không có giờ đặt, không xem được chi tiết vé; nút thu tiền lặp ở từng vé | **Đã sửa:** nhóm theo mã đặt chỗ, lượt mới nhất ở trên; đầu lượt ghi giờ đặt, kênh, số vé, tổng tiền, số cần thu + nút Thu tiền mặt / Thu chuyển khoản / In cả lượt / Hủy giữ chỗ (thu 1 lần cho cả lượt); bấm vào vé mở hộp chi tiết (giờ đặt, kênh, hình thức, phương thức, giờ thanh toán, hoàn tiền + mẫu vé). File `tra-cuu-ve.html`, `ticket-detail-modal.js` (thêm `xemVe`), `style.css`. Giao diện giả lập 14/14 |
| 08/12 | Vanh: tab Tra cứu không tìm thì trống; muốn xem toàn bộ vé mới nhất trước, có phân trang và bộ lọc | **Đã làm lại trang:** mở là hiện mọi lượt vé của văn phòng (mới đặt nhất trước, 10/20/50 lượt mỗi trang); 1 ô tìm theo tên (gõ không dấu được) / SĐT (một phần) / mã đặt chỗ / mã vé, tự tìm khi gõ; lọc ngày đặt hoặc ngày khởi hành (từ – đến, nút Hôm nay / Ngày mai / 7 ngày qua), kênh đặt, phương thức (tiền mặt / chuyển khoản tại quầy / VNPay); tab trạng thái kèm số lượt (chờ thanh toán, đã thanh toán, đã lên / xuống xe, không đến, đã hủy, hết hạn). Lọc theo lượt: lượt khớp khi có ít nhất 1 vé khớp, hiện đủ vé của lượt. Bỏ khung trạng thái hoàn tiền riêng — tình trạng hoàn ghi ngay dưới vé và trong hộp chi tiết. API mới `GET /quay-ve/luot-ve` (`quay_ve_repository.danh_sach_luot`, `ve_cua_cac_luot`; `quay_ve_service.danh_sach_luot`), API `tra-cuu` cũ giữ nguyên cho trang khác. Unit test 1.385 đạt (19 lỗi có sẵn, thêm `test_quay_ve_danh_sach_luot.py` 4 bài); HTTP thật trên DB dev (chỉ đọc) 9/9; giao diện giả lập 20/20 |
| 08/12 | Vanh: chưa nhìn ra vé đặt online / hotline / tại quầy, chưa biết nhân viên nào tiếp nhận, nhân viên nào thu tiền | **Đã làm:** đầu lượt có nhãn màu theo kênh (Đặt online xanh dương, Mua tại quầy xanh lá, Đặt qua hotline cam) + "Tiếp nhận: tên (mã NV)" (online ghi "Khách tự đặt online"); dòng vé ghi phương thức + người thu ("Tiền mặt · thu bởi …", VNPay "khách tự trả"); hộp chi tiết thêm "Nhân viên tiếp nhận", "Người thu tiền", phương thức tách VNPay. Backend: truy vấn vé quầy lấy thêm `nhan_vien_thu` (`ve.nhan_vien_thu_id`). HTTP thật trên DB dev (chỉ đọc) đúng; giao diện giả lập 22/22; unit test 1.385 đạt (19 lỗi có sẵn) |
| 08/12 | Vanh: bấm "Hủy giữ chỗ" là hủy cả lượt; muốn chọn vé nào hủy vé đó | **Đã làm:** nút mở hộp liệt kê các vé giữ chỗ hủy được của lượt (ghế, mã vé, chuyến, điểm đón → trả, giá), tích chọn từng vé hoặc "Chọn tất cả", hiện số vé + tổng tiền, nút "Hủy N vé đã chọn". Vé đã thanh toán trong lượt giữ nguyên (trước đây lượt có vé đã trả thì không hủy được vé nào). API `POST /quay-ve/dat-cho/{ma}/huy` nhận thêm `ve_ids` (bỏ trống = mọi vé giữ chỗ hủy được), trả `ghe_da_huy`. Unit test 1.390 đạt (19 lỗi có sẵn, thêm 5 bài); **HTTP thật trên bản sao DB (đã xóa) 10/10**; giao diện giả lập 26/26 |
| 08/12 | Vanh: chưa rõ tuyến, chiều đi / về; mã hiển thị to quá, thông tin quan trọng khó nhìn | **Đã bố trí lại bảng:** cột Ghế (số ghế to, mã vé nhỏ) · Tuyến / điểm đón → trả (tên tuyến theo đúng chiều, VD chiều về "Bắc Hà → TP. Hà Nội", nhãn Chiều đi / Chiều về, mã chuyến nhỏ) · Giờ đón (giờ to + thứ, ngày; nếu văn phòng không phải điểm đầu thì ghi thêm giờ xe xuất bến) · Giá vé · Trạng thái (+ phương thức, người thu, hoàn tiền) · Thao tác. Đầu lượt: tên + SĐT khách to, nhãn kênh; mã đặt chỗ, giờ đặt, người tiếp nhận chữ nhỏ; tổng tiền / cần thu bên phải. Bỏ cột Khách ở từng vé (trùng đầu lượt); vé hủy / hết hạn làm mờ, gạch ngang. Hộp chi tiết thêm Chiều, Giờ đón tại văn phòng. Backend lấy thêm `c.chieu`, `ma_tuyen`. Giao diện giả lập 28/28; unit test 1.390 đạt (19 lỗi có sẵn) |
| 08/12 | Vanh: thêm đổi điểm đón / trả cho khách, sửa riêng từng vé trong mã đặt chỗ | **Chốt (Vanh chọn):** chỉ đổi trong cùng khu vực (giá giữ nguyên), đổi được cả điểm đón (văn phòng cùng khu vực) lẫn điểm trả, vé giữ chỗ / đã thanh toán, chuyến chưa khởi hành, có lưu lịch sử. **Đã làm:** nút "Đổi điểm" ở từng vé → hộp chọn điểm đón / trả (kèm giờ dự kiến, đánh dấu điểm hiện tại; đổi điểm đón thì báo vé chuyển sang quầy văn phòng đó) → báo kết quả + nhắc in lại vé. Hộp chi tiết vé hiện "Lịch sử đổi điểm đón / trả" (lúc nào, cũ → mới, nhân viên). Migration `20261208_1000_lich_su_doi_diem_ve.sql` (**đã chạy trên DB dev**); API `GET /quay-ve/ve/{id}/diem-co-the-doi`, `POST /quay-ve/ve/{id}/doi-diem`, `GET /quay-ve/ve/{id}/lich-su-doi-diem`; `ve_lock_repository.doi_diem_ve` khóa chuyến + vé, kiểm khu vực, thứ tự lộ trình, ghế trống trên đoạn mới. Tài liệu: `NGHIEP_VU.md` (mục 6 ngoại lệ, 8.4 điểm 5), `DATABASE.md` mục 4.2. Unit test 1.397 đạt (19 lỗi có sẵn, thêm 7 bài); **HTTP thật trên bản sao DB (đã xóa) 15/15**; giao diện giả lập 32/32 |
| 08/12 | Vanh: quầy chỉ thấy vé đón tại văn phòng mình là không hợp lý — gọi hotline thì khách không biết gọi tới văn phòng nào | **Chốt (Vanh):** thu tiền và in vé chỉ tại văn phòng khách chọn làm điểm đón; nhân viên văn phòng A đặt hộ mà đón ở văn phòng B thì vẫn ghi người đặt là nhân viên A để truy xuất. **Đã làm:** việc từ xa (tra cứu, xem chi tiết, hủy giữ chỗ, đổi điểm, hủy nhận hoàn, lịch sử đổi điểm) áp dụng cho vé mọi văn phòng; thu tiền / in vẫn chỉ văn phòng điểm đón. Tab Tra cứu thêm bộ lọc "Điểm đón: Văn phòng của tôi / Tất cả văn phòng" (gõ từ khóa thì tự chuyển sang Tất cả), vé đón nơi khác có nhãn "Quầy khác" và không hiện nút thu / in. Trang Bán vé thêm nút chuyển "Bán tại quầy / Đặt qua hotline": hotline chọn được điểm đi bất kỳ và văn phòng đón bất kỳ trên chuyến (ở bước điểm đón / trả), đổi văn phòng đón thì tải lại điểm trả + sơ đồ ghế theo đoạn mới; xác nhận và thông báo ghi rõ khách trả tiền tại quầy nào. API: `GET /quay-ve/luot-ve?pham_vi=tat_ca`, `GET /quay-ve/khu-vuc?kenh=hotline`, `GET /quay-ve/chuyen/{id}/diem-don`, `tim-chuyen` / `diem-tra` / `so-do-ghe` nhận `kenh` + `diem_don_id`; bán tại quầy với điểm đón khác văn phòng mình bị chặn (403). Tài liệu: `NGHIEP_VU.md` mục 8.4 (phạm vi theo văn phòng, điểm 2), UC-09 nhánh hotline, UC-11. Unit test 1.397 đạt (19 lỗi có sẵn, sửa 14 bài theo quy tắc mới); **HTTP thật trên bản sao DB (đã xóa) 20/20**; giao diện giả lập: Tra cứu 35/35, Bán vé hotline 17/17 |
| 08/12 | Vanh: thông tin tài khoản nhân viên quầy vé thiếu mã nhân viên, chưa đổi được họ tên và SĐT | **Đã làm** (chỉ giao diện, API `GET/PUT /auth/toi` có sẵn): hộp "Thông tin tài khoản" thêm Mã nhân viên; nút sửa cạnh Họ và tên / Số điện thoại (Enter để lưu, Esc thoát sửa, lỗi hiện ngay dưới ô; SĐT hiện dạng đã chuẩn hóa); đổi tên thì thanh bên cập nhật ngay; thêm Đổi mật khẩu như các vai trò khác; Tab đi vòng trong hộp (trước đây Tab luôn nhảy về nút Đóng). File `quay-ve/nav.js`, `style.css`. Giao diện giả lập 16/16; API thật trên DB dev: `/auth/toi` trả mã QV0001, PUT cho vai trò quầy vé trả 200 |
| 08/12 | Vanh: quầy vé có cả trang Tổng quan lẫn Thống kê là thừa; Thống kê sơ sài, chưa nhìn được tổng quát | **Chốt (Vanh đồng ý mọi đề xuất):** gộp thành 1 trang Thống kê 3 tab (Tổng quan · Thu tiền & đối soát · Bán vé), đăng nhập vào tab Tổng quan; tiền tính theo ngày thu; phạm vi Cả văn phòng / Của tôi; cùng văn phòng xem được số của nhau; giờ cao điểm + xuất Excel; thêm cột `ve.van_phong_thu_id`; bảng chi tiết trùng thì bấm sang Tra cứu đã lọc. **Đã làm:** API `GET /quay-ve/thong-ke/{tong-quan|thu-tien|ban-ve}` + `GET /quay-ve/thong-ke/khoan-thu` (`thong_ke_quay_repository.py`, `thong_ke_quay_service.py`); bỏ API cũ `thong-ke`, `lich-su-ban-ve`, `ve-theo-trang-thai`, `bieu-do-doanh-thu`, `ve-cho-thanh-toan`, `ve-da-huy` cùng 3 file test cũ; migration `20261208_1100_ve_van_phong_thu.sql` (**đã chạy trên DB dev**, đã sao lưu trước: 6/6 vé quầy đã thu được điền); `index.html` chỉ còn chuyển sang `thong-ke.html`; menu bỏ Tổng quan; Tra cứu nhận `?tu_khoa=&pham_vi=&trang_thai=` trên địa chỉ; tìm theo mã chuyến. Dùng lại biểu đồ + giao diện trang thống kê quản lý. Tài liệu: `NGHIEP_VU.md` mục 8.4 điểm 6, `DATABASE.md` (`ve.van_phong_thu_id`). Unit test 1.395 đạt (19 lỗi có sẵn, thêm `test_thong_ke_quay.py` 12 bài); **HTTP thật trên bản sao DB (đã xóa) 30/30**; giao diện giả lập 33/33 (dữ liệu thật từ DB dev) |

**Quầy chỉ thấy vé đã chốt**
- **Nguyên nhân:** vé online được tạo ngay khi khách bấm "Tiếp tục" (khóa ghế) nên tra SĐT ra cả vé đang trong giỏ / đã bỏ.
- **Sửa:** điều kiện chung `VE_DA_CHOT` = `han_giu_cho_den IS NULL OR kenh_ban IS NOT NULL` (vé online chốt xong thì xóa hạn giữ; vé quầy / hotline luôn có kênh bán). Áp cho tra cứu, danh sách chờ thu tiền, thống kê quầy, danh sách vé hủy, lọc theo trạng thái. Lịch sử hoàn tiền giữ nguyên.

**Thu tiền tại quầy: tiền mặt hoặc chuyển khoản**
- Mỗi lượt chờ thu có 2 nút **"Thu tiền mặt"** / **"Thu chuyển khoản"**; hộp xác nhận ghi tổng tiền, số vé (chuyển khoản: "đã kiểm tra tài khoản nhà xe nhận đủ…"). Bỏ nút tạo QR VNPay tại quầy.
- **Không chặn theo giờ khởi hành:** thu được khi vé còn `giu_cho` và chuyến chưa `hoan_thanh` / `da_huy`. Lượt khách đang trả VNPay online (vé thanh toán ngay) thì quầy không thu.
- **Bán trực tiếp tại quầy:** chọn tiền mặt / chuyển khoản, vé `da_thanh_toan` ngay; không còn "trả sau".

**Hotline chỉ giữ chỗ**
- Vé hotline luôn `giu_cho`, `thanh_toan_tai_quay`, không đặt cọc, không hạn giữ; không giới hạn số vé / tổng tiền. Gửi hotline kèm tiền mặt / chuyển khoản bị chặn.
- API `ban-ve` không còn trả `can_dat_coc`, `so_ve_dat_coc`, `tien_dat_coc`; tra cứu không còn `co_the_tao_qr`.

- **File:** `backend/app/repositories/quay_ve_repository.py`, `ve_lock_repository.py` (`tao_ve_quay`), `services/quay_ve_service.py` (`ban_ve`, `thu_tien`, `_dung_ve`), `services/dat_ve_service.py` (bỏ `so_ve_coc_hotline`); `frontend/nhan-vien/quay-ve/ban-ve.html`, `tra-cuu-ve.html`; test `test_quay_ve_khach_hang_theo_sdt.py` (sửa 1, thêm 10).
- **Kiểm tra:** unit test 1.381 đạt (19 lỗi có sẵn); **HTTP thật trên bản sao DB (đã xóa) 20/20** — bán quầy tiền mặt / chuyển khoản → đã thanh toán, "trả sau" bị chặn; hotline 3 vé > 600.000đ → giữ chỗ, không cọc; hotline kèm tiền bị chặn; vé khách đang thao tác online không hiện ở quầy, chọn tại quầy xong mới hiện; thu chuyển khoản vé hotline; chuyến quá giờ nhưng chưa chạy vẫn thu được; chuyến hoàn thành bị chặn; phương thức lạ bị chặn; thống kê đếm chuyển khoản. Đọc DB dev (chỉ đọc): khách Cường 13 vé → còn 2 vé đã chốt. **Chưa xem trên trình duyệt thật.**
- **Còn để lại:** API / service tạo QR VNPay tại quầy cũ (`tao_link_thanh_toan_dat_cho`, `xac_nhan_vnpay_sandbox`) không còn giao diện nào gọi — có thể dọn sau.

---

## 0c. `feature/vanh-sua-loi-su-co` (PR #72): sửa lỗi xử lý sự cố

- **Tạo nhánh từ:** `main` tại `64ef1dd` (PR #71), 07/12.
- **Trạng thái:** đã merge (PR #72), 08/12.

| Thời gian | Việc | Kết quả |
|---|---|---|
| 07/12 | Dọn DB dev để Vanh test lại: xóa 6 chuyến chưa khởi hành 01–02/12 (không vé, không hàng) | Giữ 142 chuyến hoàn thành + 1 chuyến demo đã hủy. Đã sao lưu. Chỉ DB dev |
| 07/12 | Vanh: phụ xe cập nhật hành trình nhưng cột "Đang chạy" của điều độ viên không nhảy real-time, phải tải lại | **Đã làm** (dưới) |
| 07/12 | Vanh: gặp sự cố thì phụ xe không còn xem được thông tin chuyến | Nguyên nhân: trang ẩn hẳn khối Hành trình, hàng trên xe khi `gap_su_co`. **Đã làm** cùng quy tắc mới (dưới) |
| 08/12 | Vanh: khách đặt nhiều vé > 600.000đ không chọn được thanh toán tại quầy; chọn VNPay lại thành đặt cọc nên không trả hết được | Nguyên nhân: code làm ngược đặc tả (`NGHIEP_VU.md` mục 3.4, UC-05 nhánh B ghi cọc khi chọn **tại quầy**). **Đã sửa** (dưới) |
| 07/12 | Vanh bàn lại nghiệp vụ sự cố giữa đường | **Chốt:** lỗi nhà xe — khách chỉ được hủy nhận hoàn 100% khi xe dừng từ ≥ 2 tiếng (tính từ giờ xe dừng; áp dụng cả khách trên xe lẫn khách chờ điểm đầu / điểm sau; **phụ xe thao tác tại chỗ**), chưa đủ 2 tiếng mà vẫn xuống thì không hoàn; **bỏ hoàn sau 3 tiếng** (khách chờ tiếp không hoàn). Khách quan — không hoàn, khách tự xuống là quyền của họ; không đi tiếp được thì **hủy chuyến, xe quay về theo lộ trình**, trả khách về đúng điểm đã lên, trả hàng về đúng văn phòng gửi, hoàn 100% vé chưa tới nơi. **Đã sửa `NGHIEP_VU.md`** (mục 4, 5, 7, 8.2 điểm 7, 8.6 điểm 4, UC-19, UC-41, ma trận) **+ sơ đồ AD_UC19, AD_UC41, sơ đồ lớp**. Vanh duyệt → **đã code** (dưới) |

**Đặt cọc theo loại hình thanh toán (08/12)**
- **Trước:** lô ≥ 2 vé, tổng > 600.000đ → khóa lựa chọn "Thanh toán tại quầy"; chọn VNPay thì chỉ nửa số vé trả VNPay, nửa còn lại thành tại quầy — khách muốn trả hết không được.
- **Sau (đúng đặc tả):** chọn **VNPay** → trả hết mọi ghế được tích, không bao giờ cọc. Chọn **tại quầy** + lô thuộc diện cọc → `floor(số vé × 50%)` ghế đầu theo thứ tự ghế trả VNPay trong 5 phút, còn lại trả tại quầy (luồng cọc cũ giữ nguyên, chỉ đổi lối vào). Khách bị hạn chế (`khoa_thanh_toan_tai_quay`) vẫn chỉ được VNPay. Màn thanh toán chỉ hiện dòng "Cần đặt cọc…" khi đang chọn tại quầy, đổi loại hình thì tính lại.
- **Thông báo trước khi thanh toán tại quầy (Vanh bổ sung):** "Thanh toán tại quầy" luôn chọn được (kể cả tài khoản bị hạn chế); bỏ các dòng chữ cọc / hạn chế ở phần tổng tiền. Bấm "Thanh toán" với tại quầy mà: tài khoản bị hạn chế → hộp "Không thể thanh toán tại quầy" (Quay lại / Thanh toán VNPay — chuyển sang VNPay trả hết); đơn phải cọc → hộp "Đơn cần đặt cọc" ghi số vé, ghế, số tiền trả VNPay trước và ghế trả tại quầy (Quay lại / Đồng ý đặt cọc). Chỉ khi khách đồng ý mới gửi lên máy chủ và bắt đầu đếm ngược 5 phút. Giao diện giả lập 14/14.
- **File:** `backend/app/services/dat_ve_service.py` (`thanh_toan`, thêm `_bat_dau_tra_vnpay`), `frontend/khach-hang/dat-ve.js` (`capNhatThanhToan`); test `test_dat_ve_service.py` (sửa 3, thêm 2). Kèm sửa `test_vnpay.py` không phụ thuộc `VNPAY_URL` trong `.env` (VNPay chuyển sandbox sang `sandbox.vnpaytest.vn`).
- **Kiểm tra:** unit test 1.365 đạt (19 lỗi có sẵn); **HTTP thật trên bản sao DB (đã xóa) 13/13** — tại quầy 4 vé 1.920.000đ → chờ thanh toán, 2 vé VNPay đánh dấu cọc + 2 vé tại quầy, link VNPay chỉ tính tiền 2 vé; VNPay 4 vé → cả 4 VNPay, không vé cọc, link đủ tiền; tại quầy 1 vé → đặt thành công ngay; khách bị hạn chế chọn tại quầy → bị chặn. **Giao diện giả lập 9/9.** Chưa xem trên trình duyệt thật.

**Real-time trang Điều hành**
- **Nguyên nhân:** WebSocket chỉ đẩy *thông báo dạng chữ* (báo sự cố, báo trễ…); xuất phát, bắt đầu di chuyển, tới điểm, khách lên / xuống không gửi gì; trang Điều hành chỉ tự tải lại mỗi 30 giây.
- **Sửa:** sau **mọi thao tác ghi thành công của phụ xe trên 1 chuyến** (một dependency chung cho router `/phu-xe`, không sửa từng route; thao tác lỗi hoặc chỉ xem thì không gửi), máy chủ gửi **tín hiệu** `chuyen_cap_nhat` qua WebSocket cho điều độ viên phụ trách tuyến (tuyến chưa có ai → mọi điều độ viên). Tín hiệu không lưu thông báo, không làm phiền chuông. Chuông thông báo nhận và phát lại cho trang; **trang Điều hành tải lại bảng ngay** (gom các tín hiệu liền nhau thành 1 lần), **hộp chi tiết đang mở đúng chuyến đó tự làm mới**, **Tổng quan** cập nhật số liệu.
- **File:** mới `backend/app/services/cap_nhat_truc_tiep_service.py`; sửa `services/websocket_manager.py` (thêm `gui_su_kien_sync`), `routes/phu_xe.py`, `quan-ly/thong-bao.js` (dùng chung mọi vai trò cán bộ — tin dạng chữ vẫn xử lý như cũ), `dieu-do/dieu-hanh.js`, `dieu-do/dd-chuyen.js`, `dieu-do/thong-ke.js`, tăng phiên bản script ở 4 trang điều độ; `ARCHITECTURE.md` mục 6.
- **Kiểm tra:** unit test 1.358 đạt (19 lỗi có sẵn); **WebSocket thật** trên bản sao DB (đã xóa) 5/5 — phụ xe xuất phát → điều độ viên nhận tín hiệu sau ~0,07 giây; chỉ xem (GET) và thao tác bị lỗi không gửi; báo trễ có cả thông báo lẫn tín hiệu; báo sự cố gửi trạng thái gặp sự cố; giao diện giả lập 4/4 (tín hiệu → bảng tải lại, gom 2 tín hiệu thành 1, không tải lại chuông; thông báo chữ vẫn như cũ). Chưa xem trên trình duyệt thật.

**Quy tắc sự cố giữa đường mới (chốt 07/12/2026)**
- **CSDL:** migration `20261207_1000_su_co_huy_hoan_2_tieng_quay_ve.sql` — `chuyen_xe.quay_ve_tu_luc`, `quay_ve_xong_luc`; 6 loại diễn biến mới (giữ loại cũ cho dữ liệu cũ). Đã chạy trên DB dev.
- **Phụ xe (khi gặp sự cố):** trang chuyến **vẫn hiện hành trình** (chỉ xem, đánh dấu "xe gặp sự cố sau điểm này", không nút đi tiếp), khách trên xe + khách chờ điểm sau (có SĐT), hàng trên xe. Mỗi vé 1 nút: dưới 2 tiếng (lỗi nhà xe) hoặc khách quan → **"Khách xuống giữa đường"** (khách đang trên xe, `da_xuong_xe`, không hoàn); lỗi nhà xe đủ 2 tiếng → **"Khách hủy, hoàn 100%"** (khách trên xe hoặc đang chờ, `da_huy` + hoàn `loi_nha_xe_giua_duong`, thử hoàn VNPay ngay như quầy) — lúc này không cho ghi "xuống không hoàn" nữa. Hộp xác nhận nói rõ hoàn / không hoàn. Dòng gợi ý ghi giờ đủ 2 tiếng.
- **Điều độ viên:** bỏ nút "Hoàn 100% (chờ quá 3 tiếng)" (+ API `hoan-tien-cho-lau`); thẻ lỗi nhà xe đủ 2 tiếng có nhắc "khách được hủy vé nhận hoàn 100%". Khách quan: "Hủy phần còn lại" → **"Hủy chuyến, quay về"** (API `huy-chuyen-quay-ve`): chuyến `da_huy` ngay, hoàn 100% mọi vé đã trả chưa tới nơi, vé chưa lên + giữ chỗ hủy, **khách trên xe giữ "đang trên xe" tới khi được trả về**; thẻ chuyến **nằm ở cột Đang chạy, nhãn "Đang quay về"** tới khi phụ xe xác nhận xong. Đổi nguyên nhân bị chặn khi đã có vé được hoàn vì sự cố.
- **Phụ xe (đang quay về):** bảng **"Chuyến đã hủy — xe quay về"** nhóm theo điểm, **điểm gần nhất trước** (ngược lộ trình): khách lên ở điểm nào trả ở đó ("Đã trả khách"), hàng gửi từ văn phòng nào trả về đó ("Đã trả hàng" — đơn về `cho_van_chuyen`, gỡ khỏi chuyến, lịch sử đơn ghi đúng phụ xe; xử lý tiếp do nhóm gửi hàng). Hết khách / hàng mới bấm được **"Đã quay về xong"**. "Chuyến của tôi" hiện "Đã hủy — đang quay về"; chuyến sau của xe hiện "Chờ xe quay về" và **không xuất phát được** (xe vẫn bận, cũng không được chọn làm xe thay).
- **Quầy (UC-41):** sự cố lỗi nhà xe chỉ hủy nhận hoàn được khi xe dừng **đủ 2 tiếng**, gồm cả khách đang trên xe (trước: bất kỳ lúc nào, chỉ vé chưa lên xe). Chuyến hoãn giữ nguyên.
- **File:** backend `su_co_giua_duong_service.py` / `_repository.py` (thay `huy_phan_con_lai`, `hoan_tien_cho_lau`), `routes/phu_xe.py` (5 API mới), `routes/dieu_do.py`, `dieu_do_service.py` / `_repository.py`, `chuyen_xe_service.py` / `_repository.py`, `don_hang_repository.py` (thêm `diem_gui_id` cho hàng của chuyến), `quay_ve_service.py` / `_repository.py`, `lich_su_hoan_tien_repository.py`, schema; giao diện `dieu-do/dd-chuyen.js`, `phu-xe/chuyen-dang-chay.html`, `phu-xe/chuyen-cua-toi.html`, `phu-xe/phu-xe-moi.css`; tài liệu `DATABASE.md`, `ARCHITECTURE.md` (bảng việc tự động).
- **Kiểm tra:** unit test 1.363 đạt (19 lỗi có sẵn; viết lại `test_su_co_giua_duong.py`: 15 bài); **HTTP thật trên bản sao DB (đã xóa) 33/33** — lỗi nhà xe: dưới 2 tiếng hủy hoàn bị chặn, khách xuống `da_xuong_xe` không hoàn, đủ 2 tiếng khách trên xe hủy được + hoàn đúng lý do, bấm lại bị chặn, vé giữ chỗ không hoàn, quầy hủy cho khách chờ khi đủ 2 tiếng / chặn khi dưới 2 tiếng, thẻ nhắc 2 tiếng, chặn đổi nguyên nhân, API 3 tiếng đã bỏ; khách quan: không hủy hoàn, hủy chuyến → `da_huy` + khách trên xe giữ nguyên + 3 vé hoàn, cột Đang chạy, "Chuyến của tôi", xe bận, chưa trả hết thì chưa xong, trả khách / hàng, lịch sử đơn, quay về xong → xe hết bận, diễn biến đủ; **giao diện giả lập 27/27** + các bài cũ (sự cố, nhóm A, phụ xe, real-time) vẫn đạt. **Chưa xem trên trình duyệt thật.**
- **Chưa làm:** thống kê quản lý chưa tách "chuyến hủy giữa đường" khỏi chuyến hủy khác; `nhan_su_van_hanh_repository` (cho nghỉ việc) và `xe_repository` (đếm chuyến chưa kết thúc) chưa coi "đang quay về" là chưa kết thúc — code của người khác, để báo lại.

---

## 1. `feature/vanh-su-co-va-dieu-do`: giao diện điều độ viên, xe hỏng trước giờ chạy

- **Tạo nhánh từ:** `main` tại `7e6df8a` (PR #70), 29/11.
- **Trạng thái:** phần a–f push 29/11; phần g–l (nhóm A sự cố phía phụ xe; xe kẹt ở chuyến khác, giao diện phụ xe mới; tìm theo biển số; xử lý sự cố giữa đường; điều xe thay 1 lần + bảng xử lý sự cố; đồng bộ tài liệu) push 30/11. **Chờ Vanh merge** — việc còn lại làm ở nhánh mới (nhánh này đã làm quá nhiều việc).
- **Ai cần đọc:** người phụ trách **điều độ viên** (trang mới, đổi trang mặc định khi đăng nhập) và **phụ xe** (menu ☰, "Tài khoản của tôi", trang "Chuyến của tôi", **trang Chuyến đang chạy**: nút báo xe hỏng, khối điều độ viên, diễn biến).
- **Có migration mới:** `20261129_1000_su_kien_chuyen_bao_xe_hong.sql`, `20261130_1000_xu_ly_su_co_giua_duong.sql`, `20261130_1100_dieu_xe_thay_mot_lan.sql` — DB local phải chạy `yoyo apply` (Render tự chạy khi deploy).

### 1.1. Lịch sử

| Thời gian | Việc | Kết quả |
|---|---|---|
| 29/11 | Tạo nhánh để làm xử lý sự cố và sửa phần điều độ viên; tóm tắt việc còn mở (ngoại lệ A–D, sự cố trên đường) | Vanh chọn làm **xe hỏng trước giờ chạy** trước, sự cố trên đường sau |
| 29/11 | Rà hiện trạng xe hỏng trước giờ chạy | Thiếu: phụ xe không báo được xe hỏng; quá giờ là không đổi xe được; chuyến đã gán xe mà quá giờ biến khỏi trang Gán xe; không báo hoãn được chuyến đã có xe |
| 29/11 | Vanh: chuyến quá hạn vừa gán xe thì **biến mất**, khó theo dõi; gán xe rồi **không gỡ được**, buộc phải "đổi xe" | Đề xuất tách **4 tab** (Tổng quan · Điều hành · Gán xe · Tra cứu chuyến), thêm Gỡ xe, Báo / Bỏ hoãn |
| 29/11 | Vanh đồng ý cả đề xuất; đăng nhập vào Tổng quan | **Đã làm** (mục 1.3) |
| 29/11 | Dọn DB dev: xóa 120 chuyến chưa hoàn thành (kèm 220 vé, 3 đơn hàng, 2 khoản hoàn), thêm 23 chuyến hoàn thành 26–28/11 để Thống kê không hụt | Đã sao lưu trước khi xóa. Chỉ DB dev, không có trong git |
| 29/11 | Vanh: điều độ viên và phụ xe không xem được **mã nhân viên** và **tuyến phụ trách** | **Đã làm** (mục 1.3, phần e) |
| 29/11 | Vanh: danh sách ghi "Chưa có vé" nhưng chi tiết có vé; chuyến vẫn có giá dù không còn bộ giá | **Lỗi code:** danh sách chỉ đếm vé giữ chỗ / đã trả nên chuyến đã chạy ra 0 → thêm `so_ve` (cả vé đã đi, "không đến" đã thu tiền), sơ đồ ghế và bảng Điều hành đếm cùng kiểu; điều kiện sửa / xóa chuyến giữ nguyên. **Lỗi dữ liệu mẫu:** bộ giá hết hạn 20/11, 599/1.523 vé đón-trả cùng khu vực → thêm bộ giá 21/11–31/12 (giá gốc như cũ), làm lại điểm đón/trả + giá mọi vé theo đúng quy tắc đặt vé; tiền vé 449 → 903 triệu. Chỉ DB dev (đã sao lưu), không có trong git |
| 29/11 | Vanh: ở tab Chuyến của quản lý, chuyến **đã hoàn thành** khó nhận ra khi lướt | **Đã làm** (mục 1.3, phần f). Bỏ luôn ô số trống ở cột không có chuyến trên bảng Điều hành |
| 29/11 | Commit, push phần a–f (4 commit, `bec7558` → `181d7e4`) | Làm tiếp trên nhánh này |
| 29/11 | Vanh nhờ rà UI / UX phụ xe (tập trung điện thoại, máy tính bảng) | Chia 3 nhóm: **A** sự cố (không báo được xe hỏng trước giờ chạy; không có số điều độ viên; gặp sự cố / đang hoãn không biết diễn biến, lý do), **B** khó dùng trên điện thoại (nút Back Android, chữ nhỏ, cột trái dính trên máy tính bảng ngang, trang báo hư hỏng hàng), **C** nên có |
| 30/11 | Vanh: xe đang gặp sự cố mà chuyến sau của xe tới giờ vẫn **xuất phát được**; danh sách chuyến phụ xe chưa khoa học, muốn theo **chu trình và từng ngày**, có thể đổi phong cách toàn bộ phụ xe | **Đã làm** (mục 1.3, phần h). Vanh chọn: dòng thời gian, đổi toàn bộ phụ xe; phong cách sáng tối giản rồi đổi sang **tông tím đồng bộ các vai trò khác** (trắng xám khó nhìn) |
| 30/11 | Bàn xử lý sự cố giữa đường của điều độ viên | Vanh chốt: hàng gửi đi theo khách sang xe thay; **không bắt buộc cùng loại xe** (cả đổi xe trước giờ chạy lẫn giữa đường) — chỉ cảnh báo, điều độ viên tự quyết; sự cố nhỏ sửa được tại chỗ **không cần báo**, chỉ báo khi xe không tự đi tiếp được; mốc 3 tiếng chỉ là điều kiện, **hoàn tiền do điều độ viên bấm**; điều xe thay thì xe hỏng tự chuyển bảo trì, xe thay nhận các chuyến của xe hỏng, quản lý nhận ra chuyến dùng xe thay thế; có nút **Báo trễ**; có ô **"Xe dừng từ lúc"**. **Đã làm** (mục 1.3, phần j) |
| 30/11 | Vanh: xóa chu trình sự cố / trễ để tự test lại (từ chối migration bù giờ điều xe thay cho dữ liệu cũ) | Xóa 4 chuyến hôm nay (chu trình sự cố 11:16 + 19:00, chu trình trễ 11:30 + 19:30), trả 1 đơn hàng demo về chờ vận chuyển, xe 24B3 về hoạt động. Đã sao lưu. Chỉ DB dev |
| 30/11 | Vanh: rà lại toàn bộ tài liệu chung cho đồng bộ rồi push để merge | **Đã làm** (mục 1.3, phần l) |
| 30/11 | Vanh: đã điều xe thay vẫn điều thêm được; chuyến có xe thay chưa hiện khác biệt rõ ở phụ xe / điều độ viên; phụ xe gặp sự cố chỉ còn nút gọi + chạy tiếp; muốn bỏ nút gọi, hiện số điện thoại | **Lỗi thật:** điều lần 2 sẽ coi xe thay (đang khỏe) là xe hỏng và chuyển nó sang bảo trì. **Đã làm** (mục 1.3, phần k) |
| 30/11 | Vanh: trang Gán xe báo "Đã có lỗi hệ thống" | **Lỗi do phần h:** thêm mã cần chú ý `xe_dang_su_co` (xe đang gặp sự cố ở chuyến khác) nhưng quên khai báo trong schema `CanChuY` → `GET /dieu-do/chu-trinh` trả 500 khi có chu trình như vậy. Đã sửa schema + nút "Chọn xe thay" cho việc này; thêm test kiểm tra mọi mã cần chú ý đều có trong schema |
| 29/11 | Vanh: làm nhóm A trước, nhóm B để sau | **Đã làm** (mục 1.3, phần g). Phụ xe báo xe hỏng **không tự hoãn** — điều độ viên quyết định (đúng ý Vanh: thao tác rõ ràng, không tự động) |


### 1.2. Vấn đề và lý do

- **Chuyến quá hạn vừa gán xe biến mất:** trang Gán xe chỉ hiện chu trình *sắp chạy* hoặc *đang hoãn*. Gán xe xong thì hết hoãn mà giờ đã qua → không thuộc nhóm nào. Đúng lúc cần theo dõi nhất (phụ xe đã cho xe chạy chưa) thì lại không thấy.
- **Không gỡ được xe:** chỉ có "Gán xe", "Đổi xe" (bị chặn khi quá giờ) và "Xe hỏng — chạy thay" (dành cho xe hỏng, không phải sửa gán nhầm).
- **Gốc vấn đề:** trang Gán xe làm 2 việc khác nhau — *lên kế hoạch* (ngày tới) và *điều hành ngay lúc này* (tới giờ, quá giờ, sự cố). Tách thành tab riêng để mỗi tab làm 1 việc.

### 1.3. Đã làm

**a) 4 tab cho điều độ viên** (đăng nhập vào **Tổng quan**)

| Tab | Dùng để | Nội dung |
|---|---|---|
| Tổng quan | Nhìn nhanh | Như cũ; "Đang hoãn" và khối "chuyến gặp sự cố" mở tab Điều hành |
| **Điều hành** (mới) | Việc đang diễn ra | 4 cột: **Cần xử lý ngay** (đang hoãn, chưa có xe, xe bảo trì, quá giờ > 30 phút chưa xuất phát, gặp sự cố, xe thiếu nhân sự, cảnh báo vị trí) · **Chờ xuất phát** (3 giờ tới, gồm trễ ≤ 30 phút) · **Đang chạy** (điểm gần nhất phụ xe xác nhận) · **Đã xong hôm nay**. Tìm kiếm, lọc tuyến, tự làm mới 30 giây, thẻ vừa đổi cột nháy sáng |
| Gán xe | Lên kế hoạch những ngày tới | Như cũ, thêm **Gỡ xe**; gán cho chuyến đã quá giờ thì nhắc theo dõi ở tab Điều hành |
| **Tra cứu chuyến** (mới) | Xem lại chuyến đã qua | Khoảng ngày (chip Hôm nay / 7 ngày qua / 30 ngày qua / 7 ngày tới, tối đa 92 ngày), tuyến, trạng thái, tìm theo mã / biển số / tuyến / điểm / lý do sự cố |

Bấm 1 chuyến (ở Điều hành hoặc Tra cứu) mở **hộp chi tiết**: vấn đề, xe (kể cả xe chạy thay), phụ xe (bấm để gọi), số vé, **hành trình từng điểm** (giờ dự kiến, giờ thực tế, trễ bao nhiêu) và nút thao tác.

**b) Thao tác theo tình trạng chuyến chưa xuất phát**

| Tình trạng | Nút |
|---|---|
| Chưa có xe (kể cả đang hoãn) | Gán xe |
| Có xe gốc | Xe hỏng — xe khác chạy thay · Đổi xe · **Gỡ xe** |
| Đang có xe chạy thay | Đổi xe chạy thay · Trả về xe gốc |
| Chưa hoãn | **Báo hoãn** (lý do tùy chọn; khách được báo, có quyền hủy nhận hoàn 100%; không đổi giờ chạy) |
| Đang hoãn và đã có xe | **Bỏ hoãn** (chỉ khi xe đang hoạt động) |

**c) Quy tắc mới**
- **Gán / đổi xe, cho xe chạy thay, trả về xe gốc được cả khi đã quá giờ khởi hành**, miễn chuyến chưa xuất phát (ngoại lệ B ở mục 6).
- **Gỡ xe:** gỡ khỏi mọi chuyến chưa xuất phát của chu trình; không gỡ khi đang có xe chạy thay (trả về xe gốc trước); chuyến đã quá giờ chuyển ngay "đang hoãn"; khách được báo.
- Gán / đổi / cho xe chạy thay / trả về xe gốc đều **tự hết hoãn**.

**d) API mới** (chỉ `dieu_do_vien`, trong tuyến phụ trách): `GET /dieu-do/dieu-hanh`, `GET /dieu-do/tra-cuu`, `GET /dieu-do/chuyen/{id}/hanh-trinh`, `GET /dieu-do/chu-trinh/{id}`, `DELETE /dieu-do/chu-trinh/{id}/xe` (gỡ xe), `POST` / `DELETE /dieu-do/chuyen/{id}/bao-hoan`.

**e) Mã nhân viên và tuyến phụ trách**
- **Điều độ viên:** khối "Mã nhân viên + Tuyến phụ trách" ngay trên nút tài khoản ở sidebar (mọi tab; ẩn khi thu gọn sidebar), dòng vai trò ghi kèm mã; "Tài khoản của tôi" có thêm hai mục này.
- **Phụ xe:** lời chào trang "Chuyến của tôi" kèm mã; menu ☰ (mọi trang) hiện mã, xe, tuyến; "Tài khoản của tôi" có thêm mã, xe phụ trách, tuyến phụ trách (theo biên chế đang hoạt động).
- **Quản lý / quản lý nhân sự:** "Tài khoản của tôi" hiện thêm mã nhân viên.
- `GET /auth/toi` trả thêm `ma` và (chỉ điều độ viên) `tuyen_phu_trach`.
- **Kiểm tra:** API thật cho 4 trường hợp (điều độ viên, quản lý, phụ xe có xe, phụ xe chưa xếp xe); giao diện giả lập 16/16.

**f) Tab Chuyến của quản lý: nhận biết chuyến đã kết thúc**
- **Hoàn thành:** cả thẻ nền và viền xanh lá, huy hiệu đặc "✓ Hoàn thành".
- **Đã hủy:** cả thẻ nền và viền đỏ, huy hiệu "✕ Đã hủy", gạch ngang giờ và tên tuyến.
- Trạng thái khác giữ màu theo chiều chạy; chuyến đã kết thúc vẫn phân biệt chiều qua nhãn "Xuôi / Ngược".
- File: `quan-ly/chuyen.html`, `quan-ly/style.css`. Mới kiểm tra cú pháp, chưa có kiểm tra tự động cho giao diện này.

**g) Nhóm A: sự cố phía phụ xe** (migration `20261129_1000`)
- **Phụ xe báo xe hỏng trước giờ chạy** (chuyến chưa xuất phát, kể cả quá giờ): nút "⚠ Báo xe hỏng, chưa chạy được" → mô tả → điều độ viên phụ trách tuyến nhận thông báo (bấm mở đúng chuyến ở tab Điều hành). **Không tự hoãn.** Trong lúc báo còn mở, nút Xuất phát bị khóa (máy chủ cũng chặn). Đóng báo khi: phụ xe bấm **"Xe đã sửa xong"**, điều độ viên bấm **"Xe vẫn chạy được"**, hoặc điều độ viên đổi / cho xe khác chạy thay / trả xe gốc / gỡ xe.
- **Điều độ viên:** thẻ ở cột *Cần xử lý ngay* ghi "Phụ xe báo xe hỏng lúc … : mô tả", nút chính "Xe hỏng — xe khác chạy thay" + "Xe vẫn chạy được". Báo hoãn **lưu lý do** (trước đây chỉ gửi cho khách rồi mất).
- **Liên hệ điều độ viên:** trang chuyến có khối "Điều độ viên phụ trách" (bấm để gọi); thông báo hoãn / xe hỏng / sự cố có nút gọi; "Chuyến của tôi" thêm dòng Điều độ cạnh tài xế, phụ xe. Tuyến chưa có ai thì nhắc liên hệ quản lý.
- **Diễn biến xử lý** (bảng mới `su_kien_chuyen`): ai làm gì lúc nào — phụ xe báo xe hỏng / báo sự cố; điều độ viên báo hoãn, bỏ hoãn, gán / đổi xe, cho xe chạy thay, trả xe gốc, gỡ xe, xác nhận xe chạy được. Hiện ở trang chuyến của phụ xe và hộp chi tiết của điều độ viên. Mỗi quyết định của điều độ viên **gửi thông báo cho phụ xe** của xe liên quan (đổi xe: cả xe cũ và xe mới).
- **Thông báo rõ hơn:** đang hoãn ghi lý do; gặp sự cố ghi nguyên nhân + mô tả.
- **Sửa lỗi kèm theo:** chuyến bị đổi / gỡ sang xe khác thì phụ xe xe cũ mở chuyến bị báo **"Phiên đăng nhập đã hết hạn"** (máy chủ trả 401). Đổi thành 403 + câu "Chuyến này không thuộc xe bạn đang phụ trách (có thể điều độ viên vừa đổi hoặc gỡ xe)".
- **API mới:** `POST` / `DELETE /phu-xe/chuyen/{id}/bao-xe-hong` (phụ xe báo / xe đã sửa xong), `DELETE /dieu-do/chuyen/{id}/bao-xe-hong` (điều độ viên: xe vẫn chạy được). `GET /phu-xe/chuyen/{id}` trả thêm lý do hoãn, báo xe hỏng, sự cố, điều độ viên, diễn biến; `GET /phu-xe/bien-che-cua-toi` thêm điều độ viên; thẻ điều hành và hộp chi tiết điều độ viên thêm các trường tương ứng.

**h) Xe kẹt ở chuyến khác; giao diện phụ xe mới** (30/11)
- **Lỗi:** chuyến về (hoặc chuyến sau) của xe đang gặp sự cố vẫn hiện "Đến giờ chạy" và bấm Xuất phát được. **Sửa:** xe chạy chuyến (xe chạy thay nếu có, không thì xe gốc) còn ở chuyến khác đang gặp sự cố / đang chạy chưa xong thì **không xuất phát được** (máy chủ chặn trong `kiem_tra_co_the_xuat_phat`). Trang chuyến của phụ xe: thông báo đỏ nêu chuyến đang giữ xe + nút gọi điều độ viên, nút Xuất phát khóa, nhãn "Chờ xử lý sự cố" / "Chờ xe về". Điều độ viên: vấn đề khẩn "Xe đang gặp sự cố ở chuyến … — cần xe chạy thay", nút chính "Xe hỏng — xe khác chạy thay"; cho xe khác chạy thay là đi được.
- **Sửa kèm:** thông báo xanh "đã tới giờ chạy — bấm Xuất phát" từng hiện cả khi chuyến đang hoãn / đang báo xe hỏng; nay chỉ hiện khi thật sự đi được.
- **"Chuyến của tôi" dạng dòng thời gian:** nhóm theo ngày (Hôm nay / Ngày mai / thứ + ngày, chu trình còn dở từ hôm trước ghi "Hôm qua"), mỗi chu trình 1 thẻ gồm chặng ĐI và VỀ (giờ to, điểm đi → điểm đến, nhãn trạng thái màu: xanh đi được, cam chờ, đỏ chặn kèm lý do); chu trình đang/sắp chạy được viền đậm; laptop 2 thẻ một hàng, điện thoại 1 cột. Khối xe gọn: biển số, tuyến, nút gọi tài xế / phụ xe / điều độ viên.
- **Thẻ chu trình dùng lại kiểu của trang khác** (Vanh chê bản đầu: chỉ chu trình "hiện tại" có đầu tím đậm nên các thẻ khác trông mờ): khối ngày giống trang Chuyến của quản lý (ô số ngày tím, hôm nay cam, ngày đã qua xám; thứ đầy đủ; số chu trình), thẻ chu trình giống trang Gán xe của điều độ viên (thẻ trắng, viền trái màu theo tình trạng: đỏ bị chặn, cam chờ, xanh đi được; mỗi chặng 1 dòng nền nhạt với nhãn **Đi** tím / **Về** xanh ngọc). Mọi thẻ sáng như nhau.
- **Thống kê:** "Chuyến đã chạy" nhóm theo ngày → chu trình (mỗi ngày ghi tổng vé, doanh thu); sắp theo doanh thu / vé / hàng thì là danh sách phẳng.
- **Phong cách mới cho mọi trang phụ xe, tông tím đồng bộ các vai trò khác:** file mới `phu-xe-moi.css` nạp sau CSS cũ (chỉ ghi đè): đầu trang tím như sidebar quản lý / điều độ viên (gọn hơn bản cũ), tiêu đề có vạch cam, nền tím rất nhạt, thẻ trắng viền tím mảnh, nút chính màu cam; thẻ chu trình đang / sắp chạy có đầu thẻ tím đậm. Màu trạng thái giữ: xanh đi được, cam chờ, đỏ chặn; chế độ tối vẫn dùng được. Lần đầu làm bản "sáng tối giản" (trắng xám) — Vanh thấy khó nhìn nên đổi sang tông tím ngay trong ngày. **Muốn quay lại phong cách cũ hẳn:** bỏ dòng `<link ... phu-xe-moi.css>` ở 5 trang.
- **API:** `GET /phu-xe/chuyen-cua-toi` thêm mã chuyến, chu trình, chiều, mã tuyến, điểm đi / đến, xe chạy thay, báo xe hỏng, `xe_dang_ban`; `GET /phu-xe/chuyen/{id}` thêm `xe_dang_ban`; `GET /phu-xe/chuyen-da-chay` thêm chu trình, mã tuyến, điểm đi / đến.
- **Kiểm tra:** unit test 1.347 đạt (thêm 3); gọi thử API thật (chỉ đọc) trên dữ liệu dev đúng tình huống Vanh gặp — chuyến về 07:00 và 2 chuyến sau của xe 24B3-13333 đều bị chặn bởi chuyến gặp sự cố; giao diện giả lập 17/17 với dữ liệu đó. Chưa xem trên trình duyệt thật.

**i) Quản lý tìm chuyến theo biển số** (30/11)
- Vanh: quản lý chưa lọc được các chuyến của 1 xe. **Đã làm:** ô tìm kiếm ở tab Chuyến tìm được cả **mã chuyến lẫn biển số** (xe gốc và xe chạy thay), bỏ qua dấu cách / gạch / chấm (gõ "51h1-68688" hay "68688" đều ra xe 51H1 - 68688); kết hợp được với lọc tuyến, chiều, trạng thái, khoảng ngày và thanh số liệu. Thẻ chuyến hiện xe chạy thay ("chạy thay …") nếu có.
- `GET /quan-ly/chuyen` trả thêm `xe_thuc_te_id`, `bien_so_xe_thuc_te`. File: `repositories/chuyen_xe_repository.py`, `schemas/chuyen_quan_ly_schema.py`, `quan-ly/chuyen.html`, `quan-ly/style.css`.
- **Dọn DB dev (30/11, Vanh yêu cầu):** xóa 26 chuyến chưa khởi hành / gặp sự cố (23 chuyến sắp chạy 30/11–05/12, chu trình gặp sự cố 29/11, chuyến hoãn 08:00 30/11); giữ 142 chuyến hoàn thành + 1 chuyến demo đã hủy; 2 đơn hàng demo đã chất lên chuyến sự cố trả về "chờ vận chuyển". Đã sao lưu trước khi xóa. Chỉ DB dev.

**j) Xử lý sự cố giữa đường — UC-19** (30/11, migration `20261130_1000`)
- **Phụ xe:** nút đổi tên **"⚠ Xe không đi tiếp được — báo điều độ viên"** (chỉ báo khi không tự sửa được), hộp báo có ô **"Xe dừng từ lúc"** (mặc định bây giờ, chỉnh lùi được; máy chủ chặn giờ tương lai / trước lúc xuất phát). Nút **"⏱ Báo trễ"** (chọn trễ 10 phút–2 tiếng + lý do) báo khách và điều độ viên, không đổi trạng thái chuyến. Khi gặp sự cố: thông báo đỏ ghi giờ dừng + nút **"Xe chạy tiếp được"**.
- **Điều độ viên** (hộp chi tiết chuyến gặp sự cố, tab Điều hành / Tra cứu): **Điều xe thay thế** (hộp chọn xe: xe điều được, xe bị khóa kèm lý do — đang ở chuyến khác / trùng lịch / không hoạt động; khác loại xe và thiếu nhân sự chỉ cảnh báo; hỏi lại trước khi chọn xe khác loại), **Cho chạy tiếp**, **Cập nhật tình hình** (nội dung + giờ dự kiến chạy lại), **Đổi nguyên nhân** (khóa sau khi đã hoàn vì chờ lâu), **Hoàn 100% (chờ quá 3 tiếng)** — chỉ lỗi nhà xe, nút mờ tới khi xe dừng đủ 3 tiếng, **Hủy phần còn lại** — chỉ khách quan, bắt buộc lý do. Thẻ chuyến ghi "Xe dừng từ … — đã …" và nhắc khi đủ 3 tiếng.
- **Điều xe thay:** xe hỏng tự chuyển **bảo trì**; xe thay thành xe chạy thực tế của chuyến đang sự cố **và các chuyến chưa chạy của xe hỏng** (gỡ hoãn / báo hỏng / cờ vị trí của các chuyến đó); phụ xe của xe gốc vẫn phụ trách (đi theo khách); khách, phụ xe cả 2 xe được báo. Chuyến sau vẫn chờ tới khi xe thay xong chuyến đang sự cố (luật "xe kẹt ở chuyến khác" phần h).
- **Hoàn tiền:** vé chưa xuống xe (đã trả: chưa lên / đang trên xe); mỗi vé hoàn tối đa 1 lần. Chờ lâu: vé vẫn còn hiệu lực. Hủy phần còn lại: vé chuyển đã hủy (vé đã hoàn vì chờ lâu không hoàn thêm), vé đã xuống xe giữ nguyên. Vé trả qua VNPay (sandbox) thử hoàn ngay, còn lại vào hàng chờ kế toán. Hàng gửi trên chuyến bị hủy giữ nguyên (chờ nhóm gửi hàng chốt).
- **Khác loại xe không bị chặn** ở mọi chỗ chọn xe (gán / đổi / chạy thay trước giờ chạy — trang Gán xe hỏi lại trước khi chọn; giữa đường — cảnh báo).
- **Quản lý:** chuyến đang dùng xe thay thế có nhãn **"🔁 Xe thay thế"** + viền cam nét đứt + "thay xe …"; ô số liệu **"Xe thay thế"** lọc nhanh; hộp chi tiết ghi xe thay cho xe nào.
- **API mới:** phụ xe `POST /phu-xe/chuyen/{id}/chay-tiep`, `POST /phu-xe/chuyen/{id}/bao-tre`, `bao-su-co` nhận `gio_bat_dau`; điều độ viên `POST /dieu-do/chuyen/{id}/cho-chay-tiep`, `PUT …/nguyen-nhan`, `POST …/tinh-hinh`, `GET`/`POST …/xe-thay-giua-duong`, `POST …/huy-phan-con-lai`, `POST …/hoan-tien-cho-lau`. File mới: `repositories/su_co_giua_duong_repository.py`, `services/su_co_giua_duong_service.py`.
- **Tài liệu:** `NGHIEP_VU.md` mục 3.3 (bỏ bắt buộc cùng loại xe), 4, 5, 7, 8.2 điểm 7, 8.6 điểm 3–4, 8.7, UC-17, **UC-19 viết lại** (2 nhánh hoàn tiền), UC-20, UC-41; `DATABASE.md`; sơ đồ AD_UC17, AD_UC19, AD_UC20 (cả bản `.puml` trong `bao-cao/`, chưa xuất lại ảnh).
- **Kiểm tra:** unit test 1.355 đạt (thêm `test_su_co_giua_duong.py` 8 test; sửa 4 test cũ coi khác loại xe là bị chặn); HTTP trên bản sao DB 17/17 (báo trễ, chặn giờ dừng tương lai, thẻ đủ 3 tiếng, đổi nguyên nhân, hoàn đúng 2 vé trên xe và chặn hoàn lần 2, điều xe thay chuyển cả chuyến về + xe hỏng bảo trì, quản lý thấy xe thay, phụ xe chạy tiếp, diễn biến đủ thứ tự, hủy phần còn lại, quản lý bị 403); giao diện giả lập 18/18. Chưa xem trên trình duyệt thật.

**k) Điều xe thay 1 lần; hiển thị xe thay; bảng xử lý sự cố của phụ xe** (30/11, migration `20261130_1100`)
- **Mỗi sự cố chỉ điều xe thay 1 lần:** cột mới `chuyen_xe.gio_dieu_xe_thay` (lúc điều). Có giá trị thì máy chủ chặn điều thêm (cả danh sách xe lẫn lệnh điều) — trước đây điều lần 2 coi nhầm xe thay là xe hỏng và chuyển nó sang bảo trì. Xóa khi chuyến chạy tiếp hoặc có sự cố mới.
- **Điều độ viên:** thẻ chuyến đang chờ xe thay ghi trạng thái **"Chờ xe thay"**, nhãn **"🔁 Xe thay đang tới"** + "thay xe … · điều lúc …", viền cam nét đứt (mọi chuyến dùng xe thay thế đều có nhãn "🔁 Xe thay thế" + viền cam, giống trang Chuyến của quản lý); chỉ còn nút chính **"Xe thay đã tới — cho chạy tiếp"** (cùng Cập nhật tình hình, Đổi nguyên nhân, Hoàn / Hủy). Vấn đề trên thẻ: "Xe thay … đang tới (điều lúc …) — tới nơi thì cho chạy tiếp".
- **Phụ xe — bảng xử lý sự cố** thay cho thông báo đỏ chỉ có 2 nút: nguyên nhân, xe dừng từ lúc nào / đã bao lâu; 4 bước (Đã báo → Điều độ viên xử lý → Chuyển khách và hàng → Chạy tiếp); khi có xe thay: "Xe thay X đang tới thay xe Y" + **danh sách khách đang trên xe (ghế, tên, số điện thoại) và hàng đang trên xe để tích đã chuyển** (lưu trên máy) — tích đủ nút mới đổi thành "Đã chuyển xong — chạy tiếp bằng xe X"; ô **gửi tình hình cho điều độ viên** (`POST /phu-xe/chuyen/{id}/tinh-hinh`, ghi diễn biến, báo điều độ viên). Đầu trang có nhãn **"🔁 Xe thay thế · thay xe …"**.
- **Bỏ nút "Gọi điều độ viên"** ở mọi thông báo của phụ xe (xe đang bận, đã báo xe hỏng, đang hoãn, sự cố): hiện **"Điều độ viên: tên + số điện thoại"** dạng chữ (chạm số để gọi).
- `GET /phu-xe/chuyen/{id}` thêm `gio_dieu_xe_thay`, `xe_chay_thay`, `bien_so_xe_goc`; thẻ điều hành thêm `gio_dieu_xe_thay`.
- **Kiểm tra:** unit test 1.358 đạt (+2); HTTP trên bản sao DB 22/22 (thêm: điều lần 2 bị chặn và xe thay vẫn "hoạt động", phụ xe thấy xe thay đang tới, phụ xe gửi tình hình, thẻ điều hành "xe thay đang tới", chạy tiếp thì hết "đang tới"); giao diện giả lập đạt (thêm: thẻ chờ xe thay, số điện thoại dạng chữ, gửi tình hình, danh sách chuyển khách + hàng khóa / mở nút chạy tiếp).

**l) Đồng bộ tài liệu chung** (30/11, trước khi merge)
- **Bỏ "dời giờ khi hoãn"** còn sót ở nhiều nơi (đã chốt từ 26/11: hoãn không đổi giờ chạy, giờ trên vé giữ nguyên, lý do lưu ở `ly_do_hoan`): `NGHIEP_VU.md` mục 3.3 (điểm 9, đoạn chuyến chưa từng gán xe, gỡ cờ cảnh báo vị trí), mục 4, UC-20, UC-41, UC-44 (job tự hoãn), UC-48; `DATABASE.md` (`dang_hoan`, mục 9); `ARCHITECTURE.md` (bảng job); sơ đồ AD_UC20, ghi chú AD_UC48.
- **"Khác loại xe chỉ cảnh báo"** đồng bộ ở `DATABASE.md` (`xe_thuc_te_id`, ràng buộc Service), `database_dieuDoVien.md`, `DIEU_DO_VIEN_THEO_TUYEN_DE_XUAT.md` (quy tắc 1).
- **"Hoàn sau 3 tiếng do điều độ viên bấm, không có job"** đồng bộ ở `ARCHITECTURE.md` (bảng job), `DATABASE.md` (`lich_su_hoan_tien` UNIQUE, mục 9 sự cố giữa đường).
- File `.puml` trong `bao-cao/` (không có trong git) chép lại theo `UML_DIAGRAMS.md`: AD_UC17, AD_UC19, AD_UC20. **Ảnh PNG chưa xuất lại.**

### 1.4. File đã sửa

| Nhóm | File |
|---|---|
| Backend | `repositories/dieu_do_repository.py` (bảng điều hành, tra cứu, gỡ xe, đặt hoãn, số liệu kèm theo), `services/dieu_do_service.py`, `routes/dieu_do.py`, `schemas/dieu_do_schema.py` |
| Giao diện | **Mới:** `dieu-do/dieu-hanh.html` / `.js` / `.css`, `dieu-do/tra-cuu.html` / `.js`, `dieu-do/dd-chuyen.js` (thẻ chuyến, hộp chi tiết, thao tác dùng chung). **Sửa:** `dieu-do/menu.js` (4 tab), `gan-xe.js` (Gỡ xe), `thong-ke.js` / `.css` (liên kết sang Điều hành), `dang-nhap.html` (vào Tổng quan) |
| Mã nhân viên, tuyến phụ trách | `schemas/nguoi_dung_schema.py`, `repositories/nguoi_dung_repository.py`, `services/mat_khau_service.py`, `quan-ly/nav.js`, `quan-ly/tai-khoan.js`, `quan-ly/style.css`, `dieu-do/menu.js`, thư mục `phu-xe/` (menu ☰, "Tài khoản của tôi", "Chuyến của tôi") |
| Đếm vé, thẻ chuyến của quản lý | `repositories/chuyen_xe_repository.py`, `schemas/chuyen_quan_ly_schema.py`, `quan-ly/chuyen.html`, `quan-ly/chuyen-chi-tiet.js`, `quan-ly/style.css` |
| Nhóm A sự cố phía phụ xe | **Mới:** `migrations/20261129_1000_su_kien_chuyen_bao_xe_hong.sql`, `repositories/su_kien_chuyen_repository.py`. **Sửa:** `repositories/chuyen_xe_repository.py`, `repositories/dieu_do_repository.py` (lý do hoãn, đóng báo khi đổi / gỡ xe), `services/chuyen_xe_service.py`, `services/dieu_do_service.py`, `services/phu_xe_chi_tiet_service.py`, `routes/phu_xe.py`, `routes/dieu_do.py`, `schemas/chuyen_xe_schema.py`, `schemas/dieu_do_schema.py`; `phu-xe/chuyen-dang-chay.html`, `phu-xe/chuyen-cua-toi.html`, `phu-xe/phu-xe.css` (tăng `?v=32` ở 5 trang), `dieu-do/dd-chuyen.js`, `dieu-do/dieu-hanh.js` / `.css` (tăng `?v=2`) |
| Tài liệu | `NGHIEP_VU.md` mục 8.2 (điểm 1b, 7b, 7c mới), 8.6 (đoạn mở đầu, điểm 3, điểm 7, 8, 9 mới), UC-17 (nhánh xe hỏng trước giờ chạy), UC-44; `DATABASE.md` (3 cột mới của `chuyen_xe`, bảng `su_kien_chuyen`); `UML_DIAGRAMS.md` sơ đồ AD_UC17 |
| Test | **Mới** `test_dieu_hanh.py` (11 test), `test_xe_hong_truoc_gio.py` (16 test); fixture chung `dien_bien` trong `conftest.py` (không ghi DB thật); sửa 2 test cũ trong `test_dieu_do_service.py` (quá giờ chưa xuất phát vẫn gán / đổi xe được), 1 test trong `test_dieu_hanh.py` (báo hoãn có lý do), 1 test trong `test_chuyen_xe_service.py` (403 thay 401) |

### 1.5. Kiểm tra
- **Unit test:** 1.344 đạt; 19 lỗi có sẵn từ trước.
- **Nhóm A, HTTP trên bản sao DB (đã xóa), 21/21:** phụ xe thấy điều độ viên; biên chế có điều độ viên; mô tả rỗng 422; báo xe hỏng; báo trùng bị chặn; điều độ viên nhận thông báo kèm đường dẫn đúng chuyến; thẻ vào cột Cần xử lý; đang báo hỏng thì không xuất phát được; báo hoãn có lý do → phụ xe thấy lý do + diễn biến và nhận thông báo; điều độ viên xác nhận xe chạy được (lần 2 báo lỗi); bỏ hoãn thì xóa lý do; phụ xe "xe đã sửa xong" → điều độ viên được báo; gỡ xe thì đóng báo, chuyến quá giờ thành hoãn có lý do; phụ xe xe cũ nhận 403 câu dễ hiểu; gán lại xe ghi diễn biến; hộp chi tiết điều độ viên có diễn biến. DB dev không bị ghi gì.
- **Nhóm A, giao diện giả lập, 24/24:** nút báo đúng theo trạng thái; khối điều độ viên gọi được; hộp báo xe hỏng gửi đúng API; thông báo xe hỏng / hoãn / sự cố đủ nội dung + nút gọi; nút Xuất phát bị khóa kèm lý do; diễn biến mới nhất trên cùng; "Xe đã sửa xong" và "Xe vẫn chạy được" gọi đúng API; tuyến chưa có điều độ viên.
- **HTTP trên bản sao DB (đã xóa), 15/15:** gỡ xe chu trình; gỡ lần 2 báo lỗi; chuyến quá giờ đã gán xe hiện ở bảng Điều hành; **đổi xe khi đã quá giờ**; báo hoãn / bỏ hoãn và các trường hợp lỗi; gỡ xe chuyến quá giờ → đang hoãn, vẫn ở cột Cần xử lý; quản lý gọi vào bị 403; chuyến tuyến khác bị 403; tra cứu và giới hạn 92 ngày.
- **Giao diện giả lập, dữ liệu dev thật, 19/19:** đúng số thẻ từng cột, nút theo tình trạng, mở hộp chọn xe đúng chu trình, gỡ xe gọi đúng API, thẻ đổi cột nháy sáng, tìm kiếm; tra cứu: bảng, chip ngày, tìm gửi lên máy chủ, mở chi tiết.
- **Chưa xem trên trình duyệt thật.**

### 1.6. Chưa làm ở nhánh này (làm ở nhánh sau)
- **Xe thay cũng hỏng trên đường tới:** chưa có "đổi xe thay khác" (phải chờ xe thay tới, chạy tiếp rồi báo sự cố mới).
- **Hoãn quá 6 tiếng thì báo quản lý** (ngoại lệ A).
- Khách **tự hủy vé đã trả** khi chuyến đang hoãn (UC-41) — hiện chỉ quầy vé hủy được.
- **Nhóm B giao diện phụ xe** (Vanh để sau): nút Back Android đóng nhầm cả trang khi đang mở hộp thoại; chữ 9–12px ở sơ đồ ghế / thông tin hàng; cột hành trình dính trên máy tính bảng ngang có thể che nút Báo sự cố (cần thử máy thật); trang báo hư hỏng hàng gửi xong không quay về chuyến.
- **Phụ xe của xe chạy thay không thấy chuyến:** quyền xem chuyến của phụ xe tính theo **xe gốc** (`xe_id`), nên khi cho xe khác chạy thay, phụ xe xe gốc vẫn thao tác chuyến, phụ xe xe chạy thay thì không. Có sẵn từ trước, cần chốt ai đi theo chuyến.

---

## 2. `feature/vanh-phan-quyen-vai-tro`: quản lý giám sát, không làm thay

- **Tạo nhánh từ:** `main` tại `5f98666` (PR #69), 29/11 02:53.
- **Merge:** PR #70, 29/11 03:38.
- **Ai cần đọc:** người phụ trách **điều độ viên** (trang Gán xe không còn cho quản lý vào).

### 2.1. Lịch sử

| Thời gian | Việc | Kết quả |
|---|---|---|
| 29/11 02:53 | Tạo nhánh; rà phân quyền backend của mọi vai trò | Bảng vai trò → API; phát hiện kế toán chưa có API nào, quản lý nhân sự chưa xem được Thống kê |
| 29/11 02:58 | Vanh hỏi: từ trang quản lý ("Cần xử lý", thông báo) bấm vào lại nhảy sang trang của vai trò khác, có nên không | Phân tích: **xem** để giám sát thì nên giữ, **làm thay** thì không. Đưa 2 hướng A (chỉ giám sát) và B (làm thay nhưng ghi rõ) |
| 29/11 03:02 | Vanh chốt **hướng A**, thêm nút "Nhắc điều độ viên phụ trách" | Bắt đầu code |
| 29/11 03:05 – 03:22 | Sửa backend, giao diện, tài liệu, test | **Đã làm** (mục 2.3). 13/13 HTTP trên bản sao DB, 18/18 giao diện giả lập, 7 unit test mới |

### 2.2. Vấn đề và lý do

**Hiện trạng trước khi sửa:**
- "Cần xử lý" ở trang Thống kê và thông báo "chuyến quá giờ chưa có xe" mở **trang Gán xe của điều độ viên**. Quản lý ở đó **gán và đổi xe được ở mọi tuyến**: API `/dieu-do/*` cho cả `quan_ly`, và `NGHIEP_VU.md` UC-44 ghi "Quản lý thay điều độ viên được ở mọi tuyến".
- Đơn hàng tồn mở **trang của nhân viên gửi hàng**, ở chế độ chỉ xem.

**Vì sao không nên làm thay:**
1. **Không rõ ai chịu trách nhiệm.** Tuyến đã phân công cho điều độ viên A, quản lý gán xe thì A không biết, và hệ thống không ghi ai đã gán.
2. **Đi vòng qua phân công.** Điều độ viên chỉ được gán tuyến mình phụ trách, quản lý thì gán được mọi tuyến.
3. **Lạc chỗ.** Bấm vào là sang hẳn giao diện của vai trò khác (sidebar khác, menu khác).

**Quyết định (hướng A):** quản lý **xem được** để giám sát, nhưng ở **trang của chính mình**; việc nào của vai trò nào thì vai trò đó làm. Thấy việc tồn đọng thì quản lý **nhắc đúng người phụ trách**.

### 2.3. Đã làm

**a) Mọi liên kết của quản lý mở trang của quản lý**

| Từ đâu | Trước | Sau |
|---|---|---|
| Cần xử lý → Chuyến đang hoãn | Trang Gán xe | Trang **Chuyến** của quản lý, lọc sẵn "Đang hoãn" (`?xem=dang_hoan`) |
| Cần xử lý → Chuyến gặp sự cố | Trang Gán xe | Trang Chuyến, lọc "Gặp sự cố" (`?xem=su_co`) |
| Cần xử lý → Chưa gán xe trong 48 giờ | Trang Gán xe | Trang Chuyến, chuyến chưa gán xe trong 3 ngày tới (`?xem=chua_gan_xe`) |
| Cần xử lý → Đơn hàng tồn / chờ lâu | Trang gửi hàng | Tab **Gửi hàng** của trang Thống kê |
| Thông báo "chuyến quá giờ chưa có xe" | Trang Gán xe | Trang Chuyến, chỉ hiện chu trình đó và tự mở chi tiết (`?chu_trinh=`) |

- **Thông báo cũ đã lưu trong DB** vẫn trỏ tới trang Gán xe. Chuông thông báo đổi sang trang Chuyến **khi người đang đăng nhập là quản lý**; các vai trò khác giữ nguyên.
- **Trang Chuyến:** thêm lựa chọn lọc "Đang hoãn (chưa có xe)", nhãn **Đang hoãn** trên thẻ chuyến và trong chi tiết. Khi đang xem một chu trình thì có dải thông báo kèm nút "Xem tất cả chuyến".

**b) Quản lý không gán / đổi xe được nữa**
- API `/dieu-do/*` chỉ cho `dieu_do_vien` (quản lý gọi vào nhận lỗi 403).
- Trang Gán xe và trang Thống kê của điều độ viên chỉ cho điều độ viên vào. Bỏ mục "Về trang quản lý" trong menu điều độ.

**c) Nút "Nhắc điều độ viên phụ trách"**
- **Ở đâu:** hộp chi tiết chuyến (trang Chuyến và trang Lịch chạy).
- **Khi nào hiện:** chuyến chưa gán xe, đang hoãn hoặc gặp sự cố.
- **Cách dùng:** gõ lời nhắn nếu muốn (tối đa 300 ký tự), bấm "Gửi nhắc".
- **Kết quả:**
  - Các điều độ viên **phụ trách tuyến** nhận thông báo; bấm vào mở đúng chu trình ở trang Gán xe.
  - Hộp chi tiết hiện *"Đã nhắc An, Bình lúc 10:32"*.
  - Ghi **nhật ký thao tác của quản lý** (nhãn "Nhắc điều độ viên").
- **Tuyến chưa có ai phụ trách:** báo *"…chưa có điều độ viên phụ trách — hãy phân công ở trang Tuyến"*. Chuyến đã hoàn thành hoặc đã hủy thì không nhắc.

**d) Backend khác**
- Danh sách chuyến của quản lý trả thêm `dang_hoan`, `chu_trinh_id`, và lọc được theo hai thông tin này.
- Job `quet_chuyen_chua_co_xe`: quản lý nhận liên kết tới trang Chuyến của mình, điều độ viên vẫn nhận liên kết tới trang Gán xe.

### 2.4. File đã sửa

| Nhóm | File | Thay đổi |
|---|---|---|
| Backend | `routes/dieu_do.py` | Chỉ `dieu_do_vien` |
| | `routes/quan_ly.py` | Lọc `dang_hoan`, `chu_trinh_id`; API mới `POST /quan-ly/chuyen/{id}/nhac-dieu-do-vien` |
| | `services/chuyen_service.py` | Hàm nhắc điều độ viên, đường dẫn thông báo cho quản lý |
| | `repositories/chuyen_xe_repository.py`, `schemas/chuyen_quan_ly_schema.py` | Thêm `dang_hoan`, `chu_trinh_id`, bộ lọc |
| | `repositories/phan_cong_dieu_do_repository.py` | Điều độ viên phụ trách tuyến kèm họ tên |
| | `services/nhat_ky_service.py` | Nhãn "Nhắc điều độ viên", đối tượng "Chuyến" |
| | `jobs/quet_chuyen_chua_co_xe.py` | Liên kết riêng cho quản lý |
| | `services/dieu_do_service.py` | Sửa chú thích (nhánh "quản lý = mọi tuyến" không còn dùng tới) |
| Giao diện quản lý | `quan-ly/thong-ke.js`, `thong-bao.js`, `chuyen.html`, `chuyen-chi-tiet.js` | Liên kết mới, lọc đang hoãn, mở theo đường dẫn, nút nhắc |
| Giao diện điều độ | `dieu-do/gan-xe.js`, `thong-ke.js`, `menu.js` | Chỉ điều độ viên |
| Tài liệu | `NGHIEP_VU.md` | UC-44, mục 8.7 điểm 1e |
| Test | `test_nhac_dieu_do_vien.py` (**mới**, 7 test), `test_quet_chuyen_chua_co_xe.py` | Nhắc, phân quyền, liên kết thông báo |

### 2.5. Kiểm tra
- **Unit test:** 1.317 đạt. 19 lỗi có sẵn từ trước (xem [mục 6](#6-việc-còn-mở-tổng-hợp)).
- **HTTP trên bản sao DB (đã xóa sau khi thử), 13/13 đạt:** lọc đang hoãn và theo chu trình; nhắc thành công, thông báo đúng người, ghi nhật ký; tuyến chưa có ai phụ trách, chuyến đã xong; quản lý gọi API điều độ bị 403; điều độ viên dùng bình thường và không gọi được API nhắc.
- **Giao diện giả lập (jsdom), 18/18 đạt:** mở từ "Cần xử lý", mở từ thông báo, nút nhắc, đổi đường dẫn thông báo theo vai trò.
- **Chưa xem trên trình duyệt thật.**

### 2.6. Cần biết
- **Tuyến chưa có điều độ viên phụ trách thì không ai gán xe được.** Việc của quản lý lúc đó là phân công người cho tuyến; nút nhắc sẽ báo điều này.
- **Trang chỉ xem của phần gửi hàng giữ nguyên** (của thành viên khác). Không còn liên kết nào từ trang quản lý dẫn tới.
- **Quản lý nhân sự:** không có liên kết sang trang vai trò khác. Trang Chuyến cho quản lý nhân sự mở giao diện nhưng API chỉ cho quản lý.

---

## 3. `feature/vanh-tra-cuu-bien-che` (PR #69): tra cứu biên chế, quản lý nhân sự

- **Tạo nhánh từ:** `main` tại `021eeaa` (PR #68), 29/11 02:03. **Merge:** 29/11 02:52.
- **Ai cần đọc:** người phụ trách **phụ xe** (thẻ "Xe của bạn") và các trang **Hồ sơ, Tài khoản cán bộ** của quản lý nhân sự.

### 3.1. Lịch sử

| Thời gian | Việc | Kết quả |
|---|---|---|
| 29/11 01:22 | Vanh: quản lý / quản lý nhân sự không tra được phụ xe A thuộc xe nào, tuyến nào; phụ xe cũng không thấy mình thuộc xe nào | Đề xuất 4 phần và 4 câu hỏi |
| 29/11 02:03 | Merge #68, tạo nhánh, làm theo đề xuất (Vanh chưa trả lời 4 câu: dùng mặc định đã đề xuất) | **Đã làm** mục 3.2 |
| 29/11 02:16 | Vanh thấy trang phụ xe "không có gì" | Đúng: phụ xe đó (Mai Văn Sáng) chưa có biên chế; trang báo "chưa được xếp vào biên chế xe nào" |
| 29/11 02:21 | Trang Tổng quan quản lý nhân sự sơ sài | Vanh chọn **làm chung nhánh**. **Đã làm** mục 3.3 |
| 29/11 02:34 | Bấm thẳng vào hồ sơ để xem chi tiết; xem chi tiết ở Tài khoản cán bộ; thêm ảnh ngay khi tạo hồ sơ | **Đã làm** mục 3.4 |
| 29/11 02:47 | Danh sách nhân sự sắp theo tên, muốn theo mã (PX0003 trên PX0016) | **Đã làm** mục 3.5 |
| 29/11 02:51 – 02:52 | Commit (3 commit), push, Vanh merge #69 | |

### 3.2. Tra cứu ai thuộc xe nào, tuyến nào

| Vai trò | Ở đâu | Thấy gì |
|---|---|---|
| Quản lý | Trang mới **"Nhân sự vận hành"** (nhóm Đội xe), chỉ xem | Tài xế / phụ xe đang làm, cột **Xe** và **Tuyến**. Tìm theo tên, mã, SĐT, biển số, tuyến (không cần dấu, biển số không cần gạch). Lọc chức danh, tuyến (cả xe dự phòng, chưa có xe), tình trạng (đã có xe / chưa có xe / giấy tờ cần gia hạn). Bấm 1 người mở hộp hồ sơ |
| Quản lý nhân sự | Trang Hồ sơ | Cột **Xe / Tuyến**; ô tìm thêm biển số, tuyến; ô lọc theo tuyến / xe dự phòng / chưa có xe (mở được từ đường dẫn `?xe=__chua_co_xe`) |
| Phụ xe | Đầu trang "Chuyến của tôi" | Thẻ **"Xe của bạn"**: biển số, loại xe, tuyến, tên + SĐT tài xế / phụ xe cùng xe (bấm để gọi). Chưa có xe thì ghi rõ; câu báo "không có chuyến" nói rõ lý do |

API mới: `GET /phu-xe/bien-che-cua-toi`. Danh sách nhân sự của quản lý và quản lý nhân sự trả thêm biên chế kèm xe và tuyến. Không cần migration.

### 3.3. Thiết kế lại trang Tổng quan của quản lý nhân sự
- **6 thẻ số:** đang làm, giấy tờ cần xử lý, chưa thuộc xe nào, biến động 12 tháng, thâm niên và tuổi trung bình, tài khoản vận hành.
- **Cần xử lý:** giấy tờ hết hạn / hết hạn trong 30 ngày, tài xế thiếu bằng lái hoặc giấy khám, phụ xe chưa có tài khoản, người chưa có xe. Mỗi dòng mở đúng trang.
- **Bảng giấy tờ** hết hạn / sắp hết hạn ("Quá hạn 9 ngày", "Còn 11 ngày").
- **Biểu đồ:** vào làm & nghỉ việc theo tháng; cơ cấu tài xế / phụ xe; hạng bằng lái; tài khoản theo vai trò; thâm niên; độ tuổi. Thêm 6 thao tác gần đây.
- Dùng lại bộ biểu đồ và bảng màu (đã kiểm tra cho người mù màu) của trang Thống kê quản lý. Tài xế luôn xanh dương, phụ xe luôn cam.
- **Quy ước:** chỉ báo thiếu bằng lái, giấy khám với **tài xế** (phụ xe không bắt buộc).
- API mới `GET /quan-ly-nhan-su/tong-quan`.

### 3.4. Hộp chi tiết hồ sơ, thêm ảnh khi tạo hồ sơ
- **Bấm cả dòng** ở trang Hồ sơ (bỏ nút "Xem") hoặc trang Tài khoản cán bộ để mở hộp chi tiết.
- **Hộp chi tiết:** ảnh chân dung lớn, thông tin cá nhân (tuổi, thâm niên), xe & tuyến, tài khoản đăng nhập, giấy tờ kèm ảnh và nhãn hạn. **Bấm ảnh để phóng to.** Nút "Sửa hồ sơ", "Cho nghỉ việc" (trang Hồ sơ) hoặc "Khóa / Mở khóa", "Đổi văn phòng" (trang Tài khoản). Tài khoản phụ xe có hồ sơ thì hiện kèm toàn bộ hồ sơ.
- **Form thêm / sửa:** ô chọn ảnh chân dung tròn và ô ảnh cho từng giấy tờ. Bấm hoặc kéo thả ảnh, xem trước ngay, báo lỗi sai định dạng hoặc quá 5MB.
- **Ảnh tải lên khi bấm Lưu**, sau khi hồ sơ lưu xong, nên thêm mới cũng có ảnh. Ảnh giấy tờ cần ngày hết hạn của giấy tờ đó. Tải ảnh lỗi thì hồ sơ vẫn lưu, form giữ nguyên để bấm Lưu thử lại (không tạo hồ sơ trùng).
- API mới `GET /quan-ly-nhan-su/ho-so/{id}/day-du`. Danh sách hồ sơ trả thêm `nguoi_dung_id`.

### 3.5. Sắp danh sách nhân sự theo mã
Sắp theo chức danh, rồi mã nhân viên (độ dài mã trước, nên PX0003 < PX0016 và vẫn đúng nếu sau này có PX10000). Chưa có mã thì xếp cuối. Áp dụng cho trang Hồ sơ của quản lý nhân sự và trang Nhân sự vận hành của quản lý.

### 3.6. Kiểm tra
- **Unit test:** 1.310 đạt (4 test mới cho Tổng quan, sửa 1 test về thứ tự sắp xếp).
- **HTTP trên dữ liệu dev (chỉ đọc):** đủ API mới; mỗi vai trò gọi API của vai trò khác bị 403.
- **Giao diện giả lập:** Tổng quan 29/29, Hồ sơ + Tài khoản 36/36 (bấm dòng, phóng to ảnh, chọn ảnh sai / đúng, lưu kèm ảnh khi thêm và sửa, ảnh lỗi rồi lưu lại).
- **Chưa thử tải ảnh thật lên** (để không ghi vào hồ sơ đang có).

### 3.7. Cần biết
- **Môi trường dev (29/11):** container backend chưa nhận `CLOUDINARY_URL` trong `backend/.env` (container tạo trước khi thêm biến). Đã chạy `docker compose up -d backend` để đọc lại; nếu không thì mọi lần tải ảnh trên dev đều lỗi.
- **Bản sao lưu** trang cũ (trang-chu, ho-so, tai-khoan) nằm trong thư mục tạm của phiên làm việc, có thể mất. Muốn khôi phục thì lấy từ git (commit trước `5f98666`).

---

## 4. `feature/vanh-xu-ly-su-co` (PR #68): trang Gán xe, "không đến" do phụ xe xác nhận

- **Tạo nhánh từ:** `main` tại `6cde8b3` (PR #67), 26/11 08:34. **Merge:** 29/11 02:01.
- **Ai cần đọc:** người phụ trách **quầy vé** và **phụ xe** (mục 4.3, 4.6), **điều độ viên** (mục 4.2).

Nhánh ban đầu mở để làm **xử lý khi xe gặp sự cố, trước giờ chạy và khi đang chạy**. Trong lúc rà soát, chúng tôi phát hiện cách hệ thống tự tính khách **"không đến"** theo giờ trên lịch gây phạt oan khi chuyến trễ, nên phần này được sửa trước. Phần sự cố còn lại mới dừng ở mức đề xuất ([mục 6](#6-việc-còn-mở-tổng-hợp)).

### 4.1. Lịch sử

| Thời gian | Việc | Kết quả |
|---|---|---|
| 26/11 08:34 | Tạo nhánh, rà soát nghiệp vụ sự cố (UC-17, 19, 20, 41) so với code | Lập bảng những gì đã có và còn thiếu |
| 26/11 08:46 – 08:51 | Dữ liệu mẫu trên **DB dev** không theo lịch chạy và chu trình | Sinh lại theo đúng lịch. Chỉ sửa DB dev, **không có trong git** (mục 4.5) |
| 26/11 08:57 | Thắc mắc vì sao chuyến ngày 06/11 đã gán xe không hiện ở trang Gán xe | Đúng thiết kế: trang chỉ hiện chu trình sắp chạy hoặc đang hoãn |
| 26/11 09:03 – 09:05 | Trang Gán xe chưa có tìm kiếm và bộ lọc | **Đã làm** (mục 4.2) |
| 26/11 09:07 | Cảnh báo của chuyến đã qua lâu không còn tác dụng | Đề xuất mục "Quá hạn, chờ chốt" và "Dời giờ" |
| 26/11 09:47 | Vanh **không muốn có "Dời giờ"**: xe không có khách vẫn phải chạy, điều độ viên luôn phải gán xe | Bỏ "Dời giờ" và "Quá hạn". Liệt kê ngoại lệ A–D. Phát hiện **2 lỗi** của job tự động |
| 26/11 09:58 | Chạy lại 2 lỗi trên bản sao DB, ví dụ An, Bình, Chi | **Cả hai lỗi xảy ra thật** |
| 26/11 10:03 | Vanh đề xuất: **phụ xe thao tác xong mới tính "không đến"**, không dựa vào mốc giờ cứng | Đồng ý |
| 26/11 10:06 | Vanh chốt: tính **ngay khi phụ xe bấm "Bắt đầu di chuyển" và tích từng người** (phụ xe linh động đợi, VD 10:00 → 10:10) | Đề xuất thêm nút **Hoàn tác** và **chặn đi sớm** |
| 27/11 13:46 | Kiểm tra các job tự động liên quan tới phụ xe | 10 job, 2 job tự đổi vé khách |
| 27/11 13:55 | Vanh chốt: chỉ bỏ 2 job; **đồng ý** Hoàn tác và chặn đi sớm | Bắt đầu code |
| 27/11 13:57 – 14:01 | Sửa code, tài liệu, test | **Đã làm** (mục 4.3). 14/14 kiểm tra trên bản sao DB |
| 27/11 14:13 – 17:35 | Giải thích 3 chỗ phải sửa theo | Vanh **đồng ý bỏ mốc 5 phút** khi thu tiền mặt |
| 27/11 17:39 | Viết tài liệu, commit, push | |
| 29/11 01:01 – 01:06 | Rà lại tài liệu và sơ đồ còn ghi theo cách cũ | Đồng bộ thêm 5 tài liệu và 4 sơ đồ (mục 4.6), push |
| 29/11 02:01 | Vanh merge #68 | |

### 4.2. Trang Gán xe: tìm kiếm và bộ lọc (26/11 09:05)

**Vấn đề:** điều độ viên phải cuộn qua toàn bộ chu trình mới tìm được chuyến cần xử lý.

**Đã làm:**
- **Ô tìm kiếm** theo mã chuyến, biển số (kể cả xe chạy thay), tên / mã tuyến, điểm đi / đến, loại xe. Không cần dấu ("bac ha" ra "Bắc Hà"), không cần gạch ("29k177777" ra "29K1 - 77777"). Nhiều từ thì phải khớp tất cả. Esc để xóa.
- **Ô chọn:** tuyến (khi phụ trách từ 2 tuyến), loại xe, khoảng 3/5/7 ngày, ngày khởi hành.
- **Nút tình trạng kèm số lượng:** Tất cả · Cần chú ý · Chưa gán xe · Đang hoãn · Đã gán xe · Xe chạy thay.
- **Khi đang lọc:** nút "✕ Xóa lọc" và dòng "Đang hiện X / Y chu trình". Không tìm thấy khi xem 3 hoặc 5 ngày thì có nút "Tìm trong 7 ngày tới". Nhớ bộ lọc trong tab. Bấm thông báo về chuyến đang bị lọc ẩn thì tự bỏ lọc.

**Giới hạn:** chỉ tìm trong chuyến sắp chạy tối đa 7 ngày và chuyến đang hoãn.

**File:** `frontend/nhan-vien/dieu-do/gan-xe.html`, `gan-xe.js`, `gan-xe.css`. **Kiểm tra:** 25 kiểm tra giả lập với dữ liệu dev.

### 4.3. "Không đến" do phụ xe xác nhận, bỏ 2 job tự động (27/11)

**Vấn đề, ví dụ:** chuyến 11:30 Hà Nội – Bắc Hà, đón Mỹ Đình 11:30 và Nội Bài 12:00. Tới 11:30 chưa có xe nên chuyến "đang hoãn", 13:00 mới có xe.

| Khách | Vé | Đón ở |
|---|---|---|
| An | Đã trả tiền | Mỹ Đình |
| Bình | Đã trả tiền | Nội Bài |
| Chi | Giữ chỗ, trả tại quầy | Nội Bài |

- **Lỗi 1, job `quet_no_show`:** còn 5 phút tới giờ đón mà khách chưa lên thì đánh dấu "không đến", không xét xe đã chạy chưa. 11:55 **Bình bị tính "không đến"** dù chưa có xe: bị cộng vi phạm (3 lần / 30 ngày thì khóa thanh toán tại quầy), mất quyền hủy nhận hoàn tiền.
- **Lỗi 2, job `quet_ve_qua_gio_chay`:** qua giờ khởi hành thì hủy mọi vé giữ chỗ chưa trả. 11:30 **vé của Chi bị hủy**, ghế mở bán lại, trái với `NGHIEP_VU.md` (vé giữ tới giờ tại điểm đón).

**Quyết định đã chốt:**

| Quyết định | Lý do |
|---|---|
| **Không có job tự đánh dấu "không đến"** | Chỉ người trên xe biết khách có tới không; giờ trên lịch sai khi xe trễ / hoãn |
| Đánh dấu **ngay khi phụ xe bấm "Bắt đầu di chuyển" và tích từng khách** | Phụ xe linh động đợi; khi tích là đã quyết định bỏ khách lại |
| Vé **trả tại quầy chưa trả** cũng chuyển "không đến"; vé **giữ tạm có hạn** thì không | Bỏ job thì phải có chỗ xử lý thay; vé giữ tạm tự hết hạn |
| **Nút Hoàn tác** khi xe chưa tới điểm kế tiếp (chỉ vé đã trả tiền) | Sửa khi tích nhầm hoặc khách đuổi kịp xe |
| **Chặn đi sớm** ở điểm đón dọc đường khi còn khách chưa lên | Khách đến đúng hẹn không bị phạt |
| **Không có "Dời giờ"** | Đã có luồng: đang hoãn → gán xe → xuất phát muộn |
| **Bỏ mốc 5 phút khi thu tiền mặt**, kể cả chuyến đúng giờ (27/11 17:31) | Quầy thu được tới khi phụ xe rời điểm |

**Ba chỗ phải sửa theo khi bỏ 2 job:**
- **Thu tiền mặt tại quầy:** không chặn theo giờ; thu được khi vé còn "giữ chỗ" và chuyến chưa hoàn thành / hủy.
- **Vé giữ tạm có hạn:** job `quet_ve_het_han` dọn mọi vé quá hạn, kể cả chuyến đã qua giờ (trước đây phần này do job hủy vé lo).
- **Thống kê và in vé ở quầy:** vé "không đến" chỉ tính đã bán và in được khi **đã thu tiền** (`gio_thanh_toan`).

**Chưa thay đổi:** khi chuyến trễ, quầy tạo QR, khách trả online, khách tự hủy giữ chỗ **vẫn tính theo giờ trên lịch**.

**File chính:** `services/khong_den_service.py` (**mới**), `di_chuyen_service.py`, `chuyen_xe_service.py`, `routes/phu_xe.py` (API `POST /phu-xe/chuyen/{id}/ve/{ve_id}/hoan-tac-khong-den`), `ve_repository.py`, `ve_lock_repository.py`, `quay_ve_service.py`, `quay_ve_repository.py` (14 truy vấn), `routes/quay_ve.py`, `main.py`; xóa `jobs/quet_no_show.py`, `jobs/quet_ve_qua_gio_chay.py`; giao diện `phu-xe/chuyen-dang-chay.html`.

**Kiểm tra:** 14/14 trên bản sao DB với ví dụ An / Bình / Chi; unit test 1.306 đạt.

### 4.4. Cách chạy sau khi sửa

| Tình huống | Kết quả |
|---|---|
| Chuyến chưa chạy hoặc đang hoãn | Không ai bị tính "không đến"; vé giữ chỗ không bị hủy |
| Bấm "Bắt đầu di chuyển" khi còn khách chưa lên | Phải tích từng người; người được tích chuyển "không đến", ghi vi phạm, được báo |
| Bấm "Ở lại xử lý tiếp" | Không ai bị tính |
| Điểm dọc đường, chưa tới giờ đón, còn khách chưa lên | Nút đi bị khóa (backend cũng chặn) |
| Xe đang đi, chưa tới điểm kế tiếp, vé đã trả tiền | "Hoàn tác, khách đã lên xe": gỡ vi phạm, gỡ khóa nếu do chính lần này, báo khách |
| Bấm "Đã đến" | Không đánh dấu ai |

### 4.5. Dữ liệu mẫu trên DB dev (26/11, không có trong git)
Xóa dữ liệu mẫu cũ (38 chuyến, 360 vé…); sinh lại theo từng cặp lịch chạy, 16 ngày trước tới 4 ngày sau: 80 chu trình (160 chuyến), 1.494 vé, 14 đơn hàng, 13 khoản hoàn, 3 biên chế, kèm các tình huống hủy giữa đường, sự cố, đang hoãn, chưa gán xe, xe chạy thay. Giữ nguyên 80 chuyến Vanh tự sinh. Dòng mẫu có id bắt đầu `de000000-`.

### 4.6. Đồng bộ tài liệu và sơ đồ (29/11 01:01)

| Tài liệu | Chỗ sửa |
|---|---|
| `NGHIEP_VU.md` | Vé trả tại quầy giữ tới khi **xe rời điểm đón**; mốc X phút chỉ dùng cho tự hủy; khách chưa lên phải tích từng người; thu tiền mặt không chặn theo giờ; tìm kiếm / bộ lọc Gán xe; quy tắc rời điểm ở UC-15 |
| `ARCHITECTURE.md`, `DATABASE.md`, `CONTRIBUTING.md` | Bỏ nhắc job no-show, thông báo "không đến" do phụ xe, khóa thanh toán tự gỡ khi hoàn tác |
| `UML_DIAGRAMS.md`, `bao-cao/puml/` | Vẽ lại AD_UC05, AD_UC12, AD_UC15, AD_UC44 |

`bao-cao/` không nằm trong git; ảnh PNG của 4 sơ đồ **chưa xuất lại**.

---

## 5. `feature/vanh-cai-thien-quan-ly` (PR #67): trang Thống kê của quản lý

- **Tạo nhánh từ:** `main`, 25/11 22:17. **Merge:** 26/11 08:11 (`6cde8b3`).

### 5.1. Lịch sử

| Thời gian | Việc | Kết quả |
|---|---|---|
| 25/11 22:12 – 22:14 | Xóa 2 file SQL dữ liệu mẫu Supabase (`backend/scripts/demo_du_lieu_supabase.sql`, `xoa_demo_...`, chưa từng commit) | Dữ liệu đã chạy trên Supabase vẫn giữ |
| 25/11 22:17 | Pull `main`, tạo nhánh | |
| 25/11 23:00 – 23:04 | Vanh: quản lý chưa có trang Thống kê, muốn thật chi tiết và khoa học; làm luôn cả 3 đợt | **Đã làm** mục 5.2 |
| 25/11 23:26 | Dữ liệu dev ít, không thấy được thống kê | Chèn thẳng dữ liệu mẫu vào DB dev (không qua migration, không có trong git) |
| 25/11 23:30 – 23:39 | Nền tím nhạt → trắng; thẻ bị chìm → viền + bóng; sidebar nhiều tab → gộp nhóm | **Đã làm** mục 5.3 |
| 26/11 00:01 | Hỏi "mới phát sinh" nghĩa là gì | Kỳ trước bằng 0 nên không tính được %; đề xuất đổi thành "kỳ trước: 0" (chưa làm) |
| 26/11 08:09 – 08:11 | Push, Vanh merge #67 | |
| 26/11 08:16 – 08:32 | Production: đăng nhập chậm, Thống kê lỗi "Not Found" | Render ngủ (bản miễn phí); deploy lỗi vì merge lúc Supabase đang tạm dừng → hướng dẫn **Manual Deploy → Deploy latest commit** |

### 5.2. Trang Thống kê
- **7 tab:** Tổng quan, Doanh thu, Chuyến & lấp đầy, Vé & khách hàng, Gửi hàng, Hoàn tiền, Xe & nhân sự. Đăng nhập bằng quản lý thì vào thẳng trang này.
- **Thẻ số** có so sánh kỳ trước; **biểu đồ** vẽ tay (một trục, màu đã kiểm tra cho người mù màu, bảng nổi khi di chuột); bảng số liệu; **xuất Excel**; danh sách **Cần xử lý**.
- **Quy ước tính:**
  - Tiền theo **ngày thu**: vé theo `gio_thanh_toan`; hoàn tiền theo thời điểm xác định (kể cả đang chờ); hàng như trang gửi hàng.
  - Chuyến theo **ngày khởi hành**.
  - Lấp đầy = ghế khác nhau đã bán / tổng ghế của chuyến đã chạy.
  - Đúng giờ = xuất phát trễ không quá 15 phút.
  - Kỳ đang dở so với cùng số ngày của kỳ trước.
- **Không làm được:** lợi nhuận (không có chi phí); hiệu suất theo tài xế (chuyến không lưu tổ lái) → thống kê theo xe.
- **File:** `repositories/thong_ke_quan_ly_repository.py`, `services/thong_ke_quan_ly_service.py`, `GET /quan-ly/thong-ke/{tab}`, `quan-ly/thong-ke.html|js|css`, `thong-ke-bieu-do.js`, test `test_thong_ke_quan_ly.py`.
- **Kiểm tra:** 26 kiểm tra service, 20 HTTP, 60 giao diện giả lập.

### 5.3. Giao diện quản lý
- **Nền trắng** cho các trang quản lý (`nv-nen-trang`, chỉ khi menu là của quản lý).
- **Thẻ có viền + bóng** để nổi trên nền trắng (thẻ, khung giá vé, lịch chạy, khu vực, xe, loại xe, tuyến, ngày ở trang Chuyến).
- **Sidebar gộp nhóm:** Thống kê, "Mạng lưới tuyến", "Đội xe", "Vận hành & giá vé", "Tài khoản & nhật ký"; nhớ nhóm đang mở.

---

## 6. Việc còn mở (tổng hợp)

**Sự cố trước giờ chạy** (đề xuất 26/11 09:48, nhánh #68):

| Ngoại lệ | Hiện tại | Đề xuất | Trạng thái |
|---|---|---|---|
| A. Chưa tìm được xe | Giữ "đang hoãn" | Hoãn quá 6 tiếng thì báo quản lý | Chưa làm |
| B. Đã gán xe, tới giờ thì xe hỏng | **Kẹt:** quá giờ khởi hành không đổi xe được | Cho đổi xe khi chưa xuất phát, kể cả quá giờ; cảnh báo "quá giờ 30 phút chưa xuất phát"; phụ xe báo xe hỏng tại bến | **Đã làm** (nhánh 1) |
| C. Bất khả kháng | Chưa có cách hủy | Chỉ quản lý hủy, ghi lý do, hoàn 100% | Chờ chốt |
| D. Xe đã chạy nhưng không ghi nhận được | Treo ở "Chưa khởi hành" | Quản lý xác nhận đã chạy | Chờ chốt |

**Sự cố khi đang chạy:** đã làm ở nhánh 1 (chạy tiếp, điều xe thay 1 lần, hủy phần còn lại, hoàn sau 3 tiếng do điều độ viên bấm, báo trễ). Còn: đổi xe thay khác khi xe thay cũng hỏng; khách **tự hủy online** vé đã trả khi chuyến hoãn / sự cố lỗi nhà xe (UC-41 — hiện chỉ quầy vé hủy được); hàng gửi trên chuyến bị hủy giữa đường (`HANG_KHI_CHUYEN_HUY_GIUA_DUONG.md`, nhóm gửi hàng chốt).

**Phân quyền (nhánh 1):** kế toán chưa có API nào (UC-22 xác nhận chuyển khoản hoàn tiền); quản lý nhân sự chưa xem được trang Thống kê dù `NGHIEP_VU.md` mục 8.9 cho phép.

**Khác:**
- Mở QR và trả online cho chuyến trễ.
- Trang Thống kê: "mới phát sinh" → "kỳ trước: 0"; nút Xuất Excel và tên 2 nhóm sidebar bị xuống dòng ở màn hẹp.
- Trang Chuyến của quản lý: nhãn biển số "51H1 - DỰ PHÒNG" bị vỡ dòng.
- Xuất lại ảnh PNG các sơ đồ đã sửa `.puml` trong `bao-cao/hinh/`: 4 sơ đồ cũ + AD_UC17, AD_UC19, AD_UC20.
- Nhóm B giao diện phụ xe (nút Back Android, chữ nhỏ, cột dính trên máy tính bảng ngang, trang báo hư hỏng hàng); quyền xem chuyến của phụ xe tính theo xe gốc.

**19 unit test lỗi có sẵn từ trước** (không do các nhánh trên): `test_lich_su_ve` (2), `test_thong_bao_khach` phần IPN (6), `test_ve_le` (7), `test_vnpay_truy_van` (4).
