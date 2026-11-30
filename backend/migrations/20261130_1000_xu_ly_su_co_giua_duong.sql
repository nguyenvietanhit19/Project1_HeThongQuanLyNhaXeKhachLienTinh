-- Nhánh feature/vanh-su-co-va-dieu-do (30/11/2026) — xử lý sự cố giữa đường (UC-19):
-- 1) Giờ xe thực sự dừng (phụ xe nhập khi báo "xe không đi tiếp được", mặc định lúc báo, chỉnh lùi được) — mốc tính 3 tiếng để
--    điều độ viên được bấm hoàn 100% với sự cố lỗi nhà xe. Giữ lại sau khi chuyến chạy tiếp (lịch sử).
-- 2) Thêm loại diễn biến: cho chạy tiếp, đổi nguyên nhân, cập nhật tình hình, điều xe thay giữa đường, hủy phần còn lại,
--    hoàn tiền vì chờ quá lâu, phụ xe báo trễ.
ALTER TABLE chuyen_xe ADD COLUMN gio_bat_dau_su_co TIMESTAMPTZ NULL;

ALTER TABLE su_kien_chuyen DROP CONSTRAINT su_kien_chuyen_loai_check;
ALTER TABLE su_kien_chuyen ADD CONSTRAINT su_kien_chuyen_loai_check CHECK (loai IN (
    'bao_xe_hong', 'xe_da_sua_xong', 'xac_nhan_xe_chay_duoc', 'bao_su_co',
    'bao_hoan', 'bo_hoan', 'gan_xe', 'doi_xe', 'xe_chay_thay', 'tra_xe_goc', 'go_xe',
    'cho_chay_tiep', 'doi_nguyen_nhan', 'cap_nhat_tinh_hinh', 'xe_thay_giua_duong', 'huy_phan_con_lai',
    'hoan_tien_cho_lau', 'bao_tre'
));
