# Lịch sử thay đổi

Nhật ký các nhánh do **Vanh** làm (cùng Claude Code): vấn đề, lý do, quyết định đã chốt, thay đổi, kiểm tra và việc còn mở.

- **Giờ ghi trong tài liệu:** giờ Việt Nam (UTC+7).
- **Cách đọc:** nhánh mới nhất ở trên. Mỗi nhánh có bảng lịch sử, rồi tới các mục chi tiết.
- **Trước đây** file này tên là `THAY_DOI_NHANH_XU_LY_SU_CO.md` và chỉ ghi nhánh xử lý sự cố. Đổi tên ngày 29/11/2026 để gom mọi nhánh.

| # | Nhánh | PR | Thời gian | Trạng thái | Nội dung chính |
|---|---|---|---|---|---|
| 1 | `feature/vanh-su-co-va-dieu-do` | — | 29/11 03:39 – nay | **Đang làm, chưa merge** | Điều độ viên 4 tab (Tổng quan, Điều hành, Gán xe, Tra cứu); gỡ xe; đổi xe khi đã quá giờ; báo / bỏ hoãn |
| 2 | `feature/vanh-phan-quyen-vai-tro` | #70 | 29/11 02:53 – 03:38 | Đã merge | Quản lý chỉ giám sát, không làm thay vai trò khác; nút "Nhắc điều độ viên phụ trách" |
| 3 | `feature/vanh-tra-cuu-bien-che` | #69 | 29/11 02:03 – 02:52 | Đã merge | Tra cứu ai thuộc xe nào, tuyến nào; Tổng quan quản lý nhân sự; hộp chi tiết hồ sơ, thêm ảnh |
| 4 | `feature/vanh-xu-ly-su-co` | #68 | 26/11 08:34 – 29/11 02:01 | Đã merge | Tìm kiếm, bộ lọc trang Gán xe; "không đến" do phụ xe xác nhận, bỏ 2 job tự động |
| 5 | `feature/vanh-cai-thien-quan-ly` | #67 | 25/11 22:17 – 26/11 08:11 | Đã merge | Trang Thống kê của quản lý; nền trắng, bóng thẻ, sidebar nhóm |

