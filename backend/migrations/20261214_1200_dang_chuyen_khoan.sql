-- Kế toán bấm "Bắt đầu chuyển khoản" trước khi tự chuyển tiền ngoài hệ thống — chốt 14/12/2026 (Vanh).
-- Mục đích: 2 kế toán không cùng chuyển 1 khoản (hệ thống chỉ chặn được GHI NHẬN 2 lần, không chặn được CHUYỂN 2 lần).
-- - dang_chuyen_khoan_boi / _luc: ai đang chuyển, từ lúc nào. Chỉ người đó mới xác nhận đã chuyển được; người khác thấy tên
--   và chỉ "nhận thay" khi đã hỏi lại. Xong (hoặc "Thôi, chưa chuyển") thì xóa dấu.
-- - Hoàn vé: tài khoản nhận được LƯU TRƯỚC (khách đọc qua điện thoại), rồi mới bắt đầu chuyển; tai_khoan_nhap_boi / _luc
--   ghi ai nhập. Đang chuyển thì không sửa tài khoản, không thử hoàn qua VNPay.
ALTER TABLE lich_su_hoan_tien
    ADD COLUMN dang_chuyen_khoan_boi UUID NULL REFERENCES nguoi_dung(id),
    ADD COLUMN dang_chuyen_khoan_luc TIMESTAMPTZ NULL,
    ADD COLUMN tai_khoan_nhap_boi    UUID NULL REFERENCES nguoi_dung(id),
    ADD COLUMN tai_khoan_nhap_luc    TIMESTAMPTZ NULL,
    ADD CONSTRAINT hoan_tien_dang_chuyen_khoan_day_du
        CHECK ((dang_chuyen_khoan_boi IS NULL) = (dang_chuyen_khoan_luc IS NULL)),
    ADD CONSTRAINT hoan_tien_dang_chuyen_khoan_khi_cho
        CHECK (dang_chuyen_khoan_boi IS NULL OR trang_thai = 'cho_xu_ly'),
    ADD CONSTRAINT hoan_tien_dang_chuyen_khoan_can_tai_khoan
        CHECK (dang_chuyen_khoan_boi IS NULL OR (so_tai_khoan_nhan IS NOT NULL AND ten_ngan_hang_nhan IS NOT NULL
                                                 AND ten_chu_tai_khoan_nhan IS NOT NULL));

ALTER TABLE khieu_nai_don_hang
    ADD COLUMN dang_chuyen_khoan_boi UUID NULL REFERENCES nguoi_dung(id),
    ADD COLUMN dang_chuyen_khoan_luc TIMESTAMPTZ NULL,
    ADD CONSTRAINT khieu_nai_dang_chuyen_khoan_day_du
        CHECK ((dang_chuyen_khoan_boi IS NULL) = (dang_chuyen_khoan_luc IS NULL)),
    ADD CONSTRAINT khieu_nai_dang_chuyen_khoan_khi_cho
        CHECK (dang_chuyen_khoan_boi IS NULL OR trang_thai = 'cho_chi');
