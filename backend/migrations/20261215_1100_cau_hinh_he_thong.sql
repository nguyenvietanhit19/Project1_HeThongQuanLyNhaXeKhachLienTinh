-- Cấu hình chung do quản lý sửa (chốt 15/12/2026, Vanh) — dạng khóa → giá trị, mỗi khóa 1 dòng.
-- Hiện chỉ có `hotline`: hotline CHUNG của nhà xe (khác hotline riêng từng văn phòng ở diem_don_tra.sdt_lien_he), hiện ở
-- thanh trên trang khách hàng, trang tra cứu đơn, biên nhận gửi hàng, biên bản khiếu nại. Trước đây gán cứng ở 3 file frontend.
-- Khóa nào được phép và kiểm tra giá trị ra sao do backend quy định (services/cau_hinh_service.py).
CREATE TABLE cau_hinh_he_thong (
    khoa           TEXT PRIMARY KEY,
    gia_tri        TEXT NOT NULL,
    nguoi_sua_id   UUID NULL REFERENCES nguoi_dung(id),
    thoi_gian_sua  TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO cau_hinh_he_thong (khoa, gia_tri) VALUES ('hotline', '0123459999');
