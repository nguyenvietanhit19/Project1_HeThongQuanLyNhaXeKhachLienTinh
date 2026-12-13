-- Hoàn tác 20261214_1000: xóa các khoản hoàn lý do thanh_toan_khong_ghi_nhan trước khi trả lại ràng buộc cũ.
DELETE FROM lich_su_hoan_tien WHERE ly_do = 'thanh_toan_khong_ghi_nhan';
ALTER TABLE lich_su_hoan_tien DROP COLUMN ma_giao_dich_cong_da_tru;
ALTER TABLE lich_su_hoan_tien DROP COLUMN ma_tham_chieu_vnpay_da_tru;
ALTER TABLE lich_su_hoan_tien DROP CONSTRAINT lich_su_hoan_tien_ly_do_check;
ALTER TABLE lich_su_hoan_tien ADD CONSTRAINT lich_su_hoan_tien_ly_do_check CHECK (ly_do IN (
    'bat_kha_khang_khong_hoan_thanh', 'loi_nha_xe_giua_duong', 'hoan_truoc_gio_chay', 'tu_dong_hoan_qua_3_tieng'
));
