Giao diện khách hàng (`NGHIEP_VU.md` mục 8.1). HTML/CSS/JS tĩnh, không framework — xem `ARCHITECTURE.md` mục 3.

**Trang**
- **Trang chủ** `frontend/index.html` (đường dẫn `/`): ô tìm chuyến (điểm đi, điểm đến, ngày) và mục **Tuyến đường phổ biến** (thẻ do quản lý cấu hình, bấm là tìm luôn chặng đó). CSS/JS: `trang-chu.css`, `trang-chu.js` (tiền tố `.tc-*`). Đường dẫn cũ `/?di=…&den=…&ngay=…` tự chuyển sang trang kết quả.
- `tim-chuyen.html?di=KV001&den=KV005&ngay=2026-10-08` (UC-04, không cần đăng nhập): sửa hành trình tại chỗ, thanh chọn ngày, bộ lọc, sắp xếp; chọn chuyến → sơ đồ ghế + đặt vé (UC-05). CSS/JS: `tim-chuyen.css` (`.tk-*`), `tim-chuyen.js`.
- `ve-cua-toi.html` (Booking): vé sắp đi / đã đi / đã hủy, chi tiết lượt đặt, hủy vé. JS/CSS: `booking.js`, `booking.css`.
- `thong-bao.html`: thông báo của khách. `thong-bao.js`, `thong-bao.css`.
- `tra-cuu-don.html?ma=…`: tra cứu hành trình đơn gửi hàng (mở bằng QR trên biên nhận / nhãn), công khai, không hiện tên / SĐT / cước.
- `ket-qua-thanh-toan.html`: kết quả sau khi thanh toán VNPay. `cong-thanh-toan-gia.html`: cổng VNPay giả lập để demo (dùng khi `VNPAY_CHE_DO = gia_lap`). CSS: `thanh-toan.css`.
- `dang-nhap.html`, `dang-ky.html`, `quen-mat-khau.html` + `auth.css` (`.kh-*`), `otp-input.js`: UC-01/02/03.

**Mã dùng chung**
- `khung-trang.js`: thanh trên (có popup hotline) + footer + tiện ích chung; `ho-so.js`: cửa sổ "Tài khoản của tôi" (sửa họ tên, SĐT, đổi mật khẩu, đăng xuất).
- `tien-ich-ngay.js` (ngày giờ Việt Nam, định dạng tiền), `o-tim-kiem.js` (ô chọn điểm đi / đến, ngày, đổi chiều; mỗi trang tự định nghĩa `thucHienTim`), `dat-ve.js` (sơ đồ ghế, các bước đặt vé, thanh toán; trang chủ dùng để mở lại lượt đặt từ giỏ hàng `?tiep-tuc=MÃ`).
- Ở `frontend/shared/`: `api-client.js`, `hotline.js` (hotline chung do quản lý sửa, phần tử `[data-hotline]` tự cập nhật), `so-dien-thoai.js`, `thoi-gian-thuc.js` (WebSocket), `hanh-trinh-don.js|css`, `design-tokens.css`.
