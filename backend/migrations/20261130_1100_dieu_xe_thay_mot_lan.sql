-- Nhánh feature/vanh-su-co-va-dieu-do (30/11/2026): mỗi sự cố giữa đường chỉ điều xe thay 1 lần.
-- gio_dieu_xe_thay: lúc điều độ viên điều xe thay tới (xe thay "đang tới") — có giá trị thì không điều thêm xe khác (tránh coi nhầm
-- xe thay là xe hỏng); xóa khi chuyến chạy tiếp hoặc khi có sự cố mới.
-- Thêm loại diễn biến: phụ xe gửi tình hình từ hiện trường cho điều độ viên.
ALTER TABLE chuyen_xe ADD COLUMN gio_dieu_xe_thay TIMESTAMPTZ NULL;

ALTER TABLE su_kien_chuyen DROP CONSTRAINT su_kien_chuyen_loai_check;
ALTER TABLE su_kien_chuyen ADD CONSTRAINT su_kien_chuyen_loai_check CHECK (loai IN (
    'bao_xe_hong', 'xe_da_sua_xong', 'xac_nhan_xe_chay_duoc', 'bao_su_co',
    'bao_hoan', 'bo_hoan', 'gan_xe', 'doi_xe', 'xe_chay_thay', 'tra_xe_goc', 'go_xe',
    'cho_chay_tiep', 'doi_nguyen_nhan', 'cap_nhat_tinh_hinh', 'xe_thay_giua_duong', 'huy_phan_con_lai',
    'hoan_tien_cho_lau', 'bao_tre', 'phu_xe_bao_tinh_hinh'
));
