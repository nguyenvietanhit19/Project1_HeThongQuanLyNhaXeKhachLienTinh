-- Hủy chuyến CHƯA KHỞI HÀNH do bất khả kháng (VD thiên tai làm đường không đi được) — chốt 12/12/2026 (Vanh):
-- chỉ điều độ viên, bắt buộc ghi lý do; vé đã trả tiền hoàn 100% ('bat_kha_khang_khong_hoan_thanh'), vé giữ chỗ hủy,
-- đơn hàng đã chất lên xe trả về "chờ xếp xe" ở văn phòng gửi để đi chuyến sau. Không có quay về (xe chưa chạy).
ALTER TABLE chuyen_xe
    ADD COLUMN huy_truoc_gio_chay_luc TIMESTAMPTZ,
    ADD COLUMN ly_do_huy_truoc_gio_chay TEXT;

ALTER TABLE chuyen_xe ADD CONSTRAINT chuyen_xe_huy_truoc_gio_chay_du
    CHECK ((huy_truoc_gio_chay_luc IS NULL) = (ly_do_huy_truoc_gio_chay IS NULL));
ALTER TABLE chuyen_xe ADD CONSTRAINT chuyen_xe_huy_truoc_gio_chay_la_da_huy
    CHECK (huy_truoc_gio_chay_luc IS NULL OR trang_thai = 'da_huy');

ALTER TABLE su_kien_chuyen DROP CONSTRAINT su_kien_chuyen_loai_check;
ALTER TABLE su_kien_chuyen ADD CONSTRAINT su_kien_chuyen_loai_check CHECK (loai IN (
    'bao_xe_hong', 'xe_da_sua_xong', 'xac_nhan_xe_chay_duoc', 'bao_su_co', 'bao_hoan', 'bo_hoan', 'gan_xe', 'doi_xe', 'xe_chay_thay',
    'tra_xe_goc', 'go_xe', 'cho_chay_tiep', 'doi_nguyen_nhan', 'cap_nhat_tinh_hinh', 'xe_thay_giua_duong', 'huy_phan_con_lai',
    'hoan_tien_cho_lau', 'bao_tre', 'phu_xe_bao_tinh_hinh', 'khach_xuong_giua_duong', 'khach_huy_hoan_tien', 'huy_chuyen_quay_ve',
    'tra_khach_quay_ve', 'tra_hang_quay_ve', 'quay_ve_xong', 'huy_truoc_gio_chay'
));
