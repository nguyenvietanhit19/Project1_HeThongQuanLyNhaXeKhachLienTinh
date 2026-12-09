-- Sửa nghiệp vụ khiếu nại (chốt lại 09/12/2026): LẬP BIÊN BẢN = vụ việc đã giải quyết bên ngoài, QUẢN LÝ ĐÃ ĐỒNG Ý và nhà xe nhận lỗi.
-- → Bỏ hẳn bước "chờ quản lý xác nhận" / "không xác nhận" trong hệ thống. Lập xong là có ngay hoàn 100% cước (chụp từ đơn)
--   + đền bù thêm (nhập trong form lập) → trạng thái "cho_chi" (chờ kế toán chuyển khoản) → "hoan_tat".

-- 1. Biên bản cũ đang chờ quản lý: chuyển sang chờ chi, hoàn cước = cước đơn, đền bù giữ nguyên (0).
--    Biên bản "không xác nhận" (nếu có) không còn ý nghĩa: xóa cùng nhật ký của nó.
ALTER TABLE khieu_nai_don_hang DROP CONSTRAINT khieu_nai_trang_thai_day_du;
ALTER TABLE khieu_nai_don_hang DROP CONSTRAINT khieu_nai_don_hang_trang_thai_check;

DELETE FROM lich_su_khieu_nai_don WHERE khieu_nai_id IN (SELECT id FROM khieu_nai_don_hang WHERE trang_thai = 'khong_xac_nhan');
DELETE FROM khieu_nai_don_hang WHERE trang_thai = 'khong_xac_nhan';
DELETE FROM lich_su_khieu_nai_don WHERE hanh_dong IN ('xac_nhan', 'khong_xac_nhan');

UPDATE khieu_nai_don_hang k SET trang_thai = 'cho_chi', tien_hoan_cuoc = d.gia_cuoc
FROM don_hang d WHERE d.id = k.don_hang_id AND k.trang_thai = 'cho_quan_ly';

-- 2. Bỏ các cột của bước quản lý xác nhận
ALTER TABLE khieu_nai_don_hang
    DROP COLUMN quan_ly_xac_nhan_id,
    DROP COLUMN thoi_gian_xac_nhan,
    DROP COLUMN ly_do_khong_xac_nhan;

-- 3. Trạng thái mới + ràng buộc đầy đủ thông tin
ALTER TABLE khieu_nai_don_hang ALTER COLUMN trang_thai SET DEFAULT 'cho_chi';
ALTER TABLE khieu_nai_don_hang ALTER COLUMN tien_hoan_cuoc SET NOT NULL;
ALTER TABLE khieu_nai_don_hang ADD CONSTRAINT khieu_nai_don_hang_trang_thai_check CHECK (trang_thai IN ('cho_chi', 'hoan_tat'));
ALTER TABLE khieu_nai_don_hang ADD CONSTRAINT khieu_nai_trang_thai_day_du CHECK (
    (trang_thai = 'cho_chi' AND ke_toan_chi_id IS NULL AND thoi_gian_chi IS NULL AND ma_giao_dich_chi IS NULL)
    OR (trang_thai = 'hoan_tat' AND ke_toan_chi_id IS NOT NULL AND thoi_gian_chi IS NOT NULL AND ma_giao_dich_chi IS NOT NULL)
);
ALTER TABLE khieu_nai_don_hang ADD CONSTRAINT khieu_nai_tien_hoan_cuoc_khong_am CHECK (tien_hoan_cuoc >= 0);

-- 4. Mỗi đơn tối đa 1 biên bản (không còn biên bản "không xác nhận" để lập lại)
DROP INDEX uq_khieu_nai_don_hieu_luc;
CREATE UNIQUE INDEX uq_khieu_nai_moi_don_mot_bien_ban ON khieu_nai_don_hang (don_hang_id);

-- 5. Nhật ký chỉ còn 3 loại việc
ALTER TABLE lich_su_khieu_nai_don DROP CONSTRAINT lich_su_khieu_nai_don_hanh_dong_check;
ALTER TABLE lich_su_khieu_nai_don ADD CONSTRAINT lich_su_khieu_nai_don_hanh_dong_check
    CHECK (hanh_dong IN ('khong_du_dieu_kien', 'lap', 'da_chi'));
