-- Chi tiết hàng gửi (chốt 09/12/2026, NGHIEP_VU.md mục 10.1): ngoài loại hàng, nhân viên gửi hàng ghi rõ bên trong là gì
-- (VD "2 thùng quần áo, 1 đôi giày") để văn phòng nhận / phụ xe biết và có căn cứ khi khách khiếu nại mất, hư hỏng.
-- Bắt buộc với đơn tạo mới (kiểm ở API); đơn cũ để NULL. Sửa được như tên / SĐT (có nhật ký chỉnh sửa).

ALTER TABLE don_hang ADD COLUMN mo_ta_hang TEXT;

ALTER TABLE lich_su_chinh_sua_don DROP CONSTRAINT IF EXISTS lich_su_chinh_sua_don_truong_check;
ALTER TABLE lich_su_chinh_sua_don ADD CONSTRAINT lich_su_chinh_sua_don_truong_check
    CHECK (truong IN ('ten_nguoi_gui', 'sdt_nguoi_gui', 'ten_nguoi_nhan', 'sdt_nguoi_nhan', 'mo_ta_hang'));
