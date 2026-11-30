-- Nhánh feature/vanh-su-co-va-dieu-do (29/11/2026), nhóm A xử lý sự cố phía phụ xe:
-- 1) Phụ xe báo XE HỎNG TRƯỚC GIỜ CHẠY (chuyến chưa xuất phát). Không tự hoãn — chỉ báo điều độ viên; trong lúc còn báo thì chưa
--    cho xuất phát. Hết báo khi phụ xe bấm "Xe đã sửa xong", điều độ viên xác nhận xe chạy được, hoặc chuyến được đổi / gỡ xe.
-- 2) Lưu LÝ DO HOÃN để phụ xe (và điều độ viên) biết chuyến đang hoãn vì gì. Hết hoãn thì xóa.
-- 3) Bảng DIỄN BIẾN của chuyến: ai làm gì, lúc nào (phụ xe báo hỏng / báo sự cố; điều độ viên hoãn, bỏ hoãn, đổi xe, cho xe chạy
--    thay, trả xe gốc, gỡ xe...) — để phụ xe thấy điều độ viên đã quyết định gì.
ALTER TABLE chuyen_xe ADD COLUMN ly_do_hoan TEXT NULL;
ALTER TABLE chuyen_xe ADD COLUMN bao_xe_hong_luc TIMESTAMPTZ NULL;
ALTER TABLE chuyen_xe ADD COLUMN bao_xe_hong_mo_ta TEXT NULL;
ALTER TABLE chuyen_xe ADD CONSTRAINT chuyen_xe_bao_xe_hong_du CHECK ((bao_xe_hong_luc IS NULL) = (bao_xe_hong_mo_ta IS NULL));

CREATE TABLE su_kien_chuyen (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chuyen_id   UUID NOT NULL REFERENCES chuyen_xe(id) ON DELETE CASCADE,
    loai        TEXT NOT NULL CHECK (loai IN (
                    'bao_xe_hong', 'xe_da_sua_xong', 'xac_nhan_xe_chay_duoc', 'bao_su_co',
                    'bao_hoan', 'bo_hoan', 'gan_xe', 'doi_xe', 'xe_chay_thay', 'tra_xe_goc', 'go_xe'
                )),
    noi_dung    TEXT NOT NULL,
    nguoi_id    UUID NULL REFERENCES nguoi_dung(id),
    thoi_gian   TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX su_kien_chuyen_theo_chuyen ON su_kien_chuyen (chuyen_id, thoi_gian);
