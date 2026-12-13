-- Hoàn tác 20261214_1200: bỏ dấu "đang chuyển khoản" và người nhập tài khoản. Tài khoản đã lưu trước của khoản còn chờ vẫn giữ.
ALTER TABLE khieu_nai_don_hang
    DROP CONSTRAINT IF EXISTS khieu_nai_dang_chuyen_khoan_khi_cho,
    DROP CONSTRAINT IF EXISTS khieu_nai_dang_chuyen_khoan_day_du,
    DROP COLUMN IF EXISTS dang_chuyen_khoan_luc,
    DROP COLUMN IF EXISTS dang_chuyen_khoan_boi;

ALTER TABLE lich_su_hoan_tien
    DROP CONSTRAINT IF EXISTS hoan_tien_dang_chuyen_khoan_can_tai_khoan,
    DROP CONSTRAINT IF EXISTS hoan_tien_dang_chuyen_khoan_khi_cho,
    DROP CONSTRAINT IF EXISTS hoan_tien_dang_chuyen_khoan_day_du,
    DROP COLUMN IF EXISTS tai_khoan_nhap_luc,
    DROP COLUMN IF EXISTS tai_khoan_nhap_boi,
    DROP COLUMN IF EXISTS dang_chuyen_khoan_luc,
    DROP COLUMN IF EXISTS dang_chuyen_khoan_boi;
