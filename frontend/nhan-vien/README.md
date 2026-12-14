Giao diện cán bộ (HTML/CSS/JS tĩnh, không framework — `ARCHITECTURE.md` mục 3). Đăng nhập chung ở `dang-nhap.html` (quên mật khẩu: `quen-mat-khau.html`), sau đó chuyển tới thư mục của vai trò:

| Thư mục | Vai trò | Nghiệp vụ |
|---|---|---|
| `quan-ly/` | `quan_ly` | `NGHIEP_VU.md` mục 8.7 — danh mục (khu vực, điểm đón/trả, tuyến, loại xe, xe, giá vé, lịch chạy, chuyến), nhân sự, thống kê, giao diện khách hàng, nhật ký điều độ |
| `quan-li-nhan-su/` | `quan_ly_nhan_su` | mục 8.9 — hồ sơ nhân sự, tài khoản cán bộ, nhật ký |
| `dieu-do/` | `dieu_do_vien` | mục 8.6 — gán xe, điều hành sự cố, tra cứu, tổng quan, nhật ký |
| `phu-xe/` | phụ xe (giao diện di động) | mục 8.2 |
| `quay-ve/` | `nhan_vien_quay_ve` | mục 8.4 — bán vé, tra cứu vé, thống kê |
| `gui-hang/` | `nhan_vien_gui_hang` | mục 8.5, mục 10 và `NGHIEP_VU_GUI_HANG.md` |
| `ke-toan/` | `ke_toan` | mục 8.8 — tổng quan, hoàn tiền vé, chi bồi thường khiếu nại, lịch sử chi |

`shared/auth-check.js` dùng chung cho các trang cán bộ; mã dùng chung với trang khách nằm ở `frontend/shared/`.
