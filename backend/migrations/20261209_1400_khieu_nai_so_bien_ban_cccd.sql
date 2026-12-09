-- Biên bản khiếu nại in ra như văn bản thật: có SỐ BIÊN BẢN và SỐ CCCD/CMND của người đến khiếu nại (KHIEU_NAI_DON_HANG_GUI.md).
-- Số biên bản tự sinh dạng KN-20261209-0007 (ngày lập giờ VN + số thứ tự tăng dần toàn hệ thống, không dùng lại).
CREATE SEQUENCE seq_so_bien_ban_khieu_nai;

ALTER TABLE khieu_nai_don_hang
    ADD COLUMN so_bien_ban TEXT
        DEFAULT ('KN-' || to_char(now() AT TIME ZONE 'Asia/Ho_Chi_Minh', 'YYYYMMDD') || '-' || lpad(nextval('seq_so_bien_ban_khieu_nai')::text, 4, '0')),
    ADD COLUMN so_giay_to_nguoi_khieu_nai TEXT CHECK (so_giay_to_nguoi_khieu_nai ~ '^([0-9]{9}|[0-9]{12})$');

ALTER TABLE khieu_nai_don_hang ALTER COLUMN so_bien_ban SET NOT NULL;
ALTER TABLE khieu_nai_don_hang ADD CONSTRAINT uq_khieu_nai_so_bien_ban UNIQUE (so_bien_ban);