Tổng hợp việc còn mở của mọi nhánh ở [mục 6](#6-việc-còn-mở-tổng-hợp).

---

## 1. `feature/vanh-su-co-va-dieu-do`: giao diện điều độ viên, xe hỏng trước giờ chạy

- **Tạo nhánh từ:** `main` tại `7e6df8a` (PR #70), 29/11.
- **Trạng thái:** đã commit, push lên nhánh; **chưa merge**, còn làm tiếp trên nhánh này.
- **Ai cần đọc:** người phụ trách **điều độ viên** (trang mới, đổi trang mặc định khi đăng nhập) và **phụ xe** (menu ☰, "Tài khoản của tôi", trang "Chuyến của tôi").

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

### 1.4. File đã sửa

| Nhóm | File |
|---|---|
| Backend | `repositories/dieu_do_repository.py` (bảng điều hành, tra cứu, gỡ xe, đặt hoãn, số liệu kèm theo), `services/dieu_do_service.py`, `routes/dieu_do.py`, `schemas/dieu_do_schema.py` |
| Giao diện | **Mới:** `dieu-do/dieu-hanh.html` / `.js` / `.css`, `dieu-do/tra-cuu.html` / `.js`, `dieu-do/dd-chuyen.js` (thẻ chuyến, hộp chi tiết, thao tác dùng chung). **Sửa:** `dieu-do/menu.js` (4 tab), `gan-xe.js` (Gỡ xe), `thong-ke.js` / `.css` (liên kết sang Điều hành), `dang-nhap.html` (vào Tổng quan) |
| Mã nhân viên, tuyến phụ trách | `schemas/nguoi_dung_schema.py`, `repositories/nguoi_dung_repository.py`, `services/mat_khau_service.py`, `quan-ly/nav.js`, `quan-ly/tai-khoan.js`, `quan-ly/style.css`, `dieu-do/menu.js`, thư mục `phu-xe/` (menu ☰, "Tài khoản của tôi", "Chuyến của tôi") |
| Đếm vé, thẻ chuyến của quản lý | `repositories/chuyen_xe_repository.py`, `schemas/chuyen_quan_ly_schema.py`, `quan-ly/chuyen.html`, `quan-ly/chuyen-chi-tiet.js`, `quan-ly/style.css` |
| Tài liệu | `NGHIEP_VU.md` mục 8.6 (đoạn mở đầu, điểm 3, điểm 7 và 8 mới), UC-44 |
| Test | **Mới** `test_dieu_hanh.py` (11 test); sửa 2 test cũ trong `test_dieu_do_service.py` (quá giờ chưa xuất phát vẫn gán / đổi xe được) |

### 1.5. Kiểm tra
- **Unit test:** 1.328 đạt; 19 lỗi có sẵn từ trước.
- **HTTP trên bản sao DB (đã xóa), 15/15:** gỡ xe chu trình; gỡ lần 2 báo lỗi; chuyến quá giờ đã gán xe hiện ở bảng Điều hành; **đổi xe khi đã quá giờ**; báo hoãn / bỏ hoãn và các trường hợp lỗi; gỡ xe chuyến quá giờ → đang hoãn, vẫn ở cột Cần xử lý; quản lý gọi vào bị 403; chuyến tuyến khác bị 403; tra cứu và giới hạn 92 ngày.
- **Giao diện giả lập, dữ liệu dev thật, 19/19:** đúng số thẻ từng cột, nút theo tình trạng, mở hộp chọn xe đúng chu trình, gỡ xe gọi đúng API, thẻ đổi cột nháy sáng, tìm kiếm; tra cứu: bảng, chip ngày, tìm gửi lên máy chủ, mở chi tiết.
- **Chưa xem trên trình duyệt thật.**

### 1.6. Chưa làm ở nhánh này
- Phụ xe tự **báo xe hỏng tại bến** (đề xuất, chờ chốt — sửa vào trang phụ xe của thành viên khác).
- **Hoãn quá 6 tiếng thì báo quản lý** (ngoại lệ A).
- Khách **tự hủy vé đã trả** khi chuyến đang hoãn (UC-41) — hiện chỉ quầy vé hủy được.
- **Sự cố trên đường** (cho chạy tiếp, xe thay giữa đường, hủy phần còn lại, tự hoàn tiền sau 3 tiếng): làm ở đợt sau, đã chừa chỗ trong tab Điều hành.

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
| B. Đã gán xe, tới giờ thì xe hỏng | **Kẹt:** quá giờ khởi hành không đổi xe được | Cho đổi xe khi chưa xuất phát, kể cả quá giờ; cảnh báo "quá giờ 30 phút chưa xuất phát" | Chưa làm |
| C. Bất khả kháng | Chưa có cách hủy | Chỉ quản lý hủy, ghi lý do, hoàn 100% | Chờ chốt |
| D. Xe đã chạy nhưng không ghi nhận được | Treo ở "Chưa khởi hành" | Quản lý xác nhận đã chạy | Chờ chốt |

**Sự cố khi đang chạy:** chuyến kẹt ở `gap_su_co` (không có thao tác chạy tiếp); chưa có xe thay giữa đường; chưa có hủy chuyến vì sự cố khách quan kèm hoàn tiền; chưa có job tự hoàn tiền sau 3 tiếng (thiếu cột giờ báo sự cố); khách tự hủy vé đã trả (UC-41) đang bị từ chối. 4 câu hỏi chờ chốt.

**Phân quyền (nhánh 1):** kế toán chưa có API nào (UC-22 xác nhận chuyển khoản hoàn tiền); quản lý nhân sự chưa xem được trang Thống kê dù `NGHIEP_VU.md` mục 8.9 cho phép.

**Khác:**
- Mở QR và trả online cho chuyến trễ.
- Trang tra cứu chuyến đã chạy cho điều độ viên.
- Trang Thống kê: "mới phát sinh" → "kỳ trước: 0"; nút Xuất Excel và tên 2 nhóm sidebar bị xuống dòng ở màn hẹp.
- Trang Chuyến của quản lý: nhãn biển số "51H1 - DỰ PHÒNG" bị vỡ dòng.
- Xuất lại ảnh PNG của 4 sơ đồ trong `bao-cao/hinh/`.
- Dọn các chuyến test cũ quá hạn trên DB dev (chỉ khi Vanh đồng ý).

**19 unit test lỗi có sẵn từ trước** (không do các nhánh trên): `test_lich_su_ve` (2), `test_thong_bao_khach` phần IPN (6), `test_ve_le` (7), `test_vnpay_truy_van` (4).
