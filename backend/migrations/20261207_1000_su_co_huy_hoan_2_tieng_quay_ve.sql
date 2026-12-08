-- Nhánh feature/vanh-sua-loi-su-co (07/12/2026): quy tắc sự cố giữa đường mới (NGHIEP_VU.md mục 7, UC-19, UC-41).
-- - Bỏ "hoàn 100% khi chờ quá 3 tiếng": lỗi nhà xe, xe dừng đủ 2 tiếng → khách được HỦY vé nhận hoàn 100% (phụ xe tại chỗ / quầy).
-- - Khách quan không thể đi tiếp → điều độ viên "Hủy chuyến, quay về": chuyến da_huy ngay (hoàn 100% vé chưa tới nơi), xe chạy
--   ngược lộ trình trả khách về đúng điểm đã lên, trả hàng gửi về đúng văn phòng gửi.
-- quay_ve_tu_luc: lúc điều độ viên hủy chuyến và cho xe quay về (NULL = không quay về).
-- quay_ve_xong_luc: lúc phụ xe xác nhận đã trả hết khách / hàng. Có quay_ve_tu_luc mà chưa có cột này = xe ĐANG QUAY VỀ (vẫn chiếm xe).
ALTER TABLE chuyen_xe ADD COLUMN quay_ve_tu_luc TIMESTAMPTZ NULL;
ALTER TABLE chuyen_xe ADD COLUMN quay_ve_xong_luc TIMESTAMPTZ NULL;

-- Giữ các loại cũ (dữ liệu cũ vẫn hợp lệ), thêm loại mới.
ALTER TABLE su_kien_chuyen DROP CONSTRAINT su_kien_chuyen_loai_check;
ALTER TABLE su_kien_chuyen ADD CONSTRAINT su_kien_chuyen_loai_check CHECK (loai IN (
    'bao_xe_hong', 'xe_da_sua_xong', 'xac_nhan_xe_chay_duoc', 'bao_su_co',
    'bao_hoan', 'bo_hoan', 'gan_xe', 'doi_xe', 'xe_chay_thay', 'tra_xe_goc', 'go_xe',
    'cho_chay_tiep', 'doi_nguyen_nhan', 'cap_nhat_tinh_hinh', 'xe_thay_giua_duong', 'huy_phan_con_lai',
    'hoan_tien_cho_lau', 'bao_tre', 'phu_xe_bao_tinh_hinh',
    'khach_xuong_giua_duong', 'khach_huy_hoan_tien', 'huy_chuyen_quay_ve', 'tra_khach_quay_ve', 'tra_hang_quay_ve', 'quay_ve_xong'
));
